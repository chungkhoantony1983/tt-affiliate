"""Self-check of DR-0029 phase 1a (own photos / clips): materialize + hash, prompt block, own_media validation,
scene plan order, no delogo on own clips, EXIF rotation, layout_hash, Drive skip, review info.
Fake Groq / TTS, real FFmpeg render on small files in a temp dir: no network, no Gemini, no Drive, no Sheet.
Usage: .venv/bin/python scripts/selfcheck_own_media.py   (prints OK or the failed assert)
"""
import contextlib
import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
T = Path(tempfile.mkdtemp(prefix="own_media_check_")).resolve()
os.chdir(T)
STAGING = T / "staging"
STAGING.mkdir()
for k in ("GEMINI_API_KEY", "DRIVE_FOLDER_ID", "BUFFER_API_KEY", "SPREADSHEET_ID", "CAPCUT_AUTO_EXPORT", "SCRIPT_REVIEW_AGENT"):
    os.environ[k] = ""
os.environ.update(GEMINI_TTS_USAGE_FILE=str(T / "g.json"), GROQ_API_KEY="fake", TTS_PROVIDER="edge", APPROVAL_MODE="web",
                  IMAGE_PROVIDER="manual", STUDIO_STAGING_DIR=str(STAGING), VIDEO_ROOT=str(T / "root"))
from PIL import Image  # noqa: E402
import demo  # noqa: E402
import layout_rules  # noqa: E402
import script_review  # noqa: E402

FF = demo._ffmpeg_bin()


def sh(*a):
    subprocess.run([FF, "-y", "-loglevel", "error", *a], check=True)


def make_inputs():
    sh("-f", "lavfi", "-i", "testsrc2=size=720x1280:rate=25:duration=2", "-pix_fmt", "yuv420p", str(STAGING / "tu_quay_1.mov"))
    im = Image.new("RGB", (400, 300), (200, 30, 30))   # landscape pixels, EXIF Orientation 6 -> displays 300x400
    ex = Image.Exif()
    ex[0x0112] = 6
    im.save(STAGING / "tu_quay_2.jpg", exif=ex)
    Image.new("RGB", (600, 600), (30, 30, 200)).save(STAGING / "anh_sp_1.jpg")


def tts(text, speaker, path, persona="nu_nam"):
    async def run():
        subprocess.run([FF, "-y", "-loglevel", "error", "-f", "lavfi", "-i", "sine=frequency=300:duration=1.5", "-b:a", "64k", path], check=True)
    return run()


prompts, reply = [], {}


class FakeGroq:
    def __init__(self, **kw):
        self.chat = types.SimpleNamespace(completions=types.SimpleNamespace(create=self.create))

    def create(self, **kw):
        prompts.append(kw["messages"][0]["content"])
        segs = [{"kind": "product", "line": f"Lời {i}", "text": "", "own_media": reply.get(i)} for i in range(3)]
        segs.append({"kind": "cta", "line": "Bấm giỏ hàng", "text": "", "own_media": 1})
        msg = types.SimpleNamespace(content=json.dumps({"segments": segs, "hook": "h", "caption": "c", "hashtags": ["#a"]}))
        return types.SimpleNamespace(choices=[types.SimpleNamespace(message=msg)])


sys.modules["groq"] = types.SimpleNamespace(Groq=FakeGroq)
demo._tts = tts
make_inputs()
ACK = {"self_shot": True, "self_bought": True, "no_private_info": True, "at": "2026-12-24T10:00:00"}
OWN = [{"n": 1, "label": "cam_tay", "note": "Cầm vừa tay", "type": "clip", "file": "/etc/passwd"},
       {"n": 2, "label": "can_chat_lieu", "note": "Vải dày\nvừa", "type": "image", "sha256": "x"},
       {"n": 3, "label": "khac", "note": "", "type": "image"}]   # n=3 has no staged file
SPEC = {"name": "Áo thử", "price": 100000, "category": "Thời trang", "selling_points": ["Vải cotton"], "images": ["anh_sp_1.jpg"],
        "own_media": OWN, "own_media_ack": ACK}


def run(spec, groq_own):
    time.sleep(1.1)   # folder names carry the second
    reply.clear()
    reply.update(groq_own)
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        res = demo.run_create(dict(spec), T / "root" / "product", "simple", True, gate=True)
    return Path(res["dir"]), buf.getvalue()


# D-6 / D-7 / D-17: prompt block, invalid numbers dropped, spec "file" ignored, spoof not copied
out, log = run(SPEC, {0: 1, 1: 9, 2: "abc"})
product = json.loads((out / "product.json").read_text(encoding="utf-8"))
script = json.loads((out / "script.json").read_text(encoding="utf-8"))
om = {e["n"]: e for e in product["own_media"]}
assert sorted(om) == [1, 2] and om[1]["file"] == "tu_quay_1.mov" and om[2]["file"] == "tu_quay_2.jpg", om
assert om[1]["type"] == "clip" and om[2]["type"] == "image" and om[2]["note"] == "Vải dày vừa"
for e in om.values():
    assert e["sha256"] == hashlib.sha256((out / e["file"]).read_bytes()).hexdigest()
assert product["own_media_ack"] == ACK and not [f for f in out.iterdir() if f.name.startswith("passwd")]
assert not list(STAGING.iterdir()), "staging not cleared (tu_quay_* too)"
p = prompts[-1]
assert "<<<Cầm vừa tay>>>" in p and "Cầm trên tay" in p and '"own_media": 1' in p and "<<<-" not in p or "Ghi chú: <<<-" in p
assert [s.get("own_media") for s in script["segments"]] == [1, None, None, None], script["segments"]
assert log.count("[OWN_MEDIA_SKIPPED]") >= 3 and "tu_quay_3: file not found" in log   # 9, "abc", cta's own_media 1... plus n=3
print("D-6/D-7/D-17 OK")

# Groq leaves every scene empty -> upload order fallback
make_inputs()
out2, _ = run(SPEC, {})
s2 = json.loads((out2 / "script.json").read_text(encoding="utf-8"))["segments"]
assert [s.get("own_media") for s in s2] == [1, 2, None, None], s2
print("fallback OK")

# D-11: no own_media -> prompt without any DR-0029 text; missing confirmation -> ignored
make_inputs()
plain = {k: v for k, v in SPEC.items() if not k.startswith("own_media")}
out3, _ = run(plain, {})
assert "own_media" not in prompts[-1] and "TỰ QUAY" not in prompts[-1] and "<<<-" not in prompts[-1].split("Ghi chú:")[1][:6]
assert "own_media" not in json.loads((out3 / "product.json").read_text(encoding="utf-8"))
make_inputs()
out4, log4 = run({**SPEC, "own_media_ack": {**ACK, "self_bought": False}}, {})
assert "own_media" not in json.loads((out4 / "product.json").read_text(encoding="utf-8")) and "confirmation" in log4
assert not list(STAGING.iterdir())
print("D-11 OK")

# layout_hash follows own_media; own_entries/valid_own_media
a = json.loads((out / "script.json").read_text(encoding="utf-8"))["segments"]
h1 = layout_rules.layout_hash(a)
a[1]["own_media"] = 2
assert layout_rules.layout_hash(a) != h1
assert set(layout_rules.valid_own_media(product["own_media"], out)) == {1, 2}
assert layout_rules.valid_own_media([{**om[1], "file": "../x.mov"}, {**om[2], "file": "tu_quay_1.mov"}], out) == {}

# review sees the list
rp = script_review.build_prompt({"segments": a}, product, "product")
assert '"own_media"' in rp and "Cận chất liệu" not in rp and '"label": "can_chat_lieu"' in rp

# Render: scene 1 = own clip (no delogo), scene 2 = own image rotated by EXIF, scene 3 = anh_sp
s = json.loads((out / "script.json").read_text(encoding="utf-8"))
s["segments"][0]["own_media"], s["segments"][1]["own_media"] = 1, 2
(out / "script.json").write_text(json.dumps(s, ensure_ascii=False), encoding="utf-8")
assert demo._load_image("tu_quay_2.jpg", out, 0).size == (300, 400)   # C-0029-1 (D-2 for the loader)
buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    s["stage"] = "script_review"
    demo.save_script(out, s)
    demo.continue_layout(out, revoice_all="edge")
r = buf.getvalue()
assert (out / "video.mp4").is_file(), r
line1 = next(x for x in r.splitlines() if x.strip().startswith("Scene 1:"))
assert "clip 2.0s" in line1 and "delogo" not in line1, line1   # D-20: 720x1280 own clip, no delogo
print("render own clip OK:", line1.strip())

# D-14 + D-20 control: canh_1.mp4 (720x1280) wins over own_media and DOES get delogo
shutil.copy(out / "tu_quay_1.mov", out / "canh_1.mp4")
buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    demo.render_video(json.loads((out / "script.json").read_text(encoding="utf-8")), product, str(out / "video.mp4"))
line1 = next(x for x in buf.getvalue().splitlines() if x.strip().startswith("Scene 1:"))
assert "delogo" in line1, line1
(out / "canh_1.mp4").unlink()

# issue #164: story scenes use own media too, ask for no character picture, and canh_N still wins
sc = json.loads((out / "script.json").read_text(encoding="utf-8"))
for seg, n in zip(sc["segments"], (1, 2)):
    seg.update(kind="story", own_media=n, image_prompt="x")
plan = demo._scene_plan(sc, product, out)
assert plan[0][5] == out / "tu_quay_1.mov" and plan[0][4] is None and plan[1][2].size == (300, 400), plan[:2]
assert demo.write_image_prompts(sc["segments"], out) == []
Image.new("RGB", (90, 160)).save(out / "canh_1.png")
plan = demo._scene_plan(sc, product, out)
assert plan[0][5] is None and plan[0][4] is not None and sc["segments"][0]["own_media"] == 1, plan[0]
(out / "canh_1.png").unlink()
st = {"segments": [{"kind": "story", "own_media": 1}, {"kind": "product", "own_media": 2}, {"kind": "cta", "own_media": 1}]}
demo._assign_own_media(st, product, out)
assert [x.get("own_media") for x in st["segments"]] == [1, 2, None], st
print("#164 story OK")

# D-9: file replaced -> hash mismatch -> scene falls back, [OWN_MEDIA_SKIPPED], field dropped
Image.new("RGB", (50, 50), (0, 0, 0)).save(out / "tu_quay_2.jpg")
sc = json.loads((out / "script.json").read_text(encoding="utf-8"))
buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    demo._scene_plan(sc, product, out)
assert "[OWN_MEDIA_SKIPPED] scene 2" in buf.getvalue() and "own_media" not in sc["segments"][1], buf.getvalue()
print("D-9 OK")

# Q-3: Drive skips tu_quay clips, keeps tu_quay photos
import drive_upload  # noqa: E402
sent = []
os.environ["DRIVE_FOLDER_ID"] = "root"
drive_upload._session = lambda: None
drive_upload._find_or_create_folder = lambda s_, n, parent: "f"
drive_upload._upload_file = lambda s_, p, folder, existing=None: sent.append(p.name) or {"md5Checksum": hashlib.md5(p.read_bytes()).hexdigest()}
drive_upload.upload_video_folder(out, "x", skip_clips=("tu_quay_",))
assert "tu_quay_2.jpg" in sent and "tu_quay_1.mov" not in sent and "product.json" in sent, sent
print("Q-3 OK")

shutil.rmtree(T, ignore_errors=True)
print("OK")
