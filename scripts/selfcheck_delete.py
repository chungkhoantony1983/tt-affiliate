"""Self-check of Studio video delete (issue #55): DELETE /api/studio/videos/{folder} moves the folder
into VIDEO_ROOT/_trash (recoverable), handles name collisions, enforces X-Studio / job lock / 404.
Runs against a temp VIDEO_ROOT with FastAPI TestClient: never touches real video folders.
Usage: .venv/bin/python scripts/selfcheck_delete.py   (prints OK or the failed assert)
"""
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "backend"))

T = Path(tempfile.mkdtemp(prefix="delete_check_")).resolve()
os.environ["VIDEO_ROOT"] = str(T)
for k in ("GEMINI_API_KEY", "DRIVE_FOLDER_ID", "BUFFER_API_KEY", "SPREADSHEET_ID", "GROQ_API_KEY", "CAPCUT_AUTO_EXPORT"):
    os.environ[k] = ""

from fastapi.testclient import TestClient  # noqa: E402
from app.api import studio  # noqa: E402
from app.creator_main import app  # noqa: E402

client = TestClient(app, base_url="http://127.0.0.1:8000")
HDR = {"X-Studio": "1"}


def make_video(name: str, payload: bytes, kind: str = "product", staged: bool = False) -> Path:
    d = T / kind / name
    d.mkdir(parents=True, exist_ok=True)
    if staged:
        (d / "script.json").write_text(json.dumps({"stage": "script_review", "segments": []}), encoding="utf-8")
    else:
        (d / "video.mp4").write_bytes(payload)
        (d / "script.json").write_text(json.dumps({"caption": name, "segments": []}), encoding="utf-8")
    return d


def listed_names() -> set:
    r = client.get("/api/studio/videos")
    assert r.status_code == 200, r.text
    return {v["folder"] for v in r.json()["videos"]}


try:
    # ---- 1. 403 without X-Studio header
    name1 = "20261130_100000_selfcheck_del_1"
    f1 = make_video(name1, b"video-1")
    assert name1 in listed_names()
    r = client.delete(f"/api/studio/videos/{name1}")
    assert r.status_code == 403 and f1.is_dir()
    print("1 403 without X-Studio OK")

    # ---- 2. success moves folder with files into _trash and disappears from GET /videos
    r = client.delete(f"/api/studio/videos/{name1}", headers=HDR)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["ok"] is True
    trash1 = Path(body["trash"])
    assert trash1.parent == T / "_trash" and trash1.name == name1
    assert not f1.exists() and (trash1 / "video.mp4").read_bytes() == b"video-1"
    assert (trash1 / "script.json").is_file()
    assert name1 not in listed_names()
    print("2 delete to _trash OK")

    # ---- 3. second folder with same name does not overwrite or nest into the first
    f2 = make_video(name1, b"video-2")
    assert name1 in listed_names()
    r2 = client.delete(f"/api/studio/videos/{name1}", headers=HDR)
    assert r2.status_code == 200, r2.text
    trash2 = Path(r2.json()["trash"])
    assert trash2 != trash1 and trash2.parent == T / "_trash"
    assert trash2.name.startswith(name1 + "_")
    assert not f2.exists() and not (trash1 / name1).exists()
    assert (trash1 / "video.mp4").read_bytes() == b"video-1"
    assert (trash2 / "video.mp4").read_bytes() == b"video-2"
    assert name1 not in listed_names()
    print("3 collision suffix OK")

    # ---- 4. view-only (no product.json) and staged folder (no video.mp4) are both deletable
    name_staged = "20261130_100001_selfcheck_staged"
    fs = make_video(name_staged, b"", staged=True)
    assert name_staged in listed_names()
    rs = client.delete(f"/api/studio/videos/{name_staged}", headers=HDR)
    assert rs.status_code == 200 and not fs.exists() and Path(rs.json()["trash"]).is_dir()
    assert name_staged not in listed_names()
    print("4 staged / view-only delete OK")

    # ---- 5. 409 while a job is running (fake the job)
    name_busy = "20261130_100002_selfcheck_busy"
    fb = make_video(name_busy, b"busy")

    class _FakeProc:
        def poll(self):
            return None

    studio._proc = _FakeProc()
    studio._job.clear()
    studio._job.update(action="render", folder=name_busy, log="")
    try:
        r_busy = client.delete(f"/api/studio/videos/{name_busy}", headers=HDR)
        assert r_busy.status_code == 409 and fb.is_dir()
    finally:
        studio._proc = None
        studio._job.clear()
    print("5 409 while job running OK")

    # ---- 6. 404 for unknown folder
    r_missing = client.delete("/api/studio/videos/20261130_999999_does_not_exist", headers=HDR)
    assert r_missing.status_code == 404
    print("6 404 unknown folder OK")

    print("ALL OK")
finally:
    shutil.rmtree(T, ignore_errors=True)
