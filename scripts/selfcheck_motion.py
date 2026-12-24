"""Self-check of the motion renderer (DR-0016): timing, shots, captions, boxed pictures, whoosh, clips,
failure handling, prompts.txt. Runs in a temp dir with synthetic voice and pictures: no network, no AI.
Usage: .venv/bin/python scripts/selfcheck_motion.py   (prints ALL OK or the failed assert)
"""
import hashlib
import json
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
T = Path(tempfile.mkdtemp(prefix="motion_check_"))
os.chdir(T)
os.environ.update(GEMINI_TTS_USAGE_FILE=str(T / "gemini-tts-usage.json"), VIDEO_ROOT=str(T / "vroot"), CAPCUT_AUTO_EXPORT="", VIDEO_MOTION="1", VIDEO_SFX="1")
import demo  # noqa: E402
import video_motion as vm  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402

FF = demo._ffmpeg_bin()
FPS = vm.FPS


def ff(*args):
    subprocess.run([FF, "-y", "-v", "error", *args], check=True)


def tone(path, secs):
    ff("-f", "lavfi", "-i", f"sine=frequency=300:duration={secs}", "-b:a", "128k", str(path))


def frames_of(path, stream="v"):
    """Decoded length in seconds of the video (frames) or audio (samples) stream."""
    if stream == "v":
        out = subprocess.run([FF, "-nostats", "-i", str(path), "-map", "0:v:0", "-f", "null", "-progress", "pipe:1", "-"],
                             capture_output=True, text=True).stdout
        return int(re.findall(r"frame=(\d+)", out)[-1]) / FPS
    return len(vm.decode_audio(FF, path)) / vm.RATE


def grab(video, n):
    out = T / "grab.png"
    ff("-i", str(video), "-vf", f"select='eq(n,{n})'", "-frames:v", "1", str(out))
    return Image.open(out).convert("RGB")


def noise(w, h, seed=1):
    rnd = random.Random(seed)
    return Image.frombytes("RGB", (w // 8, h // 8), rnd.randbytes(w // 8 * (h // 8) * 3)).resize((w, h), 0)


def diff(a, b):
    from PIL import ImageChops, ImageStat
    return sum(ImageStat.Stat(ImageChops.difference(a, b)).mean) / 3


# ---- 1. pure rules: shots, caption timing (D-4, D-29, D-16)
assert vm.plan_shots(225) == [75, 75, 75] and len(set(vm.shot_names(3, 3))) == 3
for f in range(1, 800):
    for first in (False, True):
        shots = vm.plan_shots(f, first)
        assert sum(shots) == f and max(shots) <= vm.SHOT_MAX_F, (f, first, shots)
        assert len(shots) == 1 or min(shots) >= (37 if first else 43), (f, first, shots)
assert vm.plan_shots(85, first=True)[0] == vm.HOOK_F   # 3.4 s opening scene changes at ~1.5 s
for scene in range(12):
    names = vm.shot_names(scene, 6)
    for a, b in zip(names, names[1:]):   # next shot starts clearly elsewhere than this one ends
        assert abs(vm.SHOTS[a][1] - vm.SHOTS[b][0]) >= 0.1 and abs(vm.SHOTS[a][7] - vm.SHOTS[b][6]) >= 0.1, (a, b)
    for n in vm.shot_names(scene, 4, has_text=True):
        z = vm.SHOTS[n]
        assert max(z[0], z[1], z[6], z[7]) <= 1.05 and z[2] == z[3] == .5 == z[4] == z[5]
assert sum(vm.split_frames(231, [10, 33, 7])) == 231
print("1 shot / timing rules OK")

# ---- 2. captions: 40 words, each chunk <= 2 lines, inside y 1250-1440 x 88-870 (D-3)
line = " ".join(["Sản", "phẩm", "được", "kiểm", "nghiệm", "rất", "kỹ", "lưỡng", "nghiêng", "Ở"] * 4)
chunks = demo.caption_chunks(line)
assert len(chunks) >= 2 and " ".join(" ".join(chunks).split()) == line
for c in chunks:
    layer = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    assert len(c.split("\n")) <= 2
    demo._text_block(draw, c.split("\n"), demo.CAPTION_Y, demo._font(demo.CAPTION_SIZE), stroke=5, gap=10)
    x0, y0, x1, y1 = layer.getbbox()
    assert x0 >= 88 and x1 <= 870 and y0 >= 1250 and y1 <= 1440, (c, layer.getbbox())
assert demo.caption_chunks("") == [] and demo.caption_chunks("Một") == ["Một"]
for text in ("Hãy xem xà phòng sinh dược mang lại hiệu quả thế nào nhé.",
             "Con đừng lo. Mẹ có xà bông sinh dược, đỡ ngay.",
             "Sạch da, dưỡng ẩm, hỗ trợ giảm mụn cơ thể.",
             "Sản phẩm sinh dược có chứng nhận, được nhiều gia đình tin dùng.",
             "Hai tay nâng lên trời, tập mỗi sáng."):
    got = demo.caption_chunks(text)
    rows = [r for c in got for r in c.split("\n")]
    assert " ".join(rows) == text and all(len(r.split()) > 1 for r in rows), got
    ends = {(a.split()[-1] + " " + b.split()[0]).lower() for a, b in zip(rows, rows[1:])}
    assert not ends & demo.CAPTION_PAIRS, got
    print("  ", " // ".join(c.replace("\n", " / ") for c in got))
names = vm.shot_names(0, 4, hook=True)
assert names[:2] == ["hook-big", "hook-wide"] and vm.shot_names(0, 1, hook=True) == ["hook-big"]
for a, b in zip(names, names[1:]):
    assert abs(vm.SHOTS[a][1] - vm.SHOTS[b][0]) >= 0.1 and abs(vm.SHOTS[a][7] - vm.SHOTS[b][6]) >= 0.1, (a, b)
print(f"2 captions OK ({len(chunks)} chunks)")

# ---- 3. boxed picture stays whole inside its box in every frame, bottom <= 1240 (D-29)
d = T / "box"
d.mkdir()
tone(d / "audio_0.mp3", 3.3)
red = Image.new("RGB", (1200, 900), (255, 0, 0))   # full-width picture with a green rim
ImageDraw.Draw(red).rectangle([0, 0, 1199, 899], outline=(0, 255, 0), width=30)
box = (0, 330, 1080, 1240)
blank = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
frames = vm.scene_frames(len(vm.decode_audio(FF, d / "audio_0.mp3")), 0.25)
scene = {"frames": frames, "group": "body", "base": Image.new("RGB", (1080, 1920), (0, 0, 60)),
         "fg": (red, box, 0), "has_text": False, "clip": None, "fill_from_clip": False,
         "layers": [(blank, frames)], "audio": d / "audio_0.mp3"}
vm.render(FF, [scene], str(d / "video.mp4"))
shots = vm.plan_shots(frames, first=True)
assert shots[0] == vm.HOOK_F
for n in (0, shots[0] - 1, shots[0] + vm.OVERLAP_F, frames - 1):
    im = grab(d / "video.mp4", n)
    mask = Image.eval(im.split()[1], lambda v: 255 if v > 150 else 0)   # the green rim
    x0, y0, x1, y1 = mask.getbbox()
    assert x0 > box[0] and y0 > box[1] and x1 < box[2] and y1 < box[3], (n, mask.getbbox())
    rows = mask.crop((x0, (y0 + y1) // 2, x1, (y0 + y1) // 2 + 1))
    assert rows.getpixel((3, 0)) and rows.getpixel((x1 - x0 - 4, 0)), "a side of the picture is cut off"
assert abs(frames_of(d / "video.mp4") - frames / FPS) < 1e-6
print("3 boxed picture OK")


def product_video(name, kinds, secs, extra=None):
    d = T / name
    d.mkdir()
    noise(900, 900, 3).save(d / "anh.png")
    noise(1080, 1920, 4).save(d / "canh_story.png")
    segs = []
    for i, (kind, s) in enumerate(zip(kinds, secs)):
        tone(d / f"audio_{i}.mp3", s)
        segs.append({"kind": kind, "speaker": "narrator", "line": "Một hai ba bốn năm sáu bảy tám", "text": "Nhãn",
                     "audio_path": str(d / f"audio_{i}.mp3"), "duration": s, "image_prompt": "A mother"})
        if kind == "story":
            shutil.copy(d / "canh_story.png", d / f"canh_{i + 1}.png")
    for k, v in (extra or {}).items():
        segs[k].update(v)
    script = {"hook": "Hook thử", "segments": segs}
    product = {"name": "x", "price": 189000, "images": ["anh.png"]}
    return d, script, product


def total_of(d, script):
    n = len(script["segments"])
    return sum(vm.scene_frames(len(vm.decode_audio(FF, d / f"audio_{i}.mp3")),
                               demo.GAP + (demo.END_HOLD if i == n - 1 else 0)) for i in range(n)) / FPS


def check_sync(d, script):
    want = total_of(d, script)
    v, a = frames_of(d / "video.mp4"), frames_of(d / "video.mp4", "a")
    assert abs(v - want) < 1e-3 and abs(a - want) <= 0.04, (v, a, want)   # picture: not one frame off
    assert not list(d.glob("_scene_*")) and not (d / vm.TMP_VIDEO).exists()


# ---- 4. 8 scenes: picture = voice = sum; whoosh only on group changes; text switches at scene start (D-5, D-6)
kinds = ["product", "story", "story", "story", "product", "product", "story", "cta"]
d, script, product = product_video("eight", kinds, [1.7, 1.3, 2.9, 4.1, 1.2, 0.9, 1.1, 1.4])
demo.render_video(script, product, str(d / "video.mp4"))
check_sync(d, script)
groups = ["body", "story", "story", "story", "body", "body", "story", "cta"]
scenes = [{"frames": 50, "group": g} for g in groups]
times = vm.whoosh_times(scenes, [0.3] * 8)
assert len(times) == 4
for at, boundary in zip(times, (2.0, 8.0, 12.0, 14.0)):
    assert boundary - 0.25 <= at and at + vm.WHOOSH_S <= boundary + 0.3, (at, boundary)
assert vm.whoosh_times(scenes, [0.0] * 8)[0] + vm.WHOOSH_S <= 2.0
print("4 eight scenes sync + whoosh OK")

# text is static while the picture moves, and changes exactly at the scene boundary (D-2, D-5)
d2 = T / "text"
d2.mkdir()
layers, scenes = [], []
for i, colour in enumerate(((255, 255, 255, 255), (255, 0, 255, 255))):
    tone(d2 / f"audio_{i}.mp3", 1.75)
    layer = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
    ImageDraw.Draw(layer).rectangle([100 + 300 * i, 100, 300 + 300 * i, 200], fill=colour)
    scenes.append({"frames": 50, "group": "story", "base": noise(1080, 1920, i), "fg": None, "has_text": False,
                   "clip": None, "fill_from_clip": False, "layers": [(layer, 50)], "audio": d2 / f"audio_{i}.mp3"})
vm.render(FF, scenes, str(d2 / "video.mp4"), sfx=False)
a, b, c = grab(d2 / "video.mp4", 5), grab(d2 / "video.mp4", 40), grab(d2 / "video.mp4", 50)
text_box = (110, 110, 290, 190)
assert diff(a.crop(text_box), b.crop(text_box)) < 3 and diff(a, b) > 3
assert diff(grab(d2 / "video.mp4", 49).crop(text_box), a.crop(text_box)) < 3
assert min(c.getpixel((500, 150))[0], c.getpixel((500, 150))[2]) > 200 and diff(c.crop(text_box), a.crop(text_box)) > 20
print("5 static text OK")

# ---- 6. one scene, very short scene (D-15, D-16)
d, script, product = product_video("one", ["product"], [2.0])
demo.render_video(script, product, str(d / "video.mp4"))
check_sync(d, script)
assert vm.whoosh_times([{"frames": 50, "group": "body"}], [0]) == []
d, script, product = product_video("short", ["product", "story", "cta"], [1.0, 0.5, 1.0])
demo.render_video(script, product, str(d / "video.mp4"))
check_sync(d, script)
print("6 one scene / short scene OK")

# ---- 7. clips: long, short with picture, short without picture, rotated, broken, audio-only (D-7..D-13)
d, script, product = product_video("clips", ["product", "product", "story", "story", "product", "product", "cta"],
                                   [1.5, 4.0, 4.0, 1.5, 1.5, 1.5, 1.5])


def clip(name, secs, size="720x1280", extra=()):
    ff("-f", "lavfi", "-i", f"testsrc2=size={size}:rate=24:duration={secs}", "-pix_fmt", "yuv420p", *extra, str(d / name))


clip("canh_1.mp4", 6, extra=("-metadata", "location=+10.7769+106.7009/"))   # GPS tag (#146); longer than the scene: cut
clip("canh_2.mp4", 1, "1920x1080")         # short, landscape, then shots on the product picture
clip("canh_3.mp4", 1)                      # story with both: clip wins, short -> shots on canh_3.png
clip("flat.mp4", 1, "1280x720")
ff("-display_rotation", "90", "-i", str(d / "flat.mp4"), "-c", "copy", str(d / "canh_4.mov"))   # rotated
(d / "canh_4.png").unlink()
(d / "canh_5.mp4").write_bytes(random.Random(5).randbytes(20000))
ff("-f", "lavfi", "-i", "sine=duration=2", "-c:a", "aac", str(d / "canh_6.mp4"))                 # sound only
assert vm.probe_clip(FF, d / "canh_1.mp4")[1] is True, "Gemini size gets delogo"
assert vm.probe_clip(FF, d / "canh_4.mov")[1] is False and vm.probe_clip(FF, d / "canh_2.mp4")[1] is False
demo.render_video(script, product, str(d / "video.mp4"))
check_sync(d, script)
meta = subprocess.run([FF, "-i", str(d / "video.mp4")], capture_output=True, text=True).stderr
assert "location" not in meta and "10.7769" not in meta, "clip GPS leaked into video.mp4 (#146)"
warned = [i + 1 for i, s in enumerate(script["segments"]) if s.get("clip_warning")]
assert warned == [5, 6], warned
freeze = subprocess.run([FF, "-i", str(d / "video.mp4"), "-vf", "freezedetect=d=0.5", "-an", "-f", "null", "-"],
                        capture_output=True, text=True).stderr
assert "freeze_start" not in freeze, freeze[-800:]
shutil.copy(d / "canh_1.mp4", d / "canh_5.mp4")
demo.render_video(script, product, str(d / "video.mp4"))
assert "clip_warning" not in script["segments"][4]
print("7 clips OK")

# cut-off file: the header still says 6 s, only part of it decodes; the rest is filled from the picture
ff("-i", str(d / "canh_1.mp4"), "-c", "copy", "-movflags", "+faststart", str(d / "fast.mp4"))
(d / "canh_5.mp4").write_bytes((d / "fast.mp4").read_bytes()[: (d / "fast.mp4").stat().st_size // 8])
demo.render_video(script, product, str(d / "video.mp4"))
check_sync(d, script)
print("7b cut-off clip OK:", script["segments"][4].get("clip_warning"))
shutil.copy(d / "canh_1.mp4", d / "canh_5.mp4")

# ---- 8. a failure leaves the old video.mp4 and no temp files (D-14), also in the classic renderer
old = hashlib.sha256((d / "video.mp4").read_bytes()).hexdigest()
(d / "_scene_9.mp4").write_bytes(b"left over")
real_run = vm.run


def boom(cmd, timeout):
    if str(cmd[-1]).endswith(vm.TMP_VIDEO):
        raise RuntimeError("join failed")
    return real_run(cmd, timeout)


vm.run = boom
for motion in ("1", "0"):
    os.environ["VIDEO_MOTION"] = motion
    try:
        demo.render_video(script, product, str(d / "video.mp4"))
        raise AssertionError("expected a failure")
    except RuntimeError:
        pass
    assert hashlib.sha256((d / "video.mp4").read_bytes()).hexdigest() == old
    assert not list(d.glob("_scene_*")) and not (d / vm.TMP_VIDEO).exists()
vm.run = real_run
os.environ["VIDEO_MOTION"] = "1"
try:
    vm.run([FF, "-f", "lavfi", "-i", "testsrc=size=1080x1920", "-f", "null", "-"], 1)
    raise AssertionError("no timeout")
except RuntimeError as e:
    assert "did not finish" in str(e)
print("8 failure / timeout OK")

# ---- 9. VIDEO_MOTION=0: classic renderer, picture = voice (Q-1), clips ignored (D-22)
os.environ["VIDEO_MOTION"] = "0"
script["segments"][0]["clip_warning"] = "old"
demo.render_video(script, product, str(d / "video.mp4"))
check_sync(d, script)
assert not any("clip_warning" in s for s in script["segments"])
os.environ["VIDEO_MOTION"] = "1"
print("9 classic renderer in sync OK")

# ---- 10. prompts.txt and needs_images with clips (D-20)
d, script, product = product_video("prompts", ["product", "story", "story"], [1, 1, 1])
segs = script["segments"]
(d / "canh_2.png").unlink()
(d / "canh_3.png").unlink()
(d / "canh_3.mp4").write_bytes(b"x")
assert demo.write_image_prompts(segs, d) == [2]
text = (d / "prompts.txt").read_text(encoding="utf-8")
assert text.count(demo.NO_TEXT_RULE) == 2 and "GỢI Ý CLIP (không bắt buộc) cho CẢNH 2" in text
assert "no talking, mouth closed, no product close-up" in text
(d / "canh_2.mp4").write_bytes(b"x")   # scene 2 has a clip: the suggestion moves to scene 3
(d / "canh_3.mp4").unlink()
demo.write_image_prompts(segs, d)
assert "cho CẢNH 3 —" in (d / "prompts.txt").read_text(encoding="utf-8")
(d / "canh_2.mp4").unlink()
(d / "canh_3.mp4").write_bytes(b"x")
segs[2]["clip_warning"] = "broken"
assert demo.write_image_prompts(segs, d) == [2, 3]
print("10 prompts OK")

import inspect   # #90: every render path, including a fresh --continue voicing, strips the Gemini burst first
assert "clean_gemini_audio(" in inspect.getsource(demo.render_and_check)
print("11 burst clean before render OK")
import math, struct, subprocess as _sp   # fake clip: long speech, silence, a short loud word at the end
_rate = demo.GEMINI_TTS_RATE
def _tone(sec, amp): return b"".join(struct.pack("<h", int(amp * math.sin(i * 0.3))) for i in range(int(_rate * sec)))
_pcm = _tone(1.5, 8000) + b"\0\0" * int(_rate * 0.1) + _tone(0.1, 8000)
_d = Path(T) / "clean2"; _d.mkdir()
_sp.run([demo._ffmpeg_bin(), "-v", "error", "-y", "-f", "s16le", "-ar", str(_rate), "-ac", "1", "-i", "-",
         str(_d / "audio_0.mp3")], input=_pcm, check=True)
_sc = {"tts_provider": "gemini", "segments": [{"duration": 1.7}]}
demo.clean_gemini_audio(_sc, _d)
_h = (_d / "audio_0.mp3").read_bytes()
assert demo.clean_gemini_audio(_sc, _d) == [] and (_d / "audio_0.mp3").read_bytes() == _h
_old_sig = _sc["segments"][0]["clean_size"]
os.utime(_d / "audio_0.mp3", ns=(1, 1))   # a new clip of the same size is not "already cleaned"
demo.clean_gemini_audio(_sc, _d)
assert _sc["segments"][0]["clean_size"] != _old_sig == [len(_h), _old_sig[1]]
print("12 second clean leaves the file alone; same-size new clip is rechecked OK")
# render fails after a cut: script.json still gets the new duration + clean_size
_d2 = Path(T) / "clean3"; _d2.mkdir(); shutil.copy(_d / "audio_0.mp3", _d2 / "audio_0.mp3")
_sp.run([demo._ffmpeg_bin(), "-v", "error", "-y", "-f", "s16le", "-ar", str(_rate), "-ac", "1", "-i", "-",
         str(_d2 / "audio_0.mp3")], input=_pcm, check=True)
_s3 = {"tts_provider": "gemini", "segments": [{"duration": 9.0}]}
(_d2 / "script.json").write_text(json.dumps(_s3))
def _boom(*a, **k): raise RuntimeError("render failed")
_old = demo.render_video; demo.render_video = _boom
try:
    demo.render_and_check(_d2, _s3, {})
except RuntimeError:
    pass
demo.render_video = _old
_saved = json.loads((_d2 / "script.json").read_text())["segments"][0]
assert _saved.get("clean_size") and _saved["duration"] < 9.0
print("13 script saved after a cut even if render fails OK")

shutil.rmtree(T, ignore_errors=True)
print("ALL OK")
