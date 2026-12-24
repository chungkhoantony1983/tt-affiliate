"""Self-check of the scene clip upload (DR-0020, issue #146): GPS/device metadata is stripped, rotation stays,
a broken file is refused without leftovers. Temp dir, synthetic clips, TestClient: no network, no AI.
Usage: .venv/bin/python scripts/selfcheck_clip_upload.py   (prints ALL OK or the failed assert)
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
T = Path(tempfile.mkdtemp(prefix="clip_upload_check_"))
os.environ["VIDEO_ROOT"] = str(T / "vroot")
sys.path.insert(0, str(ROOT / "backend"))
sys.path.insert(0, str(ROOT))
try:
    import imageio_ffmpeg
    import video_paths
    from fastapi.testclient import TestClient
    from app.creator_main import app

    FF = imageio_ffmpeg.get_ffmpeg_exe()
    GPS = "location=+10.7769+106.7009/"

    def ff(*args):
        subprocess.run([FF, "-y", "-v", "error", *args], check=True)

    def info(p):
        return subprocess.run([FF, "-i", str(p)], capture_output=True, text=True).stderr

    ff("-f", "lavfi", "-i", "testsrc2=size=1280x720:rate=24:duration=2", "-pix_fmt", "yuv420p", "-metadata", GPS, str(T / "flat.mp4"))
    ff("-display_rotation", "90", "-i", str(T / "flat.mp4"), "-c", "copy", "-metadata", GPS, str(T / "rot.mov"))
    ff("-f", "lavfi", "-i", "testsrc2=size=720x1280:rate=24:duration=2", "-pix_fmt", "yuv420p", str(T / "clean.mp4"))
    assert "location" in info(T / "rot.mov") and "rotation of" in info(T / "rot.mov"), "fixture lacks GPS/rotation"

    d = video_paths.video_root() / "product" / "20260101_000000_x"
    d.mkdir(parents=True)
    json.dump({"segments": [{"kind": "product", "line": "a", "audio_line": "a", "sid": "s1", "audio_path": "audio_0.mp3"}]},
              open(d / "script.json", "w"))
    json.dump({"name": "x"}, open(d / "product.json", "w"))
    (d / "video.mp4").write_bytes(b"x")
    c = TestClient(app, base_url="http://127.0.0.1")
    url = f"/api/studio/videos/{d.name}/clip?index=0"
    post = lambda data: c.post(url, content=data, headers={"X-Studio": "1"})   # noqa: E731

    r = post((T / "rot.mov").read_bytes())                      # A: GPS stripped, rotation kept
    assert r.status_code == 200, r.text
    meta = info(d / "canh_1.mov")
    assert "location" not in meta and "10.7769" not in meta, "GPS kept in saved clip"
    assert "rotation of" in meta, "rotation lost"
    print("A mov: GPS stripped, rotation kept OK")

    r = post(b"\x00\x00\x00\x18ftypmp42" + b"\0" * 200)         # B: broken file
    assert r.status_code == 400, r.status_code
    assert not list(d.glob("_clip_tmp_*")), "temp file left behind"
    assert (d / "canh_1.mov").exists(), "good clip replaced by a refused upload"
    print("B broken file: 400, no leftovers OK")

    r = post((T / "clean.mp4").read_bytes())                    # C: clean mp4 accepted, replaces the .mov
    assert r.status_code == 200, r.text
    assert (d / "canh_1.mp4").exists() and not (d / "canh_1.mov").exists() and not list(d.glob("_clip_tmp_*"))
    print("C clean mp4 accepted OK")
    print("ALL OK")
finally:
    shutil.rmtree(T, ignore_errors=True)
