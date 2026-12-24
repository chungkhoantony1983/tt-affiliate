"""
Local service for app.html and the Studio review page (/studio) — no database, Redis or video stack needed.

Run from the repo root:
  .venv/bin/uvicorn --app-dir backend app.creator_main:app --host 127.0.0.1 --port 8000
"""
import os
import subprocess
import threading
import time
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, PlainTextResponse, RedirectResponse

from app.api.creator import router
from app.api.studio import router as studio_router, _lock_path
from app.core.config import settings

def _git_commit() -> str:
    try:
        return subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=Path(__file__).resolve().parent,
            capture_output=True, text=True, timeout=5, check=True,
        ).stdout.strip()
    except Exception:
        return ""


# Read once at startup: the commit the running code was loaded from.
STARTED_COMMIT = _git_commit()
WEB_DIR = Path(__file__).resolve().parent / "web"
STUDIO_PAGE = WEB_DIR / "studio.html"

# DR-0031: Studio on iPhone through `tailscale serve`. last_remote = monotonic time of the last
# request from the remote host that passed the identity check (memory only).
LOCAL_HOSTS = {"127.0.0.1", "localhost"}
REMOTE_PATHS = {"/", "/studio", "/manifest.webmanifest", "/studio-icon-180.png", "/studio-icon-512.png"}
REMOTE_PREFIX = "/api/studio/"
_awake = {"last_remote": None, "proc": None, "failed": False}


class HostGate:
    """Outermost ASGI middleware (C-0031-8): reads only the raw Host header, never X-Forwarded-*."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        h = {k.decode("latin-1").lower(): v.decode("latin-1") for k, v in scope["headers"]}
        host = h.get("host", "").rsplit(":", 1)[0].strip().lower()
        remote = (settings.STUDIO_REMOTE_HOST or "").strip().lower()
        code, text = 200, ""
        if host in LOCAL_HOSTS:
            if "tailscale-user-login" in h or "tailscale-funnel-request" in h:   # came through serve: never local
                code, text = 403, "Địa chỉ này không được phép mở Studio"
        elif not remote or host != remote:
            code, text = 403, "Địa chỉ này không được phép mở Studio"
        else:
            users = {u.strip().lower() for u in (settings.STUDIO_REMOTE_USERS or "").split(",") if u.strip()}
            method = scope["method"].upper()
            path = scope["path"]
            raw = (scope.get("raw_path") or path.encode()).split(b"?", 1)[0].decode("latin-1").lower()
            bad_path = ("%2f" in raw or "%5c" in raw or "\\" in path
                        or ".." in path.split("/") or ".." in raw.split("/"))
            if "tailscale-funnel-request" in h or h.get("tailscale-user-login", "").strip().lower() not in users:
                code, text = 403, "Thiết bị này chưa được phép mở Studio"
            else:
                if h.get("sec-fetch-site", "") in ("cross-site", "same-site"):
                    code, text = 403, "Yêu cầu từ trang khác bị chặn"
                elif bad_path or not (path in REMOTE_PATHS or path.startswith(REMOTE_PREFIX)):
                    code, text = 404, "Not Found"   # checked before Origin so /api/creator is always 404
                elif method not in ("GET", "HEAD") and h.get("origin", "") != f"https://{remote}":
                    code, text = 403, "Yêu cầu từ trang khác bị chặn"
                elif method not in ("GET", "HEAD") and path.endswith("/presenter/lipsync"):
                    code, text = 403, "Tạo người dẫn nói chỉ làm trên Mac"
                if code == 200:
                    _awake["last_remote"] = time.monotonic()
        if code != 200:
            return await PlainTextResponse(text, status_code=code)(scope, receive, send)
        await self.app(scope, receive, send)


def should_stay_awake(now: float, last_remote, job_running: bool, idle_min: int) -> bool:
    if idle_min <= 0:
        return False
    return job_running or (last_remote is not None and now - last_remote < idle_min * 60)


def awake_tick(now: float, job_running: bool, popen=subprocess.Popen) -> None:
    """Keep exactly one `caffeinate -i -w <pid>` while should_stay_awake, else stop it (C-0031-11)."""
    proc = _awake["proc"]
    if proc is not None and proc.poll() is not None:
        proc = _awake["proc"] = None
    want = should_stay_awake(now, _awake["last_remote"], job_running, settings.STUDIO_AWAKE_IDLE_MIN)
    if want and proc is None and not _awake["failed"]:
        try:
            _awake["proc"] = popen(["caffeinate", "-i", "-w", str(os.getpid())])
        except Exception as e:
            _awake["failed"] = True
            print(f"[AWAKE_FAILED] {e}", flush=True)
    elif not want and proc is not None:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except Exception:
            pass
        _awake["proc"] = None


def _awake_loop():
    while True:
        try:
            awake_tick(time.monotonic(), bool(_read_lock()))
        except Exception as e:
            print(f"[AWAKE_FAILED] {e}", flush=True)
        time.sleep(60)


class PrivateNetworkAccess:
    """Let the public HTTPS page reach this service on localhost in Chrome."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        async def send_with_header(message):
            if message["type"] == "http.response.start":
                message.setdefault("headers", []).append(
                    (b"access-control-allow-private-network", b"true")
                )
            await send(message)

        await self.app(scope, receive, send_with_header)


app = FastAPI(title="TT Affiliate local service", docs_url=None, redoc_url=None)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.CREATOR_WEB_ORIGIN],
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)
app.add_middleware(PrivateNetworkAccess)
app.add_middleware(HostGate)   # added last = outermost: runs before CORS (C-0031-8)
app.include_router(router)
# Studio (DR-0001): same-origin page for the operator. Its write endpoints need the X-Studio
# header, which is deliberately not in allow_headers above.
app.include_router(studio_router)


@app.get("/health")
def health():
    return {"status": "ok", "commit": STARTED_COMMIT}


@app.get("/", include_in_schema=False)
def root():
    return RedirectResponse("/studio")


@app.get("/studio", include_in_schema=False)
def studio_page():
    return FileResponse(STUDIO_PAGE, media_type="text/html", headers={"Cache-Control": "no-store"})


@app.get("/manifest.webmanifest", include_in_schema=False)
def manifest():
    return FileResponse(WEB_DIR / "manifest.webmanifest", media_type="application/manifest+json")


@app.get("/studio-icon-{size}.png", include_in_schema=False)
def studio_icon(size: int):
    if size not in (180, 512):
        raise HTTPException(status_code=404)
    return FileResponse(WEB_DIR / f"studio-icon-{size}.png", media_type="image/png")


@app.on_event("startup")
def _start_awake():
    if (settings.STUDIO_REMOTE_HOST or "").strip() and settings.STUDIO_AWAKE_IDLE_MIN > 0:
        threading.Thread(target=_awake_loop, daemon=True).start()
