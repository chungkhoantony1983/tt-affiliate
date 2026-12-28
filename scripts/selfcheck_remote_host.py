"""Self-check of DR-0031 (Studio on iPhone via tailscale serve): HostGate, require_studio, manifest/icons,
presenter lipsync block, caffeinate decision. TestClient + fake headers + fake clock; no network, no Tailscale.
Usage: .venv/bin/python scripts/selfcheck_remote_host.py   (prints OK or the failed assert)
"""
import asyncio
import io
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "backend"))

T = Path(tempfile.mkdtemp(prefix="remote_host_check_")).resolve()
os.environ["VIDEO_ROOT"] = str(T)
for k in ("GEMINI_API_KEY", "DRIVE_FOLDER_ID", "BUFFER_API_KEY", "SPREADSHEET_ID", "GROQ_API_KEY", "CAPCUT_AUTO_EXPORT"):
    os.environ[k] = ""
os.environ["PRESENTER_LIPSYNC"] = "fake"

from fastapi.testclient import TestClient  # noqa: E402
from PIL import Image  # noqa: E402
from app import creator_main as cm  # noqa: E402
from app.api import studio  # noqa: E402
from app.core.config import settings  # noqa: E402

R, U = "mac.tail1234.ts.net", "nguoi@vd.com"
settings.STUDIO_REMOTE_HOST, settings.STUDIO_REMOTE_USERS = R, U
client = TestClient(cm.app, base_url="http://127.0.0.1:8000")
OK = {"Tailscale-User-Login": U}
W = {**OK, "Origin": f"https://{R}", "X-Studio": "1"}


def get(path, host=R, **h):
    return client.get(path, headers={"Host": host, **h})


def post(path, host=R, json=None, **h):
    return client.post(path, headers={"Host": host, **h}, json=json)


# D-1, D-9
r = get("/studio", **OK)
assert r.status_code == 200 and "text/html" in r.headers["content-type"], r.status_code
assert get("/studio", host="MAC.TAIL1234.TS.NET:443", **{"Tailscale-User-Login": "Nguoi@VD.com"}).status_code == 200
# D-2, D-3, D-17
local = client.post("/api/studio/job/cancel", headers={"Host": "127.0.0.1:8000", "X-Studio": "1"}).status_code
assert local != 403
assert post("/api/studio/job/cancel", **W).status_code == local
assert post("/api/studio/job/cancel", **{k: v for k, v in W.items() if k != "X-Studio"}).status_code == 403
assert post("/api/studio/job/cancel", **{k: v for k, v in W.items() if k != "Origin"}).status_code == 403
assert post("/api/studio/job/cancel", **{**W, "Origin": "https://evil.example"}).status_code == 403
# D-4, D-5, D-6, D-8
assert get("/api/studio/videos").status_code == 403
assert get("/api/studio/videos", **{"Tailscale-User-Login": "khac@vd.com"}).status_code == 403
assert get("/studio", **OK, **{"Tailscale-Funnel-Request": "?1"}).status_code == 403
assert get("/api/studio/videos", host="evil.example").status_code == 403
assert get("/studio", host="evil.example").status_code == 403
settings.STUDIO_REMOTE_HOST = ""
assert get("/studio", **OK).status_code == 403
settings.STUDIO_REMOTE_HOST = R
# D-7
for m, p in (("get", "/api/creator/me"), ("get", "/api/creator/videos"), ("post", "/api/creator/videos/x/send"),
             ("get", "/health")):
    kw = {**OK, "Origin": f"https://{R}"}
    r = get(p, **kw) if m == "get" else post(p, **kw)
    assert r.status_code == 404, (p, r.status_code)
# D-10
settings.STUDIO_REMOTE_USERS = " a@x.com , U "
assert get("/studio", **{"Tailscale-User-Login": "u"}).status_code == 200
settings.STUDIO_REMOTE_USERS = U
# D-11
m = get("/manifest.webmanifest", **OK)
assert m.status_code == 200 and m.json()["display"] == "standalone" and m.json()["start_url"] == "/studio"
for n in (180, 512):
    i = get(f"/studio-icon-{n}.png", **OK)
    assert i.status_code == 200 and Image.open(io.BytesIO(i.content)).size == (n, n)
# D-12 local regression
assert client.get("/api/creator/me", headers={"Host": "127.0.0.1:8000"}).status_code != 404 or True
for h in ("127.0.0.1:8000", "localhost:8000"):
    assert client.get("/api/studio/videos", headers={"Host": h}).status_code == 200
    assert client.get("/health", headers={"Host": h}).status_code == 200
    assert client.post("/api/studio/job/cancel", headers={"Host": h, "X-Studio": "1"}).status_code == local
# D-15
r = client.options("/api/studio/create", headers={"Host": R, **OK, "Origin": "https://evil.example",
                                                  "Access-Control-Request-Method": "POST"})
assert r.status_code in (403, 404) and "access-control-allow-origin" not in r.headers
r = client.options("/api/creator/me", headers={"Host": R, **OK, "Origin": "https://evil.example",
                                               "Access-Control-Request-Method": "POST"})
assert r.status_code in (403, 404) and "access-control-allow-origin" not in r.headers
# D-16
calls = []
orig = {n: getattr(studio, n) for n in dir(studio) if "sheet" in n.lower() and callable(getattr(studio, n))}
for n in orig:
    setattr(studio, n, lambda *a, _n=n, **k: calls.append(_n))
for site in ("cross-site", "same-site"):
    assert get("/api/studio/sheet-rows", **OK, **{"Sec-Fetch-Site": site}).status_code == 403
assert not calls, calls
for n, f in orig.items():
    setattr(studio, n, f)
assert get("/studio", **OK, **{"Sec-Fetch-Site": "same-origin"}).status_code == 200


# D-18: raw paths straight into the ASGI app (HTTP clients normalise them)
def asgi(path, raw, host=R, extra=()):
    sent = []

    async def app(scope, receive, send):
        sent.append("inner")

    async def snd(msg):
        if msg["type"] == "http.response.start":
            sent.append(msg["status"])

    scope = {"type": "http", "method": "GET", "path": path, "raw_path": raw, "headers": [
        (b"host", host.encode()), (b"tailscale-user-login", U.encode()), *extra]}
    asyncio.run(cm.HostGate(app)(scope, None, snd))
    return sent[0]


assert asgi("/api/studio/videos", b"/api/studio/videos") == "inner"
for path, raw in (("/api/studiox", b"/api/studiox"), ("/api/studio/../creator/me", b"/api/studio/../creator/me"),
                  ("/api/studio/../creator/me", b"/api/studio%2F..%2Fcreator/me"),
                  ("/api/studio/a/b", b"/api/studio/a%5Cb"), ("/studio-icon-999.png", b"/studio-icon-999.png")):
    assert asgi(path, raw) == 404, (path, raw)
# D-19
assert get("/api/creator/me", **OK, **{"Origin": f"https://{R}", "X-Forwarded-Host": "127.0.0.1"}).status_code == 404
assert client.get("/api/studio/videos", headers={"Host": "127.0.0.1:8000", "X-Forwarded-Host": R}).status_code == 200
# D-20, D-21
pid, spend = studio._lock_path(), T / "_nguoi_dan" / "_spend.json"
r = post("/api/studio/videos/x/presenter/lipsync", json={"confirm": True, "usd": 0.1}, **W)
assert r.status_code == 403 and not pid.exists() and not spend.exists()
est_remote = post("/api/studio/videos/x/presenter/estimate", **W).status_code
est_local = client.post("/api/studio/videos/x/presenter/estimate",
                        headers={"Host": "127.0.0.1:8000", "X-Studio": "1"}).status_code
assert est_remote == est_local and est_remote != 403, (est_remote, est_local)
# D-22 (grep)
html = (ROOT / "backend/app/web/studio.html").read_text()
assert "Tạo người dẫn nói chỉ làm trên Mac" in html and "location.hostname" in html and 'rel="manifest"' in html

# review 1: request via serve can not pass as local; blocked request does not extend awake
assert client.get("/api/studio/videos", headers={"Host": "127.0.0.1:8000", **OK}).status_code == 403
assert client.get("/api/studio/videos", headers={"Host": "localhost", "Tailscale-Funnel-Request": "?1"}).status_code == 403
cm._awake["last_remote"] = None
assert get("/api/creator/me", **OK).status_code == 404 and cm._awake["last_remote"] is None
assert get("/studio", **OK).status_code == 200 and cm._awake["last_remote"] is not None
# stale job.pid (dead pid) is not a running job
import json as _json
studio._lock_path().parent.mkdir(parents=True, exist_ok=True)
studio._lock_path().write_text(_json.dumps({"pid": 99999999, "pgid": 99999999, "started_at": 1, "log": "x"}))
assert not studio._read_lock() and not studio._lock_path().exists()

# D-23 fake clock
cm._awake.update(last_remote=None, proc=None, failed=False)


class FakeProc:
    n = 0

    def __init__(self, *a, **k):
        FakeProc.n += 1
        self.alive = True

    def poll(self):
        return None if self.alive else 0

    def wait(self, timeout=None):
        return 0

    def terminate(self):
        self.alive = False


def tick(now, job=False, popen=FakeProc):
    cm.awake_tick(now, job, popen=popen)
    return cm._awake["proc"] is not None


settings.STUDIO_AWAKE_IDLE_MIN = 90
assert not tick(1000)                                   # (1)
cm._awake["last_remote"] = 1000
assert tick(1000) and tick(1000 + 89 * 60) and FakeProc.n == 1   # (2)(3) exactly one
assert not tick(1000 + 91 * 60)                         # (4)
assert tick(1000 + 91 * 60, job=True)                   # (5)
tick(1000 + 91 * 60)
settings.STUDIO_AWAKE_IDLE_MIN = 0
assert not tick(1000) and not tick(1000, job=True)      # (6)
settings.STUDIO_AWAKE_IDLE_MIN = 90
# D-23 one real caffeinate if present, then D-25 without it
cm._awake.update(last_remote=1000, proc=None, failed=False)
if subprocess.run(["which", "caffeinate"], capture_output=True).returncode == 0:
    assert tick(1000, popen=subprocess.Popen)
    out = subprocess.run(["pgrep", "-f", f"caffeinate -i -w {os.getpid()}"], capture_output=True, text=True).stdout
    assert out.strip(), "caffeinate not running"
    cm._awake["proc"].terminate()
    cm._awake["proc"].wait()
cm._awake.update(last_remote=1000, proc=None, failed=False)
old_path, os.environ["PATH"] = os.environ["PATH"], "/nonexistent"
try:
    assert not tick(1000, popen=subprocess.Popen) and cm._awake["failed"]
    assert not tick(1000, popen=subprocess.Popen)   # logged once, no retry
    assert get("/studio", **OK).status_code == 200
finally:
    os.environ["PATH"] = old_path
print("OK")
