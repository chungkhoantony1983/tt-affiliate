"""Self-check of the Studio API for "Hàng tôi đã mua" (DR-0029 tranche 1a: D-1, D-2a, D-3..5, D-12 upload, D-16..19, D-23).
No demo.py, Groq, Gemini, Drive or Sheet: _start_create_job is replaced to capture the spec.
Usage: .venv/bin/python scripts/selfcheck_own_media_api.py"""
import io
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))
sys.path.insert(0, str(ROOT))
T = Path(tempfile.mkdtemp(prefix="own_media_api_")).resolve()
os.environ.update(VIDEO_ROOT=str(T / "vr"), STORAGE_PATH=str(T / "storage"), SCRIPT_REVIEW_AGENT="",
                  GEMINI_API_KEY="", GROQ_API_KEY="", DRIVE_FOLDER_ID="", BUFFER_API_KEY="", SPREADSHEET_ID="")

import imageio_ffmpeg  # noqa: E402
from fastapi import FastAPI  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from PIL import Image  # noqa: E402
import layout_rules  # noqa: E402
from app.api import studio  # noqa: E402

FF = imageio_ffmpeg.get_ffmpeg_exe()
app = FastAPI()
app.include_router(studio.router)
c = TestClient(app, base_url="http://127.0.0.1")
H = {"X-Studio": "1"}
captured = {}
studio._start_create_job = lambda spec, args=None: captured.update(spec=spec) or {"running": True}
STAGE = studio._staging_root()


def check(cond, msg):
    assert cond, msg
    print("ok:", msg)


def jpg(orientation=None, size=(400, 300)):
    im, out = Image.new("RGB", size, (200, 30, 30)), io.BytesIO()
    ex = Image.Exif()
    if orientation:
        ex[0x0112] = orientation
    ex[0x010F] = "SecretCam"
    im.save(out, "JPEG", exif=ex)
    return out.getvalue()


def clip(name, extra=(), secs=2):
    p = T / name
    subprocess.run([FF, "-y", "-v", "error", "-f", "lavfi", "-i", f"testsrc=size=160x284:rate=25:duration={secs}",
                    "-pix_fmt", "yuv420p", *extra, "-metadata", "location=+10.7769+106.7009/",
                    "-metadata", "creation_time=2020-01-02T03:04:05Z", str(p)], check=True)
    return p.read_bytes()


def up(n, data):
    return c.post(f"/api/studio/staging-own-media?n={n}", content=data, headers=H)


def staged_names():
    return sorted(f.name for f in STAGE.iterdir()) if STAGE.is_dir() else []


# --- X-Studio, n range (D-16)
check(c.post("/api/studio/staging-own-media?n=1", content=jpg()).status_code == 403, "no header -> 403")
check(c.delete("/api/studio/staging-own-media?n=1").status_code == 403, "delete no header -> 403")
check(up(0, jpg()).status_code == 400 and up(11, jpg()).status_code == 400, "n outside 1..10 -> 400")

# --- D-1: EXIF orientation applied, GPS/EXIF gone (also via /staging-image)
r = c.post("/api/studio/staging-image?slot=0", content=jpg(6), headers=H)
check(r.status_code == 200, "staging-image ok")
with Image.open(STAGE / r.json()["name"]) as im:
    check(im.size == (300, 400) and not im.getexif(), "staging-image: rotated 300x400, EXIF empty")

# --- D-3: 2 clips + 1 image
gps = clip("gps.mov", ["-f", "mov"])
r1, r2 = up(1, clip("a.mp4")), up(2, gps)
r3 = up(3, jpg(6))
check([x.status_code for x in (r1, r2, r3)] == [200, 200, 200], f"3 uploads ok {[x.text[:80] for x in (r1, r2, r3)]}")
check(r1.json()["type"] == "clip" and r3.json()["type"] == "image" and r2.json()["name"] == "tu_quay_2.mov", "types + names")
with Image.open(STAGE / "tu_quay_3.jpg") as im:
    check(im.size == (300, 400) and not im.getexif(), "own image rotated + EXIF removed")
# D-12 (upload part): no GPS / creation_time left in the staged clip
info = subprocess.run([FF, "-hide_banner", "-i", str(STAGE / "tu_quay_2.mov")], capture_output=True, text=True).stderr
check("location" not in info.lower() and "2020-01-02" not in info and "106.7009" not in info, "staged clip has no location/creation_time")
check(not [n for n in staged_names() if n.startswith("_tmp_")], "no _tmp_ left")
check(c.get(r3.json()["url"]).status_code == 200, "GET staged file")
# replace with another extension drops the old one
up(3, clip("b.mp4"))
check(staged_names().count("tu_quay_3.jpg") == 0 and "tu_quay_3.mp4" in staged_names(), "replace removes old extension")
up(3, jpg(6))

# --- D-5 / D-23 errors keep earlier files
before = staged_names()
check(up(4, b"hello world, not media").status_code == 400, "garbage -> 400")
r = up(4, b"\x00\x00\x00\x18ftypheic" + b"\x00" * 40)
check(r.status_code == 400 and "Tương thích nhất" in r.json()["detail"], "unreadable HEIC -> 400, says how to fix")
r = up(4, b"\x00\x00\x00\x18ftypmp42" + b"\x00" * 100)
check(r.status_code == 400 and "không mở được" in r.json()["detail"], "broken clip -> 400")
real_cap, studio.MAX_CLIP_UPLOAD = studio.MAX_CLIP_UPLOAD, 16 * 1024 * 1024
r = up(4, b"\x00\x00\x00\x18ftypmp42" + b"\x00" * (17 * 1024 * 1024))
studio.MAX_CLIP_UPLOAD = real_cap
check(r.status_code == 413 and "cắt ngắn" in r.json()["detail"], "clip over the cap -> 413 with next step")
r = up(4, jpg() + b"\x00" * (16 * 1024 * 1024))
check(r.status_code == 413, "big image -> 413")
check(staged_names() == before, "failed uploads leave staging untouched")


# --- issue #160: iPhone files are converted, not refused
def info_of(name):
    return subprocess.run([FF, "-hide_banner", "-i", str(STAGE / name)], capture_output=True, text=True).stderr


HDR10 = ["-c:v", "libx264", "-x264-params", "colorprim=bt2020:transfer=smpte2084:colormatrix=bt2020nc"]
r = up(4, clip("hdr.mov", HDR10, secs=22))
check(r.status_code == 200 and r.json()["name"] == "tu_quay_4.mp4" and "20 giây đầu" in r.json()["note"],
      f"long HDR clip -> converted {r.text[:200]}")
info = info_of("tu_quay_4.mp4")
check("h264" in info and "bt709" in info and "smpte2084" not in info and "Duration: 00:00:20" in info, "converted: H.264 SDR, 20 s")
check("106.7009" not in info and "2020-01-02" not in info, "converted clip has no location/creation_time")
real_cap, studio.MAX_UPLOAD = studio.MAX_UPLOAD, 1000
r = up(4, clip("heavy.mp4"))
studio.MAX_UPLOAD = real_cap
check(r.status_code == 200 and r.json()["note"] == "" and "x1920" in info_of("tu_quay_4.mp4"), "heavy SDR clip -> converted, not trimmed")
if Path("/usr/bin/sips").exists():
    (T / "p.jpg").write_bytes(jpg(6))
    subprocess.run(["/usr/bin/sips", "-s", "format", "heic", str(T / "p.jpg"), "--out", str(T / "p.heic")],
                   check=True, capture_output=True)
    heic = (T / "p.heic").read_bytes()
    check(studio._is_heic(heic), "test file is HEIC")
    r = up(4, heic)
    check(r.status_code == 200 and r.json()["name"] == "tu_quay_4.jpg", f"HEIC -> jpg {r.text[:200]}")
    with Image.open(STAGE / "tu_quay_4.jpg") as im:
        check(im.format == "JPEG" and im.size[0] < im.size[1] and not im.getexif(), "HEIC: upright, EXIF removed")
    r = c.post("/api/studio/staging-image?slot=1", content=heic, headers=H)
    check(r.status_code == 200 and r.json()["name"] == "anh_sp_2.jpg", "HEIC product picture ok")
c.delete("/api/studio/staging-own-media?n=4", headers=H)
check(not [x for x in staged_names() if x.startswith("_")], "no temp file left")

# --- D-4 / D-17 / D-18: /create
ACK = {"self_shot": True, "self_bought": True, "no_private_info": True}
OM = [{"n": 1, "label": "boc_hang", "note": "hộp đẹp", "file": "/etc/passwd"},
      {"n": 2, "label": "cam_tay", "note": ""}, {"n": 3, "label": "can_chat_lieu", "note": "vải"}]


def create(**kw):
    body = {"kind": "product", "name": "Áo thun", "price": 100000, "images": [], "own_media": OM, "own_media_ack": ACK}
    body.update(kw)
    return c.post("/api/studio/create", json=body, headers=H)


for k, text in studio.OWN_ACK_TEXT.items():
    r = create(own_media_ack={**ACK, k: False})
    check(r.status_code == 400 and text in r.json()["detail"] and sum(t in r.json()["detail"] for t in studio.OWN_ACK_TEXT.values()) == 1,
          f"missing {k} named exactly")
check(create(own_media_ack=None).status_code == 400, "no ack at all -> 400")
check(not (T / "vr").exists() or not list((T / "vr").rglob("*")), "no folder created by 400s")
for bad, why in (([{"n": 1, "label": "xyz"}], "unknown label"), ([{"n": 1, "label": "khac", "note": "x" * 81}], "note 81"),
                 ([{"n": 1, "label": "khac", "note": "a\nb"}], "newline"), ([{"n": 1, "label": "khac"}, {"n": 1, "label": "khac"}], "dup n"),
                 ([{"n": 11, "label": "khac"}], "n 11")):
    check(create(own_media=bad).status_code in (400, 422), f"{why} -> 400")
check(create(own_media=[{"n": 9, "label": "khac"}]).json()["detail"].startswith("File tự quay 9 không còn"), "missing staging file message")

captured.clear()
r = create()
check(r.status_code == 200, f"create ok {r.text[:120]}")
spec = captured["spec"]
check(spec["own_media"] == [{"n": 1, "label": "boc_hang", "note": "hộp đẹp", "type": "clip"},
                            {"n": 2, "label": "cam_tay", "note": "", "type": "clip"},
                            {"n": 3, "label": "can_chat_lieu", "note": "vải", "type": "image"}], "spec own_media (D-17: no file key)")
check(set(spec["own_media_ack"]) == {"self_shot", "self_bought", "no_private_info", "at"}, "spec ack has at")
captured.clear()
r = c.post("/api/studio/create", json={"kind": "product", "name": "Áo", "price": 100000, "images": []}, headers=H)
check("own_media" not in captured["spec"], "no own_media -> spec unchanged (D-11)")

# --- D-18: preview again clears them, stale own_media -> 400
studio._clear_staging()   # what /product-preview does first
r = create()
check(r.status_code == 400 and "không còn, hãy tải lại" in r.json()["detail"], "after preview: 400 gone")
up(1, clip("a.mp4")); up(2, clip("a.mp4")); up(3, jpg())
check(c.delete("/api/studio/staging-own-media?n=2", headers=H).status_code == 200 and "tu_quay_2.mp4" not in staged_names(), "delete one")
check(len([n for n in staged_names() if n.startswith("tu_quay_")]) == 2, "delete keeps the others")

# --- 2a: /videos/{f}/image target=product also cleans
base = studio.video_paths.base_dir("product")
f = base / "20260101_000000_ao"
f.mkdir(parents=True)
Image.new("RGB", (4, 4)).save(f / "anh_sp_1.jpg")
for i in (1, 2):
    Image.new("RGB", (8, 8)).save(f / f"tu_quay_{i}.jpg")
(f / "video.mp4").write_bytes(b"x")
segs = [{"sid": f"s{i + 1}", "kind": k, "line": f"Lời {i}", "text": "", "brief": "", "speaker": "narrator"}
        for i, k in enumerate(["product", "product", "cta"])]
segs[0]["own_media"] = 1
(f / "script.json").write_text(json.dumps({"segments": segs, "stage": "script_review", "next_sid": 4, "style": "simple", "hook": "h"}), "utf-8")
(f / "product.json").write_text(json.dumps({"name": "Áo", "price": 100000, "images": ["anh_sp_1.jpg"], "own_media": [
    {"n": 1, "file": "tu_quay_1.jpg", "type": "image", "label": "cam_tay", "note": "n1", "sha256": layout_rules.file_sha256(f / "tu_quay_1.jpg")},
    {"n": 2, "file": "tu_quay_2.jpg", "type": "image", "label": "boc_hang", "note": "", "sha256": layout_rules.file_sha256(f / "tu_quay_2.jpg")}]}), "utf-8")
r = c.post(f"/api/studio/videos/{f.name}/image?target=product&index=1", content=jpg(6), headers=H)
check(r.status_code == 200, f"product image upload {r.text[:100]}")
with Image.open(f / "anh_sp_2.jpg") as im:
    check(im.size == (300, 400) and not im.getexif(), "target=product: rotated, EXIF gone (2a)")

# --- video_detail
d = c.get(f"/api/studio/videos/{f.name}").json()
check([m["n"] for m in d["own_media"]] == [1, 2] and d["own_media"][0]["label_text"] == "Cầm trên tay" and d["own_media"][0]["url"], "detail own_media")
check(d["segments"][0]["picture"] == "own" and d["segments"][1]["picture"] == "link" and d["segments"][2]["picture"] is None, "pictures")
check(d["own_first_missing"] is False and d["segments"][1]["own_media_warning"] and d["segments"][0]["own_media_warning"] == "", "warnings")
check(c.get(d["own_media"][0]["url"]).status_code == 200, "tu_quay served (SERVED_FILE)")
(f / "canh_1.mp4").write_bytes(b"x")
d = c.get(f"/api/studio/videos/{f.name}").json()
check(d["segments"][0]["picture"] == "clip" and "không dùng hình tự quay 1" in d["segments"][0]["own_media_warning"] and d["own_first_missing"], "clip covers own (D-14)")
(f / "canh_1.mp4").unlink()

# --- D-19 / PUT /layout own_media
def layout(mod):
    scenes = [{"sid": s["sid"], "kind": s["kind"], "line": s["line"], "text": "", "brief": ""} for s in segs]
    for i, extra in mod.items():
        scenes[i].update(extra)
    return c.put(f"/api/studio/videos/{f.name}/layout", json={"scenes": scenes}, headers=H)
sj = lambda: json.loads((f / "script.json").read_text("utf-8"))["segments"]
check(layout({}).status_code == 200 and sj()[0]["own_media"] == 1, "old page (no own_media field) keeps the pick (D-19)")
check(layout({1: {"own_media": 2}}).status_code == 200 and sj()[1]["own_media"] == 2, "set own_media on scene 2")
check(layout({0: {"own_media": None}}).status_code == 200 and "own_media" not in sj()[0] and sj()[1]["own_media"] == 2, "null clears, others kept")
check(layout({0: {"own_media": 7}}).status_code == 400, "n not in product.json -> 400")
check(layout({2: {"own_media": 1}}).status_code == 400, "cta cannot take own_media")
check(sj()[1]["own_media"] == 2, "failed PUT left script.json alone")
Image.new("RGB", (9, 9)).save(f / "tu_quay_2.jpg")   # file swapped: sha256 no longer matches (C-0029-4)
check(layout({0: {"own_media": 2}}).status_code == 400, "swapped file -> cannot be assigned")
d = c.get(f"/api/studio/videos/{f.name}").json()
check(d["own_media"][1]["available"] is False and d["segments"][1]["picture"] == "link", "swapped file shows as unavailable")
# --- issue #164: story scenes take own media; a character picture still wins
s = json.loads((f / "script.json").read_text("utf-8"))
s["segments"][0].update(kind="story")
s["style"] = "story"
s["segments"][0].pop("own_media", None)
(f / "script.json").write_text(json.dumps(s), "utf-8")
check(c.get(f"/api/studio/videos/{f.name}").json()["own_first_missing"], "story hook without own media: reminder")
r = layout({0: {"own_media": 1}})
check(r.status_code == 200 and sj()[0]["own_media"] == 1, f"story scene takes own_media {r.text[:200]}")
d = c.get(f"/api/studio/videos/{f.name}").json()
check(d["segments"][0]["picture"] == "own" and not d["own_first_missing"], "story hook shows the own clip")

# --- /suggest-concepts hands labels + notes to demo.py
real_run, seen = subprocess.run, {}
def fake_run(cmd, **k):
    seen.update(json.loads(Path(cmd[-1]).read_text("utf-8")))
    return subprocess.CompletedProcess(cmd, 0, json.dumps({"concepts": [{"hook": "h", "opening_line": "o"}]}), "")
subprocess.run = fake_run
own = [{"n": 1, "label": "cam_tay", "note": "vải dày"}]
r = c.post("/api/studio/suggest-concepts", json={"name": "Áo", "own_media": own}, headers=H)
subprocess.run = real_run
check(r.status_code == 200 and seen["own_media"] == own, "suggest-concepts passes own_media")
print("ALL OK")
