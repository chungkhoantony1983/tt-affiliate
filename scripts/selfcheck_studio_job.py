"""Self-check of the Studio job lock and Stop button (DR-0027, issue #58): job.pid lock that survives a Studio
restart, POST /job/cancel (SIGTERM then SIGKILL), "Tạo lỗi" folders. A fake demo.py (sleeps, optionally ignores
SIGTERM, spawns a grandchild) replaces the real one: no Groq, Gemini, Drive or Sheet. Temp VIDEO_ROOT + storage.
Usage: .venv/bin/python scripts/selfcheck_studio_job.py   (prints OK lines or the failed assert)
"""
import importlib
import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "backend"))

T = Path(tempfile.mkdtemp(prefix="job_check_")).resolve()
os.environ.update(VIDEO_ROOT=str(T / "vr"), STORAGE_PATH=str(T / "storage"))
for k in ("GEMINI_API_KEY", "DRIVE_FOLDER_ID", "BUFFER_API_KEY", "SPREADSHEET_ID", "GROQ_API_KEY", "CAPCUT_AUTO_EXPORT", "SCRIPT_REVIEW_AGENT"):
    os.environ[k] = ""

FAKE = T / "fake" / "demo.py"
FAKE.parent.mkdir()
FAKE.write_text('''import os, signal, subprocess, sys, time
from datetime import datetime
from pathlib import Path
if os.environ.get("FAKE_TRAP"):
    signal.signal(signal.SIGTERM, signal.SIG_IGN)
subprocess.Popen(["sleep", "120"])   # a grandchild like ffmpeg: must die with the group
if "--fake-create" in sys.argv:      # like run_one: the folder exists before the slow part
    d = Path(os.environ["VIDEO_ROOT"]) / "product" / (datetime.now().strftime("%Y%m%d_%H%M%S") + "_fake")
    d.mkdir(parents=True, exist_ok=True)
    (d / "anh_sp_1.jpg").write_bytes(b"x")
print("fake demo running", flush=True)
time.sleep(float(os.environ.get("FAKE_SECS", "120")))
sys.exit(int(os.environ.get("FAKE_EXIT", "0")))
''', encoding="utf-8")

from fastapi.testclient import TestClient  # noqa: E402
from app.api import studio  # noqa: E402
from app.creator_main import app  # noqa: E402

studio.DEMO = FAKE
client = TestClient(app, base_url="http://127.0.0.1:8000")
HDR = {"X-Studio": "1"}
LOCK = studio._logs_root() / "job.pid"
VR = T / "vr"


def make_video(name: str, kind: str = "product") -> Path:
    d = VR / kind / name
    d.mkdir(parents=True, exist_ok=True)
    (d / "video.mp4").write_bytes(b"video")
    (d / "product.json").write_text(json.dumps({"name": name}), encoding="utf-8")
    (d / "script.json").write_text(json.dumps({"caption": name, "segments": [{"kind": "product", "line": "a"}]}),
                                   encoding="utf-8")
    return d


def alive(pgid: int) -> bool:
    try:
        os.killpg(pgid, 0)
        return True
    except (ProcessLookupError, PermissionError):   # macOS: an unreaped zombie group answers EPERM
        return False


def age(folder: Path, secs: int = 2000) -> None:
    """Make a folder (and everything in it) look untouched for `secs` seconds."""
    old = time.time() - secs
    for root, dirs, files in os.walk(folder, topdown=False):
        for n in files + dirs + ["."]:
            os.utime(os.path.join(root, n), (old, old))


def forget_state() -> None:
    """What a Studio restart does to the process memory."""
    studio._proc = None
    studio._job.clear()


def wait_idle(timeout=15):
    end = time.time() + timeout
    while time.time() < end:
        if not studio._job_running():
            return
        time.sleep(0.1)
    raise AssertionError("job did not stop")


def kill_all() -> None:
    lock = studio._read_lock() if LOCK.exists() else {}
    if lock:
        try:
            os.killpg(lock["pgid"], signal.SIGKILL)
        except ProcessLookupError:
            pass
    if studio._proc is not None and studio._proc.poll() is None:
        try:
            os.killpg(studio._proc.pid, signal.SIGKILL)
        except (ProcessLookupError, PermissionError):
            pass
    time.sleep(0.3)
    LOCK.unlink(missing_ok=True)


try:
    V = make_video("20261212_100000_selfcheck_job_a")
    base = f"/api/studio/videos/{V.name}"

    # ---- D-1 lock written at start
    os.environ["FAKE_SECS"] = "120"
    r = client.post(base + "/render", headers=HDR)
    assert r.status_code == 200 and r.json()["state"] == "running", r.text
    lock = json.loads(LOCK.read_text(encoding="utf-8"))
    assert lock["pid"] == studio._proc.pid and lock["pgid"] == lock["pid"], lock
    assert lock["action"] == "render" and lock["folder"] == V.name and lock["version"] == 1, lock
    assert not list(LOCK.parent.glob("job.*tmp")), "tmp file left behind"
    print("D-1 OK")

    # ---- D-3 / E-1 restart: memory gone, job.pid still blocks
    forget_state()
    for call in (lambda: client.post(base + "/render", headers=HDR),
                 lambda: client.post("/api/studio/create", headers=HDR, json={"kind": "product", "name": "x"})):
        r = call()
        assert r.status_code == 409 and "Đang có một việc khác chạy" in r.json()["detail"], r.text
    j = client.get("/api/studio/job").json()
    assert j["state"] == "running" and j["action"] == "render" and j["folder"] == V.name, j
    importlib.reload(studio)   # a real restart: module re-imported, state is fresh
    studio.DEMO = FAKE
    assert studio._proc is None and not studio._job
    r = client.post(base + "/render", headers=HDR)
    assert r.status_code == 409, r.text
    assert client.get("/api/studio/job").json()["state"] == "running"
    print("D-3 / E-1 OK")

    # ---- D-18 review process is not touched by cancel
    review = subprocess.Popen(["sleep", "60"], start_new_session=True)
    studio._review_proc = review

    # ---- D-10 / D-11 / D-8 cancel an orphan (pgid from job.pid), grandchild dies too
    assert client.post("/api/studio/job/cancel").status_code == 403
    pgid = lock["pgid"]
    t0 = time.time()
    r = client.post("/api/studio/job/cancel", headers=HDR)
    took = time.time() - t0
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["state"] == "error" and body["error_kind"] == "cancelled", body
    assert any("[JOB_CANCELLED]" in n for n in body["notices"]), body
    assert took < 5 and not alive(pgid) and not LOCK.exists(), (took, alive(pgid), LOCK.exists())
    assert client.get("/api/studio/job").json()["error_kind"] == "cancelled"
    assert review.poll() is None, "review process must survive (D-18)"
    review.kill(); review.wait()
    assert V.is_dir() and (V / "video.mp4").read_bytes() == b"video"   # C-0027-2: files untouched
    print("D-8 / D-10 / D-18 OK")

    # ---- D-9 no job
    r = client.post("/api/studio/job/cancel", headers=HDR)
    assert r.status_code == 409 and r.json()["detail"] == studio.CANCEL_NO_JOB, r.text
    print("D-9 OK")

    # ---- D-2 normal exit drops the lock, state like before; a new job is accepted
    os.environ["FAKE_SECS"] = "0.3"
    for code in ("0", "3"):
        os.environ["FAKE_EXIT"] = code
        r = client.post(base + "/render", headers=HDR)
        assert r.status_code == 200, r.text
        wait_idle()
        time.sleep(0.2)
        assert not LOCK.exists()
        j = client.get("/api/studio/job").json()
        assert j["state"] == ("done" if code == "0" else "error"), j
        if code == "3":
            assert j["error_kind"] == "revoice", j
    print("D-2 OK")

    # ---- D-4 dead pid / D-5 reused pid and broken JSON
    LOCK.parent.mkdir(parents=True, exist_ok=True)
    dead = subprocess.Popen(["true"]); dead.wait()
    base_lock = {"version": 1, "action": "render", "folder": V.name, "log": str(T / "x.log"), "started_at": time.time()}
    other = subprocess.Popen(["sleep", "60"], start_new_session=True)   # alive, but not demo.py
    for text in (json.dumps({**base_lock, "pid": dead.pid, "pgid": dead.pid}),
                 json.dumps({**base_lock, "pid": other.pid, "pgid": other.pid}),
                 "{not json", "[1, 2]"):
        LOCK.write_text(text, encoding="utf-8")
        assert not studio._job_running() and not LOCK.exists(), text
    other.kill(); other.wait()
    forget_state()
    os.environ["FAKE_SECS"] = "120"; os.environ["FAKE_EXIT"] = "0"
    LOCK.write_text(json.dumps({**base_lock, "pid": dead.pid, "pgid": dead.pid}), encoding="utf-8")
    assert client.post(base + "/render", headers=HDR).status_code == 200
    print("D-4 / D-5 OK")

    # ---- D-11 approve cannot be stopped
    kill_all(); forget_state()
    studio._start_job("approve", V, ["--approve"])
    r = client.post("/api/studio/job/cancel", headers=HDR)
    assert r.status_code == 409 and r.json()["detail"] == studio.CANCEL_APPROVE, r.text
    assert alive(studio._proc.pid)
    print("D-11 OK")
    kill_all(); forget_state()

    # ---- D-6 orphan older than 20 minutes is killed and the lock dropped
    studio._start_job("render", V, ["--render-only"])
    lock = json.loads(LOCK.read_text(encoding="utf-8"))
    forget_state()
    lock["started_at"] -= 1300
    LOCK.write_text(json.dumps(lock), encoding="utf-8")
    assert not studio._job_running()
    time.sleep(0.5)
    assert not alive(lock["pgid"]) and not LOCK.exists()
    assert "[JOB_TIMEOUT]" in Path(lock["log"]).read_text(encoding="utf-8")
    print("D-6 OK")
    kill_all(); forget_state()

    # ---- D-7 process ignoring SIGTERM is killed after the grace period
    os.environ["FAKE_TRAP"] = "1"
    studio.CANCEL_GRACE_S = 10
    studio._start_job("render", V, ["--render-only"])
    pgid = studio._proc.pid
    time.sleep(0.6)   # let the fake install its handler
    t0 = time.time()
    r = client.post("/api/studio/job/cancel", headers=HDR)
    took = time.time() - t0
    assert r.status_code == 200 and r.json()["error_kind"] == "cancelled", r.text
    assert 9 <= took < 14 and not alive(pgid), (took, alive(pgid))
    os.environ.pop("FAKE_TRAP")
    print(f"D-7 OK (SIGKILL after {took:.1f}s)")

    # ---- D-13..D-16 / E-2 create job, cancel, "Tạo lỗi" folder
    forget_state()
    started = studio._start_create_job(None, ["--fake-create"])
    assert started["state"] == "running"
    time.sleep(0.8)
    created = [p for p in (VR / "product").iterdir() if p.name.endswith("_fake")]
    assert len(created) == 1, created
    listed = {v["folder"]: v for v in client.get("/api/studio/videos").json()["videos"]}
    assert created[0].name not in listed, "D-14: folder of the running create must stay hidden"
    r = client.post("/api/studio/job/cancel", headers=HDR)
    assert r.status_code == 200 and r.json()["error_kind"] == "cancelled", r.text
    assert created[0].is_dir() and (created[0] / "anh_sp_1.jpg").is_file()   # C-0027-2
    # fix 1: just stopped = still fresh, a CLI could be writing: not listed, not deletable (404)
    assert created[0].name not in {v["folder"] for v in client.get("/api/studio/videos").json()["videos"]}
    assert client.delete(f"/api/studio/videos/{created[0].name}", headers=HDR).status_code == 404
    (created[0] / "_work").mkdir()
    age(created[0])
    (created[0] / "_work" / "part.tmp").write_bytes(b"x")   # old folder, new file inside _work/
    assert created[0].name not in {v["folder"] for v in client.get("/api/studio/videos").json()["videos"]}
    age(created[0])
    listed = {v["folder"]: v for v in client.get("/api/studio/videos").json()["videos"]}
    item = listed[created[0].name]
    assert item["label"] == "create_failed" and item["has_video"] is False, item
    assert listed[V.name]["label"] != "create_failed"
    d = client.get(f"/api/studio/videos/{created[0].name}")
    assert d.status_code == 200 and d.json()["label"] == "create_failed", d.text
    (VR / "product" / "_bo_hidden").mkdir()
    assert "_bo_hidden" not in {v["folder"] for v in client.get("/api/studio/videos").json()["videos"]}
    # D-15 nothing else accepts it
    cb = f"/api/studio/videos/{created[0].name}"
    for method, path in (("post", "/render"), ("post", "/approve"), ("post", "/continue"), ("post", "/review"),
                         ("post", "/capcut"), ("get", "/video")):
        r = getattr(client, method)(cb + path, headers=HDR)
        assert r.status_code == 404, (path, r.status_code)
    # D-16 delete → _trash
    r = client.delete(cb, headers=HDR)
    assert r.status_code == 200, r.text
    assert not created[0].exists() and (VR / "_trash" / created[0].name / "anh_sp_1.jpg").is_file()
    assert created[0].name not in {v["folder"] for v in client.get("/api/studio/videos").json()["videos"]}
    print("D-13..D-16 / E-2 OK")

    # ---- fix 2: job ended by itself just before cancel → no "cancelled" mark, real state
    forget_state()
    os.environ["FAKE_SECS"] = "0.2"
    studio._start_job("render", V, ["--render-only"])
    wait_idle()
    time.sleep(0.3)
    real_live = studio._live_job
    gone = subprocess.Popen(["true"], start_new_session=True); gone.wait()
    fake = {"action": "render", "folder": V.name, "log": studio._job["log"], "pid": gone.pid,
            "pgid": gone.pid, "started_at": time.time()}
    calls = []
    studio._live_job = lambda: fake if not calls and not calls.append(1) else real_live()   # only cancel's first look
    logbefore = Path(studio._job["log"]).read_text(encoding="utf-8")
    r = client.post("/api/studio/job/cancel", headers=HDR)
    studio._live_job = real_live
    assert r.status_code == 200 and r.json().get("error_kind") != "cancelled" and r.json()["state"] == "done", r.text
    assert "[JOB_CANCELLED]" not in Path(studio._job["log"]).read_text(encoding="utf-8") and not studio._job.get("cancelled")
    assert Path(studio._job["log"]).read_text(encoding="utf-8") == logbefore
    print("fix 2 OK")

    # ---- fix 3: job.pid whose pgid is not its pid never makes us signal another group
    os.environ["FAKE_SECS"] = "120"
    forget_state()
    studio._start_job("render", V, ["--render-only"])
    other = subprocess.Popen(["sleep", "60"], start_new_session=True)
    lock = json.loads(LOCK.read_text(encoding="utf-8"))
    kill_all(); forget_state()
    LOCK.write_text(json.dumps({**lock, "pid": os.getpid(), "pgid": other.pid}), encoding="utf-8")
    assert client.post("/api/studio/job/cancel", headers=HDR).status_code == 409
    assert other.poll() is None and not LOCK.exists()
    other.kill(); other.wait()
    print("fix 3 OK")

    # ---- D-12 (part): cancelling `continue` leaves every file as it was; the layout selfcheck covers --continue recovery
    S = make_video("20261212_100100_selfcheck_job_b")
    (S / "script.json").write_text(json.dumps({"stage": "script_review", "segments": []}), encoding="utf-8")
    (S / "_rename_plan.json").write_text("{}", encoding="utf-8")
    before = {f.name: f.read_bytes() for f in S.iterdir()}
    forget_state()
    studio._start_job("continue", S, ["--continue"])
    time.sleep(0.4)
    assert client.post("/api/studio/job/cancel", headers=HDR).status_code == 200
    assert {f.name: f.read_bytes() for f in S.iterdir()} == before
    print("D-12 (files untouched) OK")

    # DR-0026 review: a non-string caption in script.json must not 500 the list
    W = make_video("20261212_100200_selfcheck_title")
    (W / "script.json").write_text(json.dumps({"caption": 7, "segments": [{"line": "x"}]}), encoding="utf-8")
    (W / "product.json").unlink(missing_ok=True)
    assert client.get("/api/studio/videos").status_code == 200
    assert client.get(f"/api/studio/videos/{W.name}").status_code == 200
    print("title non-string OK")
finally:
    try:
        kill_all()
    except Exception:
        pass
    shutil.rmtree(T, ignore_errors=True)

print("OK")
