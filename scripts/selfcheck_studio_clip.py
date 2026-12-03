"""Self-check DR-0020 clip API (D-30..D-37, D-39, D-43, D-44, D-46, D-47) on a temp VIDEO_ROOT.
Run from the repo root: .venv/bin/python scripts/selfcheck_studio_clip.py"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

root = Path(tempfile.mkdtemp())
try:
    os.environ["VIDEO_ROOT"] = str(root)
    repo = Path(__file__).resolve().parent.parent
    sys.path[:0] = [str(repo / "backend"), str(repo)]

    import imageio_ffmpeg  # noqa: E402
    from fastapi.testclient import TestClient  # noqa: E402
    from PIL import Image  # noqa: E402

    import app.api.studio as st  # noqa: E402
    from app.creator_main import app  # noqa: E402

    ff = imageio_ffmpeg.get_ffmpeg_exe()
    f = root / "product" / "20261201_000000_test"
    f.mkdir(parents=True)
    (f / "video.mp4").write_bytes(b"x")
    (f / "product.json").write_text(json.dumps({"name": "SP", "price": 100000}))
    segs = [{"kind": "story", "line": f"câu {i}", "duration": 5.0, "audio_path": f"audio_{i}.mp3"} for i in range(3)]
    segs[0]["image_has_text"] = True
    (f / "script.json").write_text(json.dumps({"segments": segs, "tts_provider": "edge"}))
    (f / "canh_1.png").write_bytes(b"png")
    (f / "canh_1.mov").write_bytes(b"old")

    def clip(sec: float, path: Path) -> bytes:
        subprocess.run([ff, "-v", "error", "-y", "-f", "lavfi", "-i", f"color=c=red:s=720x1280:d={sec}",
                        "-pix_fmt", "yuv420p", str(path)], check=True)
        return path.read_bytes()

    def sc() -> dict:
        return json.loads((f / "script.json").read_text())

    c = TestClient(app, base_url="http://127.0.0.1:8000")
    H = {"X-Studio": "1"}
    base = f"/api/studio/videos/{f.name}"

    r = c.post(f"{base}/clip?index=0", content=clip(8, root / "a.mp4"), headers=H)
    assert r.status_code == 200, r.text
    print("D-47 long:", r.json()["clip_note"])
    assert (f / "canh_1.mp4").is_file() and not (f / "canh_1.mov").exists() and (f / "canh_1.png").is_file()
    assert "image_has_text" not in sc()["segments"][0] and sc()["needs_render"], "D-30"
    assert not list(f.glob("_clip_tmp_*"))

    r = c.post(f"{base}/clip?index=1", content=clip(2, root / "b.mp4"), headers=H)
    assert r.status_code == 200, r.text
    print("D-47 short:", r.json()["clip_note"])

    r = c.post(f"{base}/clip?index=2", content=clip(0.2, root / "tiny.mp4"), headers=H)
    assert r.status_code == 400 and "Clip quá ngắn" in r.json()["detail"] and "0,5" in r.json()["detail"], r.text

    assert c.post(f"{base}/clip?index=1", content=b"\x89PNG\r\n\x1a\n" + b"0" * 20, headers=H).status_code == 400  # D-31
    bad = b"\x00\x00\x00\x18ftypisom" + os.urandom(5000)
    r = c.post(f"{base}/clip?index=2", content=bad, headers=H)
    assert r.status_code == 400 and "không mở được" in r.text, r.text  # D-46
    assert not (f / "canh_3.mp4").exists() and not list(f.glob("_clip_tmp_*"))
    assert c.post(f"{base}/clip?index=2", content=b"\0" * (st.MAX_UPLOAD + 1), headers=H).status_code == 413  # D-32
    assert c.post(f"{base}/clip?index=0", content=bad).status_code == 403  # D-33
    clip_1s = clip(1, root / "c.mp4")
    assert c.post(f"{base}/clip?index=9", content=clip_1s, headers=H).status_code == 400

    d = c.get(base).json()
    s0 = d["segments"][0]
    assert s0["has_clip"] and s0["clip_url"].startswith(f"{base}/files/canh_1.mp4")
    assert s0["scene_duration"] == round(5.0 + st.SCENE_GAP_S, 1)
    assert d["segments"][2]["scene_duration"] == round(5.0 + st.SCENE_GAP_S + st.SCENE_END_HOLD_S, 1)
    assert d["is_legacy_render"] and d["has_ai_content"]
    g = c.get(f"{base}/files/canh_1.mp4")
    assert g.status_code == 200 and g.headers["content-type"] == "video/mp4"  # D-37
    assert g.headers["cache-control"] == "private, max-age=86400"
    g_img = c.get(f"{base}/files/canh_1.png")
    assert g_img.status_code == 200 and g_img.headers["cache-control"] == "no-store"
    for bad_name in ["..%2Fx.mp4", "canh_1.mp4.exe", "audio_0.mp3"]:
        assert c.get(f"{base}/files/{bad_name}").status_code == 404, bad_name

    # Missing/zero duration -> scene_duration is None and clip_note does not claim a duration
    data = sc()
    data["segments"][2]["duration"] = 0
    (f / "script.json").write_text(json.dumps(data))
    assert c.get(base).json()["segments"][2]["scene_duration"] is None
    r = c.post(f"{base}/clip?index=2", content=clip_1s, headers=H)
    assert r.status_code == 200 and "Cảnh dài" not in r.json()["clip_note"] and "ngắn hơn cảnh" not in r.json()["clip_note"], r.text
    assert c.delete(f"{base}/clip?index=2", headers=H).status_code == 200

    data = sc()
    data["segments"][2]["duration"] = 5.0
    data.pop("needs_render", None)
    (f / "script.json").write_text(json.dumps(data))
    put = {"segments": [{"line": s["line"], "text": "", "image_has_text": i == 1} for i, s in enumerate(segs)]}
    assert c.put(base, json=put, headers=H).status_code == 200
    assert sc()["segments"][1]["image_has_text"] and sc()["needs_render"]  # D-43

    Image.new("RGB", (64, 64)).save(root / "p.png")
    r = c.post(f"{base}/image?target=scene&index=1", content=(root / "p.png").read_bytes(), headers=H)
    assert r.status_code == 200, r.text
    assert "image_has_text" not in sc()["segments"][1]  # D-44

    # D-34: job-running branch
    class _RunningProc:
        def poll(self):
            return None

    st._proc = _RunningProc()
    st._job.clear()
    st._job.update(action="render", folder=f.name, log="")
    try:
        r = c.post(f"{base}/clip?index=0", content=clip_1s, headers=H)
        assert r.status_code == 409, r.text
        r = c.delete(f"{base}/clip?index=0", headers=H)
        assert r.status_code == 409, r.text
    finally:
        st._proc = None
        st._job.clear()

    assert c.delete(f"{base}/clip?index=0", headers=H).status_code == 200  # D-36
    assert not (f / "canh_1.mp4").exists() and (f / "canh_1.png").is_file()
    assert c.delete(f"{base}/clip?index=0", headers=H).status_code == 404

    data = sc()
    data["stage"] = "script_review"
    (f / "script.json").write_text(json.dumps(data))
    assert c.post(f"{base}/clip?index=0", content=clip_1s, headers=H).status_code == 409  # D-34

    # D-35: travel folder refuses clip upload and delete
    tf = root / "travel" / "20261201_000001_travel"
    tf.mkdir(parents=True)
    (tf / "video.mp4").write_bytes(b"x")
    (tf / "topic.json").write_text(json.dumps({"question": "Where to eat pho?"}))
    (tf / "script.json").write_text(json.dumps({"segments": [{"kind": "hook", "line": "Hi"}]}))
    tbase = f"/api/studio/videos/{tf.name}"
    r = c.post(f"{tbase}/clip?index=0", content=clip_1s, headers=H)
    assert r.status_code == 400 and r.json()["detail"] == "Video du lịch không dùng clip tự tải ở đây", r.text
    r = c.delete(f"{tbase}/clip?index=0", headers=H)
    assert r.status_code == 400 and r.json()["detail"] == "Video du lịch không dùng clip tự tải ở đây", r.text

    # D-39: hung subprocess is killed by _watch after STUDIO_JOB_TIMEOUT_S and logged with [JOB_TIMEOUT]
    old_timeout = st.STUDIO_JOB_TIMEOUT_S
    st.STUDIO_JOB_TIMEOUT_S = 1
    log_path = root / "timeout.log"
    log_path.write_text("", encoding="utf-8")
    proc = subprocess.Popen(["sleep", "30"], start_new_session=True)
    try:
        t0 = time.monotonic()
        st._watch(proc, log_path)
        elapsed = time.monotonic() - t0
        assert elapsed < 5, f"D-39 took {elapsed:.1f}s"
        assert proc.poll() is not None and proc.returncode < 0, f"D-39 rc={proc.returncode}"
        assert "[JOB_TIMEOUT]" in log_path.read_text(encoding="utf-8"), "D-39 log"
        st._proc = proc
        st._job.clear()
        st._job.update(action="render", folder=f.name, log=str(log_path))
        js = c.get("/api/studio/job").json()
        assert js["state"] == "error" and any("[JOB_TIMEOUT]" in n for n in js["notices"]), js
    finally:
        st.STUDIO_JOB_TIMEOUT_S = old_timeout
        st._proc = None
        st._job.clear()
        if proc.poll() is None:
            proc.kill()
            proc.wait()

    print("all ok")
finally:
    shutil.rmtree(root, ignore_errors=True)
