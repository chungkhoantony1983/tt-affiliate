"""Paid lip-sync for the AI presenter (DR-0025 Q-9..Q-12, C-0025-7/9/10). stdlib HTTP, no import of demo.py / backend/.

Only ONE command may spend money: demo.py --presenter-lipsync <folder> [--estimate], which calls run() below
(or the CLI `python presenter_lipsync.py <folder> [--estimate]`, a thin convenience for tests / Dev-0).
Rendering (--render-only, --continue, --rerender, --approve, Sheet, launchd) only reads the cache and never imports
a provider call. Every call to a provider is in this file.

Public API for demo.py (steps stage -> exit 9, clean_gemini_audio, pending lines -> exit 13 stay in demo.py, DR Q-9):

  config(env=None) -> Config                    PRESENTER_* / HEDRA_* variables, safe defaults
  available(cfg) -> (bool, reason)              False => hide the button, "[LIPSYNC_FALLBACK] off"
  run(folder, plan, cfg=None, provider=None, estimate_only=False, ...) -> dict
        plan = presenter.build_plan(...) (same plan the renderer uses -> same cache keys, D-28).
        Returns {"status": off|nothing|budget|ledger|estimate|ok|partial, "need", "resume", "estimate_usd",
        "remaining_usd", "done": [keys], "failed": [keys], "pending": [keys], "messages": [...]}.
        Never raises for provider problems (C-0025-5); prints "[LIPSYNC_PROGRESS] k/n" and "[LIPSYNC_FALLBACK] ...".
  estimate_record(plan, result) -> {"keys", "usd", "at"}   for script.json -> presenter_estimate (Q-12)
  Ledger(path)                                  PRESENTER_DIR/_spend.json with flock (C-0025-10)
  HedraProvider(cfg) / FakeProvider(...)        PRESENTER_LIPSYNC=hedra | fake (fake = in-process, ffmpeg clips)

Everything that depends on Dev-0 (DR-0025 section 5) is an environment variable with a default from DR section 1.1:
  TODO(Dev-0): HEDRA_AUTH_SCHEME (key | bearer | x-api-key), PRESENTER_LIPSYNC_MODEL, HEDRA_INPUT_JSON (input schema),
  HEDRA_ESTIMATE_MODE (local | api: does /estimate need uploaded files?), HEDRA_PRICE_PER_S_USD, HEDRA_MIN_BILLED_S,
  whether outputs[].url redirects, whether FAILED jobs are billed, the real response field names (see _pick_*).
"""
from __future__ import annotations

import argparse
import contextlib
import datetime as dt
import fcntl
import hashlib
import http.client
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from pathlib import Path

import presenter as P

MAX_CLIP_BYTES = 80 * 1024 * 1024      # like travel.MAX_MEDIA_BYTES
MAX_JSON_BYTES = 2 * 1024 * 1024
STALE_S = 48 * 3600                    # Hedra deletes results after ~48 h (third-party source)
SUBMIT_WAIT_S = 600                    # a "submitting" record (POST sent, answer unknown) blocks a re-send this long
HARD_MAX_S = 900                       # whole lip-sync run, counted from process start; Studio kills at 1200 s
PRICE_SLACK = 0.20                     # price shown to the operator may grow this much before they must confirm again
HTTP_TIMEOUT_S = 60
DEFAULT_BASE_URL = "https://api.hedra.com/v3"
# TODO(Dev-0): input field names of the chosen model (GET /v3/models/{model}/openapi.json). Placeholders:
# {image_url} {audio_url} {resolution} {aspect_ratio} {duration}
DEFAULT_INPUT_JSON = '{"image": "{image_url}", "audio": "{audio_url}", "resolution": "{resolution}", "aspect_ratio": "9:16"}'
# TODO(Dev-0): third-party prices (lokeshkapoor.com 2026-09-21, Character 3, USD per second)
DEFAULT_PRICE_PER_S = {"540p": 0.025, "720p": 0.05, "1080p": 0.0625}
_LOOPBACK = ("127.0.0.1", "localhost", "::1")


class LipsyncError(Exception):
    """Error whose message is safe to log: HTTP code + host only, never a URL path, query or secret (C-0025-9)."""

    def __init__(self, code: str, msg: str):
        super().__init__(msg)
        self.code = code


class LedgerError(Exception):
    pass


class Killed(BaseException):
    """Test hook: simulates killpg of the job (not an Exception, so run() cannot swallow it)."""


def redact(text, *secrets) -> str:
    """Remove secrets and reduce every URL to scheme://host."""
    s = str(text)
    for sec in secrets:
        if sec and len(sec) >= 4:
            s = s.replace(sec, "***")
    return re.sub(r"(https?://[^/\s'\"?#]+)[^\s'\"]*", r"\1", s)


def _log(msg: str, *secrets, out=print) -> str:
    out(redact(msg, *secrets))
    return msg


# ------------------------------------------------------------------ config

class Config:
    def __init__(self, env=None):
        e = env if env is not None else os.environ

        def num(name, default):
            try:
                return float(str(e.get(name, "")).strip() or default)
            except ValueError:
                return float(default)

        self.provider = (e.get("PRESENTER_LIPSYNC", "none").strip().lower() or "none")
        self.key = (e.get("HEDRA_API_KEY") or "").strip()
        self.model, self.res = P.model_and_res(e)
        self.budget = num("PRESENTER_BUDGET_USD", 10)
        self.max_s = num("PRESENTER_LIPSYNC_MAX_S", 12)
        self.timeout_s = max(1.0, min(num("PRESENTER_LIPSYNC_TIMEOUT_S", 600), HARD_MAX_S))   # counted from start
        self.poll_s = num("PRESENTER_LIPSYNC_POLL_S", 5)
        self.base_url = (e.get("HEDRA_BASE_URL") or DEFAULT_BASE_URL).strip()
        self.auth_scheme = (e.get("HEDRA_AUTH_SCHEME") or "key").strip().lower()
        self.input_json = e.get("HEDRA_INPUT_JSON") or DEFAULT_INPUT_JSON
        self.estimate_mode = (e.get("HEDRA_ESTIMATE_MODE") or "local").strip().lower()
        raw = str(e.get("HEDRA_PRICE_PER_S_USD", "")).strip()
        self.price_per_s = float(raw) if raw.replace(".", "", 1).isdigit() else None
        self.min_billed_s = num("HEDRA_MIN_BILLED_S", 0)
        self.env = dict(e) if env is not None else None

    def rate(self) -> float:
        return self.price_per_s if self.price_per_s is not None else DEFAULT_PRICE_PER_S.get(self.res, 0.05)

    def secrets(self) -> tuple:
        return (self.key,)


def config(env=None) -> Config:
    return Config(env)


def available(cfg: Config) -> tuple:
    """(ok, reason). reason: 'off' (PRESENTER_LIPSYNC=none or unknown) | 'no_key'. fake needs no key."""
    if cfg.provider == "fake":
        return True, ""
    if cfg.provider != "hedra":
        return False, "off"
    if not cfg.key:
        return False, "no_key"
    return True, ""


# ------------------------------------------------------------------ clock (real; tests pass a virtual one)

class RealClock:
    def time(self):
        return time.time()

    def monotonic(self):
        return time.monotonic()

    def sleep(self, s):
        time.sleep(s)


# ------------------------------------------------------------------ spend ledger (C-0025-10)

def _iso(ts: float) -> str:
    return dt.datetime.fromtimestamp(ts, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _parse_iso(s: str) -> float:
    try:
        return dt.datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc).timestamp()
    except (TypeError, ValueError):
        return 0.0


def month_of(ts: float) -> str:
    return dt.datetime.fromtimestamp(ts, dt.timezone.utc).strftime("%Y-%m")


class Ledger:
    """PRESENTER_DIR/_spend.json: {"YYYY-MM": {"spent_usd", "jobs": [{at, folder, key, job_id, estimate, cost,
    status pending|done|failed|lost}]}}. One machine, one ledger. Read-check-write inside flock on a sibling lock
    file; written as _tmp_ + os.replace. A corrupt ledger fails closed (LedgerError): the budget is unknown."""

    def __init__(self, path):
        self.path = Path(path)
        self.lock_path = self.path.with_name(self.path.name + ".lock")

    @contextlib.contextmanager
    def _lock(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.lock_path, "a+") as lf:
            fcntl.flock(lf, fcntl.LOCK_EX)
            try:
                yield
            finally:
                fcntl.flock(lf, fcntl.LOCK_UN)

    def _read(self) -> dict:
        if not self.path.exists():
            return {}
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            raise LedgerError("ledger unreadable") from None
        if not isinstance(data, dict):
            raise LedgerError("ledger malformed")
        return data

    def _write(self, data: dict) -> None:
        tmp = self.path.with_name(f"_tmp_{self.path.name}.{os.getpid()}")
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, self.path)

    def update(self, fn):
        """fn(data) mutates the ledger dict under the lock; its return value is returned."""
        with self._lock():
            data = self._read()
            result = fn(data)
            self._write(data)
            return result

    def snapshot(self) -> dict:
        with self._lock():
            return self._read()


def _jobs(data: dict, month: str) -> list:
    return data.setdefault(month, {"spent_usd": 0.0, "jobs": []}).setdefault("jobs", [])


def ledger_remaining(data: dict, cap: float, ts: float) -> float:
    """cap - cost of done jobs - estimate of pending and lost jobs, this month."""
    used = 0.0
    for j in (data.get(month_of(ts)) or {}).get("jobs", []):
        if j.get("status") == "done":
            used += float(j.get("cost") or 0)
        elif j.get("status") in ("pending", "lost", "submitting"):
            used += float(j.get("estimate") or 0)
    return round(cap - used, 6)


def ledger_add(data: dict, folder: str, key: str, job_id, estimate: float, ts: float, status: str = "pending") -> dict:
    job = {"at": _iso(ts), "folder": folder, "key": key, "job_id": job_id, "estimate": round(float(estimate), 6),
           "cost": 0.0, "status": status}
    _jobs(data, month_of(ts)).append(job)
    return job


def ledger_reserve(data: dict, folder: str, key: str, estimate: float, ts: float, cap: float):
    """Check the budget AND write a 'submitting' record in the same locked update, before POST /models (so a
    cut-off between the POST and the answer still leaves a trace that costs the estimate). rid, or None = over cap."""
    if ledger_remaining(data, cap, ts) + 1e-9 < estimate:
        return None
    job = ledger_add(data, folder, key, None, estimate, ts, "submitting")
    job["rid"] = uuid.uuid4().hex
    return job["rid"]


def ledger_submitted(data: dict, rid: str, job_id: str) -> bool:
    for blk in data.values():
        for j in blk.get("jobs", []):
            if j.get("rid") == rid and j.get("status") == "submitting":
                j["job_id"], j["status"] = job_id, "pending"
                return True
    return False


def ledger_release(data: dict, rid: str) -> bool:
    """The POST was refused (HTTP error answer): nothing was accepted, nothing is counted any more."""
    for blk in data.values():
        for j in blk.get("jobs", []):
            if j.get("rid") == rid and j.get("status") == "submitting":
                j["status"] = "failed"
                return True
    return False


def ledger_find_submitting(data: dict, key: str, ts: float, mark_lost: bool = True):
    """A 'submitting' record (< SUBMIT_WAIT_S old) of this cache key: the job may exist at Hedra, do not send it again.
    Older ones become 'lost' (still counted in the budget, never resent: nobody knows their job id)."""
    found = None
    for blk in data.values():
        for j in blk.get("jobs", []):
            if j.get("key") == key and j.get("status") == "submitting":
                if ts - _parse_iso(j.get("at")) < SUBMIT_WAIT_S:
                    found = found or j
                elif mark_lost:
                    j["status"] = "lost"
    return found


def ledger_mark(data: dict, job_id: str, status: str, cost=None) -> bool:
    for month, blk in data.items():
        for j in blk.get("jobs", []):
            if j.get("job_id") == job_id and j.get("status") in ("pending", "lost"):
                j["status"] = status
                if cost is not None:
                    j["cost"] = round(float(cost), 6)
                blk["spent_usd"] = round(sum(float(x.get("cost") or 0) for x in blk["jobs"] if x.get("status") == "done"), 6)
                return True
    return False


def ledger_find_pending(data: dict, key: str, ts: float, mark_lost: bool = True):
    """Pending job (< 48 h) for this cache key, else None. Older ones become 'lost' (still counted in the budget)."""
    found = None
    for blk in data.values():
        for j in blk.get("jobs", []):
            if j.get("key") == key and j.get("status") == "pending" and j.get("job_id"):
                if ts - _parse_iso(j.get("at")) < STALE_S:
                    found = found or j
                elif mark_lost:
                    j["status"] = "lost"
    return found


# ------------------------------------------------------------------ providers

def _fill(template, values: dict):
    """Fill {placeholders} in every string of a JSON template; a value that is exactly one placeholder keeps its type."""
    if isinstance(template, dict):
        return {k: _fill(v, values) for k, v in template.items()}
    if isinstance(template, list):
        return [_fill(v, values) for v in template]
    if isinstance(template, str):
        m = re.fullmatch(r"\{(\w+)\}", template)
        if m and m.group(1) in values:
            return values[m.group(1)]
        return re.sub(r"\{(\w+)\}", lambda mm: str(values.get(mm.group(1), mm.group(0))), template)
    return template


def _pick_number(obj):
    """First plausible USD number in a response (number, or dict/list holding one under a cost-like key)."""
    if isinstance(obj, bool):
        return None
    if isinstance(obj, (int, float)):
        return float(obj)
    if isinstance(obj, dict):
        for k in ("usd", "cost", "total", "amount", "price", "estimate", "estimated_cost", "estimated_cost_usd"):
            if k in obj:
                v = _pick_number(obj[k])
                if v is not None:
                    return v
    return None


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):          # like travel._NoRedirect: a 3xx surfaces as HTTPError
        return None


class Provider:
    name = "base"

    def estimate_usd(self, lengths: list) -> float:
        raise NotImplementedError

    def upload(self, path: Path) -> str:
        raise NotImplementedError

    def submit(self, image_handle: str, audio_handle: str, seconds: float) -> str:
        raise NotImplementedError

    def status(self, job_id: str) -> str:
        """'queued' | 'running' | 'done' | 'failed'"""
        raise NotImplementedError

    def result(self, job_id: str) -> dict:
        """{"url": str, "cost": float | None}"""
        raise NotImplementedError

    def download(self, url: str, dest: Path, max_bytes: int) -> None:
        raise NotImplementedError


class HedraProvider(Provider):
    """Hedra v3 over stdlib urllib. Keyed calls never follow redirects; the result is fetched by a separate opener
    with no auth header; errors carry HTTP code + host only."""
    name = "hedra"

    def __init__(self, cfg: Config):
        self.cfg = cfg
        u = urllib.parse.urlparse(cfg.base_url)
        if u.scheme != "https" and not (u.scheme == "http" and u.hostname in _LOOPBACK):
            raise LipsyncError("config", f"base url must be https ({u.hostname})")
        self.host = u.hostname or "?"
        self._open_keyed = urllib.request.build_opener(_NoRedirect).open
        self._open_plain = urllib.request.build_opener(_NoRedirect).open

    # -- low level
    def _auth(self) -> dict:
        k = self.cfg.key
        if self.cfg.auth_scheme == "bearer":
            return {"Authorization": f"Bearer {k}"}
        if self.cfg.auth_scheme in ("x-api-key", "xapikey"):
            return {"X-API-Key": k}
        return {"Authorization": f"Key {k}"}

    def _call(self, method: str, path: str, body=None, multipart=None):
        url = self.cfg.base_url.rstrip("/") + path
        headers = {"User-Agent": "presenter-lipsync/1", "Accept": "application/json", **self._auth()}
        data = None
        if multipart is not None:
            boundary = uuid.uuid4().hex
            fname, blob = multipart
            data = (f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"{fname}\"\r\n"
                    f"Content-Type: application/octet-stream\r\n\r\n").encode() + blob + f"\r\n--{boundary}--\r\n".encode()
            headers["Content-Type"] = f"multipart/form-data; boundary={boundary}"
        elif body is not None:
            data = json.dumps(body).encode()
            headers["Content-Type"] = "application/json"
        req = urllib.request.Request(url, data=data, headers=headers, method=method)
        status, payload, failed = None, b"", False
        try:
            resp = self._open_keyed(req, timeout=HTTP_TIMEOUT_S)
            status = resp.status
            payload = resp.read(MAX_JSON_BYTES + 1)
            resp.close()
        except urllib.error.HTTPError as e:
            status = e.code
            e.close()
        except (urllib.error.URLError, OSError, http.client.HTTPException, ValueError):
            failed = True
        # raise outside the except blocks: no exception chain that could carry the URL or the key
        if failed:
            raise LipsyncError("net", f"network error at {self.host}")
        if 300 <= status < 400:
            raise LipsyncError("redirect", f"HTTP {status} at {self.host} (redirect not followed)")
        if status >= 400:
            raise LipsyncError(f"http_{status}", f"HTTP {status} at {self.host}")
        if len(payload) > MAX_JSON_BYTES:
            raise LipsyncError("bad_response", f"response too large at {self.host}")
        try:
            return json.loads(payload.decode("utf-8") or "{}")
        except ValueError:
            pass
        raise LipsyncError("bad_response", f"unreadable response at {self.host}")

    def _input(self, image_url, audio_url, seconds) -> dict:
        try:
            tpl = json.loads(self.cfg.input_json)
        except ValueError:
            raise LipsyncError("config", "HEDRA_INPUT_JSON is not valid JSON") from None
        return _fill(tpl, {"image_url": image_url, "audio_url": audio_url, "resolution": self.cfg.res,
                           "aspect_ratio": "9:16", "duration": round(float(seconds), 3)})

    # -- API
    def estimate_usd(self, lengths: list) -> float:
        billed = [max(float(s), self.cfg.min_billed_s) for s in lengths]
        local = round(sum(billed) * self.cfg.rate(), 4)
        if self.cfg.estimate_mode != "api":
            return local
        total = 0.0
        for s in billed:                              # no file is uploaded for an estimate (C-0025-9, D-20)
            try:
                r = self._call("POST", f"/models/{self.cfg.model}/estimate",
                               {"input": self._input("", "", s)})
            except LipsyncError:
                return local                          # conservative local price rather than no number
            v = _pick_number(r)
            if v is None:
                return local
            total += v
        return round(total, 4)

    def upload(self, path: Path) -> str:
        r = self._call("POST", "/files", multipart=(Path(path).name, Path(path).read_bytes()))
        handle = r.get("url") or r.get("id") if isinstance(r, dict) else None
        if not isinstance(handle, str) or not handle:
            raise LipsyncError("bad_response", f"upload gave no handle at {self.host}")
        return handle

    def submit(self, image_handle, audio_handle, seconds) -> str:
        r = self._call("POST", f"/models/{self.cfg.model}", {"input": self._input(image_handle, audio_handle, seconds)})
        jid = (r.get("job_id") or r.get("id")) if isinstance(r, dict) else None
        if not isinstance(jid, str) or not re.fullmatch(r"[\w.-]{1,128}", jid):
            raise LipsyncError("bad_response", f"no job id at {self.host}")
        return jid

    def status(self, job_id: str) -> str:
        r = self._call("GET", f"/jobs/{urllib.parse.quote(job_id, safe='')}/status")
        s = str(r.get("status", "")).upper() if isinstance(r, dict) else ""
        if s in ("COMPLETED", "DONE", "SUCCEEDED", "SUCCESS"):
            return "done"
        if s in ("FAILED", "ERROR", "CANCELED", "CANCELLED"):
            return "failed"
        return "queued" if s in ("IN_QUEUE", "QUEUED", "PENDING") else "running"

    def result(self, job_id: str) -> dict:
        r = self._call("GET", f"/jobs/{urllib.parse.quote(job_id, safe='')}")
        url = None
        outs = r.get("outputs") if isinstance(r, dict) else None
        for o in outs or []:
            cand = o.get("url") if isinstance(o, dict) else o
            if isinstance(cand, str) and cand.startswith(("http://", "https://")):
                url = cand
                break
        if not url:
            raise LipsyncError("bad_response", f"job has no output at {self.host}")
        return {"url": url, "cost": _pick_number(r.get("cost")) if isinstance(r, dict) else None}

    def download(self, url: str, dest: Path, max_bytes: int = MAX_CLIP_BYTES) -> None:
        """GET the result with NO auth header, no redirect, a byte cap, and a completeness check."""
        u = urllib.parse.urlparse(url)
        host = u.hostname or "?"
        if u.scheme != "https" and not (u.scheme == "http" and u.hostname in _LOOPBACK):
            raise LipsyncError("bad_url", f"result url is not https ({host})")
        req = urllib.request.Request(url, headers={"User-Agent": "presenter-lipsync/1"})
        code, failed, got = None, False, 0
        dest = Path(dest)
        try:
            resp = self._open_plain(req, timeout=HTTP_TIMEOUT_S)
            code = resp.status
            clen = resp.headers.get("Content-Length")
            if clen and clen.isdigit() and int(clen) > max_bytes:
                code = "big"
            else:
                with open(dest, "wb") as f:
                    while True:
                        chunk = resp.read(1 << 16)
                        if not chunk:
                            break
                        got += len(chunk)
                        if got > max_bytes:
                            code = "big"
                            break
                        f.write(chunk)
                if code != "big" and clen and clen.isdigit() and got < int(clen):
                    failed = True
            resp.close()
        except urllib.error.HTTPError as e:
            code = e.code
            e.close()
        except (urllib.error.URLError, OSError, http.client.HTTPException, ValueError):
            failed = True
        if code == "big":
            dest.unlink(missing_ok=True)
            raise LipsyncError("too_large", f"result larger than {max_bytes // (1 << 20)} MB from {host}")
        if failed:
            dest.unlink(missing_ok=True)
            raise LipsyncError("net", f"download interrupted from {host}")
        if isinstance(code, int) and not 200 <= code < 300:
            dest.unlink(missing_ok=True)
            raise LipsyncError(f"http_{code}", f"HTTP {code} from {host} (download, redirect not followed)")


# -- fake provider ---------------------------------------------------------------------------------------

def make_fake_clip(image: Path, audio: Path, seconds: float, fps: float, out: Path) -> None:
    """Clip from a still + the sent audio: exactly round(seconds * fps) frames, 1080x1920, with the audio track."""
    frames = max(1, int(round(seconds * fps)))
    out = Path(out)
    tmp = out.with_name(f"_mk_{out.name}")
    subprocess.run([P.ffmpeg_bin(), "-y", "-v", "error", "-loop", "1", "-framerate", f"{fps:g}", "-i", str(image),
                    "-i", str(audio), "-vf", f"scale={P.W}:{P.H},setsar=1,format=yuv420p", "-frames:v", str(frames),
                    "-r", f"{fps:g}", "-map_metadata", "-1", "-map_chapters", "-1", "-c:v", "libx264", "-preset", "ultrafast", "-crf", "28", "-c:a", "aac",
                    "-shortest", "-f", "mp4", str(tmp)], check=True, timeout=120)
    os.replace(tmp, out)


class FakeProvider(Provider):
    """In-process stand-in for Hedra (PRESENTER_LIPSYNC=fake, selfcheck). Makes real clips with ffmpeg.
    Counters: .calls[files|models|estimate|status|result|download]. Scripted behaviour (submit order is 0-based):
      fail_jobs {n}      job n ends FAILED          delay_s     seconds on the clock before a job is done
      never_done {n}     job n never completes      balance_at  submit n raises HTTP 402
      too_big {n}        download of job n is oversize   truncate {n}   download of job n is cut (net error)
      fps                clip frame rate (D-10: 30)  cost_factor multiplies the job cost vs the estimate
      usd_per_s          price per second."""
    name = "fake"

    def __init__(self, clock=None, usd_per_s: float = 0.05, fps: float = 25, delay_s: float = 0.0, fail_jobs=(),
                 never_done=(), balance_at=None, too_big=(), truncate=(), cost_factor: float = 1.0, min_billed_s: float = 0):
        self.clock = clock or RealClock()
        self.usd_per_s, self.fps, self.delay_s = usd_per_s, fps, delay_s
        self.fail_jobs, self.never_done, self.balance_at = set(fail_jobs), set(never_done), balance_at
        self.too_big, self.truncate, self.cost_factor, self.min_billed_s = set(too_big), set(truncate), cost_factor, min_billed_s
        self.calls = {k: 0 for k in ("files", "models", "estimate", "status", "result", "download")}
        self.files, self.jobs, self.submitted, self.inputs, self.polls = {}, {}, 0, {}, {}

    def estimate_usd(self, lengths):
        self.calls["estimate"] += 1
        return round(sum(max(s, self.min_billed_s) for s in lengths) * self.usd_per_s, 4)

    def upload(self, path):
        self.calls["files"] += 1
        h = f"file-{len(self.files)}"
        self.files[h] = Path(path).read_bytes()
        return h

    def submit(self, image_handle, audio_handle, seconds):
        self.calls["models"] += 1
        n = self.submitted
        if self.balance_at is not None and n == self.balance_at:
            raise LipsyncError("http_402", "HTTP 402 at fake.invalid")
        self.submitted += 1
        jid = f"job-{n}"
        self.jobs[jid] = {"n": n, "t": self.clock.monotonic(), "seconds": seconds, "image": image_handle, "audio": audio_handle}
        self.inputs[jid] = {"image": self.files[image_handle], "audio": self.files[audio_handle], "seconds": seconds}
        return jid

    def status(self, job_id):
        self.calls["status"] += 1
        self.polls[job_id] = self.polls.get(job_id, 0) + 1
        j = self.jobs.get(job_id)
        if not j:
            raise LipsyncError("http_404", "HTTP 404 at fake.invalid")
        if j["n"] in self.never_done:
            return "running"
        if self.clock.monotonic() - j["t"] < self.delay_s:
            return "running"
        return "failed" if j["n"] in self.fail_jobs else "done"

    def result(self, job_id):
        self.calls["result"] += 1
        j = self.jobs[job_id]
        return {"url": f"https://fake.invalid/out/{job_id}", "cost": round(j["seconds"] * self.usd_per_s * self.cost_factor, 4)}

    def download(self, url, dest, max_bytes=MAX_CLIP_BYTES):
        self.calls["download"] += 1
        jid = url.rsplit("/", 1)[-1]
        j = self.jobs[jid]
        if j["n"] in self.too_big:
            raise LipsyncError("too_large", "result larger than limit from fake.invalid")
        dest = Path(dest)
        tmp_dir = dest.parent
        img, aud = tmp_dir / f"_fk_{jid}.png", tmp_dir / f"_fk_{jid}.wav"
        img.write_bytes(self.inputs[jid]["image"])
        aud.write_bytes(self.inputs[jid]["audio"])
        try:
            make_fake_clip(img, aud, j["seconds"], self.fps, dest)
        finally:
            img.unlink(missing_ok=True)
            aud.unlink(missing_ok=True)
        if j["n"] in self.truncate:
            data = dest.read_bytes()
            dest.write_bytes(data[: len(data) // 2])
            raise LipsyncError("net", "download interrupted from fake.invalid")


def make_provider(cfg: Config, clock=None) -> Provider:
    if cfg.provider == "fake":
        return FakeProvider(clock=clock)
    return HedraProvider(cfg)


# ------------------------------------------------------------------ files

def cut_audio(src: Path, s0: float, length: float, dst: Path) -> Path:
    """`length` seconds of `src` from `s0` as mono 44.1 kHz WAV, padded with silence to exactly `length` (Q-9)."""
    subprocess.run([P.ffmpeg_bin(), "-y", "-v", "error", "-ss", f"{s0:.3f}", "-i", str(src), "-af",
                    f"apad=whole_dur={length:.3f}", "-t", f"{length:.3f}", "-ac", "1", "-ar", "44100",
                    "-c:a", "pcm_s16le", str(dst)], check=True, timeout=60)
    return dst


def _store(tmp: Path, key: str, length: float, env=None) -> bool:
    """Probe the downloaded file (frames >= L x fps - 1) then atomically move it into the cache."""
    if not P.clip_ok(tmp, length):
        tmp.unlink(missing_ok=True)
        return False
    os.replace(tmp, P.cache_path(key, env))
    return True


# ------------------------------------------------------------------ the run (Q-11)

def _result(status, **kw) -> dict:
    base = {"status": status, "need": 0, "resume": 0, "estimate_usd": 0.0, "remaining_usd": None, "done": [],
            "failed": [], "pending": [], "messages": []}
    base.update(kw)
    return base


def run(folder, plan, cfg: Config | None = None, provider: Provider | None = None, estimate_only: bool = False,
        clock=None, out=print, ledger: Ledger | None = None, started: float | None = None,
        max_usd: float | None = None) -> dict:
    """The only paid path. `plan` = presenter.build_plan(...) for this folder (after clean_gemini_audio and the
    exit-13 check). Order: skip cached pieces -> resume pending jobs by job_id -> estimate the rest -> budget check
    (0 jobs when over) -> upload + submit EVERY job (ledger 'pending' right after each POST /models) -> one shared
    poll loop (PRESENTER_LIPSYNC_TIMEOUT_S counts only the waiting) -> download -> _tmp_ -> probe -> replace ->
    ledger 'done'. On timeout the unfinished jobs stay 'pending' for the next press. Never raises (C-0025-5)
    except Killed (test hook).
    started = clock.monotonic() when the PROCESS began (default: now): the whole run, submitting included, ends by
    started + cfg.timeout_s (<= 900 s). max_usd = the price the operator confirmed: a dearer estimate (> +20 %)
    sends no job ('price_changed') so they confirm again."""
    cfg = cfg or config()
    clock = clock or RealClock()
    started = clock.monotonic() if started is None else started
    folder = Path(folder)
    msgs: list = []
    sec = cfg.secrets()

    def say(m):
        msgs.append(redact(m, *sec))
        out(redact(m, *sec))

    ok, why = available(cfg)
    if not ok:
        say(f"[LIPSYNC_FALLBACK] {why}")
        return _result("off", reason=why, messages=msgs)
    if not plan.active or plan.wanted_layout != "xen_ke":
        return _result("nothing", reason="layout", messages=msgs)
    todo, seen = [], set()
    for p in plan.pieces:
        if not p.get("clip") and p["key"] not in seen:
            seen.add(p["key"])
            todo.append(p)
    if not todo:
        return _result("nothing", reason="all_cached", messages=msgs, estimate_usd=0.0)

    try:
        ledger = ledger or Ledger(P.presenter_dir(cfg.env) / "_spend.json")
        now = clock.time()
        snap = ledger.snapshot()
        resume = {p["key"]: ledger_find_pending(snap, p["key"], now, mark_lost=False) for p in todo}
        waiting = {p["key"] for p in todo if not resume[p["key"]] and ledger_find_submitting(snap, p["key"], now, False)}
        new = [p for p in todo if not resume[p["key"]] and p["key"] not in waiting]
        provider = provider or make_provider(cfg, clock)
        try:
            est = provider.estimate_usd([p["seconds"] for p in new]) if new else 0.0
        except LipsyncError as e:
            say(f"[LIPSYNC_FALLBACK] estimate_failed ({e})")
            return _result("off", reason="estimate_failed", messages=msgs)
        left = ledger_remaining(snap, cfg.budget, now)
        info = dict(need=len(new), resume=len(todo) - len(new), estimate_usd=est, remaining_usd=left)
        if estimate_only:
            return _result("estimate", messages=msgs, **info)
        if est > left + 1e-9:
            say("[LIPSYNC_FALLBACK] budget")
            return _result("budget", messages=msgs, **info)
        if max_usd is not None and est > float(max_usd) * (1 + PRICE_SLACK) + 0.005:
            say("[LIPSYNC_FALLBACK] price_changed")
            return _result("price_changed", messages=msgs, **info)
        now = clock.time()

        def expire(d):   # stale pending / submitting -> lost (D-26)
            for p in todo:
                ledger_find_pending(d, p["key"], now)
                ledger_find_submitting(d, p["key"], now)
        ledger.update(expire)
        return _execute(folder, plan, cfg, provider, ledger, clock, todo, resume, new, est, info, say, out, msgs,
                        started + cfg.timeout_s)
    except LedgerError:
        say("[LIPSYNC_FALLBACK] ledger")
        return _result("ledger", messages=msgs)
    except LipsyncError as e:
        say(f"[LIPSYNC_FALLBACK] {'config' if e.code == 'config' else 'error'} ({e})")
        return _result("off" if e.code == "config" else "partial", messages=msgs)


def _clean_leftovers(folder: Path, env) -> None:
    """Temp files a killed run left behind (the `finally` below never ran)."""
    with contextlib.suppress(OSError):
        (Path(folder) / "_presenter_portrait.png").unlink(missing_ok=True)
        for f in Path(folder).glob("_lip_*.wav"):
            f.unlink(missing_ok=True)
        for f in P.cache_dir(env).glob("_tmp_*.mp4"):
            if time.time() - f.stat().st_mtime > 3600:     # an hour: never a download another run is still making
                f.unlink(missing_ok=True)


def _execute(folder, plan, cfg, provider, ledger, clock, todo, resume, new, est, info, say, out, msgs,
             hard) -> dict:
    env = cfg.env
    done, failed = [], []
    live: dict = {}                       # job_id -> piece (submitted now or resumed)
    temp_files: list = []
    per_job = (est / len(new)) if new else 0.0
    job_est: dict = {}
    _clean_leftovers(folder, env)
    try:
        for p in todo:
            if not resume[p["key"]] and p not in new:
                say(f"[LIPSYNC_FALLBACK] scene={p['scene'] + 1} submitting_wait")   # sent < 10 min ago, answer unknown
        for p in todo:                    # resumed jobs: download by job_id, never POST /models again (D-25)
            j = resume[p["key"]]
            if j:
                live[j["job_id"]] = p
                job_est[j["job_id"]] = float(j.get("estimate") or 0)
        handles: dict = {}
        portrait = folder / "_presenter_portrait.png"
        stopped = False
        for p in new:
            if stopped:
                break
            if clock.monotonic() >= hard:                 # the whole run has a fixed end (Studio kills at 1200 s)
                say("[LIPSYNC_FALLBACK] timeout")
                break
            audio = folder / f"_lip_{p['scene']}.wav"
            temp_files.append(audio)
            try:
                if "image" not in handles:
                    P.portrait_png(plan.presenter, plan.image_index, portrait, env)
                    temp_files.append(portrait)
                    handles["image"] = provider.upload(portrait)
                cut_audio(Path(p["audio"]), p["s0"], p["seconds"], audio)
                a_handle = provider.upload(audio)
                # budget check + 'submitting' record in ONE locked update, before the POST (two processes cannot
                # both pass the cap; a cut-off during the POST leaves a trace that costs the estimate)
                rid = ledger.update(lambda d: ledger_reserve(d, folder.name, p["key"], per_job, clock.time(), cfg.budget))
                if rid is None:
                    say("[LIPSYNC_FALLBACK] budget")
                    stopped = True
                    break
                try:
                    jid = provider.submit(handles["image"], a_handle, p["seconds"])
                except LipsyncError as e:
                    if e.code.startswith("http_") or e.code in ("config", "redirect"):   # refused: nothing was accepted
                        ledger.update(lambda d, rid=rid: ledger_release(d, rid))
                    raise                           # net / bad_response: stays 'submitting' (counted, not resent for 10 min)
            except LipsyncError as e:
                say(f"[LIPSYNC_FALLBACK] scene={p['scene'] + 1} error ({e})")
                if e.code == "http_402":
                    say("[LIPSYNC_FALLBACK] balance")
                    stopped = True
                failed.append(p["key"])
                continue
            except (ValueError, OSError, subprocess.SubprocessError):
                say(f"[LIPSYNC_FALLBACK] scene={p['scene'] + 1} prepare_failed")
                failed.append(p["key"])
                continue
            ledger.update(lambda d, rid=rid, jid=jid: ledger_submitted(d, rid, jid))
            live[jid] = p
        total = len(todo)
        deadline = hard
        errors: dict = {}
        while live:
            for jid in list(live):
                p = live[jid]
                try:
                    st = provider.status(jid)
                    if st == "failed":
                        ledger.update(lambda d, jid=jid: ledger_mark(d, jid, "failed", 0.0))
                        say(f"[LIPSYNC_FALLBACK] scene={p['scene'] + 1} job_failed")
                        failed.append(p["key"])
                        del live[jid]
                        continue
                    if st != "done":
                        continue
                    if clock.monotonic() >= deadline:     # no time left to download: stays pending for the next press
                        continue
                    res = provider.result(jid)
                    tmp = P.cache_dir(env) / f"_tmp_{p['key']}.mp4"
                    tmp.parent.mkdir(parents=True, exist_ok=True)
                    temp_files.append(tmp)
                    try:
                        provider.download(res["url"], tmp, MAX_CLIP_BYTES)
                    except LipsyncError as e:
                        tmp.unlink(missing_ok=True)
                        if e.code == "too_large":     # billed but unusable: not worth retrying
                            ledger.update(lambda d, jid=jid, c=res.get("cost"): ledger_mark(d, jid, "failed", c or 0.0))
                            failed.append(p["key"])
                            del live[jid]
                        raise
                    cost = res.get("cost")
                    if cost is None:
                        cost = job_est.get(jid, per_job)
                    if _store(tmp, p["key"], p["seconds"], env):
                        ledger.update(lambda d, jid=jid, c=cost: ledger_mark(d, jid, "done", c))
                        done.append(p["key"])
                        say(f"[LIPSYNC_PROGRESS] {len(done)}/{total}")
                    else:
                        ledger.update(lambda d, jid=jid, c=cost: ledger_mark(d, jid, "failed", c))
                        say(f"[LIPSYNC_FALLBACK] scene={p['scene'] + 1} bad_clip")
                        failed.append(p["key"])
                    del live[jid]
                except LipsyncError as e:
                    errors[jid] = errors.get(jid, 0) + 1
                    if e.code == "http_404":          # Hedra forgot the job: counted as lost, stays in the budget
                        ledger.update(lambda d, jid=jid: ledger_mark(d, jid, "lost"))
                        if p["key"] not in failed:
                            failed.append(p["key"])
                        live.pop(jid, None)
                    elif jid in live and errors[jid] >= 5:
                        say(f"[LIPSYNC_FALLBACK] scene={p['scene'] + 1} error ({e})")
                        live.pop(jid, None)           # stays pending in the ledger, retried by job_id next time
            if not live:
                break
            if clock.monotonic() >= deadline:
                say("[LIPSYNC_FALLBACK] timeout")
                break
            clock.sleep(cfg.poll_s)
        pending = [p["key"] for p in live.values()] + [p["key"] for p in todo
                                                       if not resume[p["key"]] and p not in new]
        status = "ok" if len(done) == len(todo) else "partial"
        snap = ledger.snapshot()
        return _result(status, done=done, failed=failed, pending=pending, messages=msgs,
                       need=info["need"], resume=info["resume"], estimate_usd=est,
                       remaining_usd=ledger_remaining(snap, cfg.budget, clock.time()))
    finally:
        for f in temp_files:
            with contextlib.suppress(OSError):
                Path(f).unlink()
        for f in folder.glob("_lip_*.wav"):
            with contextlib.suppress(OSError):
                f.unlink()


def estimate_record(plan, result: dict, clock=None) -> dict:
    """script.json -> presenter_estimate (Q-12): recomputed when the key set changes."""
    ts = (clock or RealClock()).time()
    return {"keys": sorted(p["key"] for p in plan.pieces if not p.get("clip")),
            "usd": round(float(result.get("estimate_usd") or 0), 4), "at": _iso(ts)}


# ------------------------------------------------------------------ CLI (convenience; demo.py is the real entry)

def _load_dotenv() -> None:
    f = P.ROOT / ".env"
    if f.is_file():
        for line in f.read_text(encoding="utf-8").splitlines():
            m = re.match(r"\s*([A-Z0-9_]+)\s*=\s*(.*?)\s*$", line)
            if m and not line.lstrip().startswith("#") and m.group(1) not in os.environ:
                os.environ[m.group(1)] = m.group(2).strip("'\"")


def _folder_kind(folder: Path, script: dict) -> str:
    prod = folder / "product.json"
    if prod.is_file():
        try:
            return "topic" if json.loads(prod.read_text(encoding="utf-8")).get("kind") == "topic" else "product"
        except ValueError:
            return "product"
    if (folder / "topic.json").is_file():
        return "travel"
    return "exercise" if script.get("series_id") else "product"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Create the AI presenter's lip-sync clips for one video folder (paid).")
    ap.add_argument("folder")
    ap.add_argument("--estimate", action="store_true", help="price only: no upload, no job, ledger untouched")
    ap.add_argument("--boxes", help="JSON {scene: [[x0,y0,x1,y1], ...]} text boxes per scene (demo.py passes the real ones)")
    ap.add_argument("--voice", choices=("male", "female"), help="voice gender when it cannot be derived (travel)")
    a = ap.parse_args(argv)
    _load_dotenv()
    folder = Path(a.folder)
    try:
        script = json.loads((folder / "script.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        print("[LIPSYNC] script.json not readable", file=sys.stderr)
        return 2
    if script.get("stage"):
        print("[LIPSYNC] folder is still in layout editing (stage); build it first", file=sys.stderr)
        return 9
    segs = script.get("segments") or []
    try:
        import layout_rules
        norm = layout_rules.norm_line
    except Exception:
        norm = lambda s: " ".join(str(s or "").lower().split())      # noqa: E731
    stale = [i + 1 for i, s in enumerate(segs) if norm(s.get("line")) != norm(s.get("audio_line") or s.get("line"))]
    if stale:
        print(f"[LIPSYNC] scenes {stale} have edited lines not yet read aloud: rebuild the video first", file=sys.stderr)
        return 13
    kind = _folder_kind(folder, script)
    if kind in ("travel", "exercise"):   # their scene lengths / text boxes come from travel.py / exercise.py
        print("[LIPSYNC] travel / exercise folders: use  demo.py --presenter-lipsync DIR  (same scenes as the render)",
              file=sys.stderr)
        return 4
    scenes = [{"kind": s.get("kind"), "beat": s.get("beat"), "duration": float(s.get("duration") or 0) + 0.35,
               "audio": folder / f"audio_{i}.mp3", "speech_trim": s.get("speech_trim")} for i, s in enumerate(segs)]
    boxes = {}
    if a.boxes:
        boxes = {int(k): [tuple(b) for b in v] for k, v in json.loads(Path(a.boxes).read_text()).items()}
    gender = a.voice or P.voice_gender(kind, script)
    plan = P.build_plan(folder, script, kind, scenes, boxes, gender)
    for m in plan.messages:
        print(m)
    res = run(folder, plan, estimate_only=a.estimate)
    print("PRESENTER_RESULT " + json.dumps({k: v for k, v in res.items() if k != "messages"}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
