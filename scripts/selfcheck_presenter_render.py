"""Self-check of the presenter in the product / topic renderer and of demo.py --presenter-lipsync (DR-0025 item B).

Temp dir, fake face images (solid red), the in-process fake lip-sync provider (PRESENTER_LIPSYNC=fake): no network,
no Hedra / Gemini / Groq / Drive / Sheet, no money. Covers: FFmpeg join command identical to HEAD when the presenter
is off (D-11/12), face clips on the scene streams (full + split) under the text, corner fallback, exit 9 / 13 order,
--estimate stdout = one JSON line, cache reuse, post.txt AI label, presenter_pieces / presenter_claims in script.json.
Usage: .venv/bin/python scripts/selfcheck_presenter_render.py   (prints ALL OK or the failed assert)
"""
import importlib.util
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
T = Path(tempfile.mkdtemp(prefix="presenter_render_"))
CONTENT, PD = T / "content", T / "pd"
ENV = dict(PRESENTER_DIR=str(PD), PRESENTER_CONTENT_DIR=str(CONTENT), VIDEO_ROOT=str(T / "vroot"),
           PRESENTER_LIPSYNC="fake", PRESENTER_BUDGET_USD="10", PRESENTER_LIPSYNC_MAX_S="12",
           PRESENTER_LIPSYNC_POLL_S="1", PRESENTER_LIPSYNC_MODEL="m-test", HEDRA_API_KEY="",
           GEMINI_API_KEY="", GROQ_API_KEY="", DRIVE_FOLDER_ID="", BUFFER_API_KEY="", SPREADSHEET_ID="", TTS_PROVIDER="edge",
           CAPCUT_AUTO_EXPORT="", VIDEO_MOTION="1", VIDEO_SFX="0", GEMINI_TTS_USAGE_FILE=str(T / "usage.json"))
os.environ.update(ENV)
os.chdir(T)
import demo  # noqa: E402
import presenter as P  # noqa: E402
import video_motion as vm  # noqa: E402
from PIL import Image  # noqa: E402

FF = demo._ffmpeg_bin()
RED = (220, 30, 30)


def ff(*a):
    subprocess.run([FF, "-y", "-v", "error", *a], check=True)


def is_red(px):
    return px[0] > 150 and px[1] < 90 and px[2] < 90


def grab(video, t):
    out = T / "grab.png"
    ff("-ss", f"{t:.3f}", "-i", str(video), "-frames:v", "1", str(out))
    return Image.open(out).convert("RGB")


def make_presenters():
    CONTENT.mkdir(parents=True)
    for jp in sorted((ROOT / "content" / "presenters").glob("*.json")):
        d = json.loads(jp.read_text(encoding="utf-8"))
        w = max(max(i["portrait"][2], i["crop"][2], i["mouth"][2]) for i in d["images"]) + 8
        h = max(max(i["portrait"][3], i["crop"][3], i["mouth"][3]) for i in d["images"]) + 8
        (PD / d["id"]).mkdir(parents=True, exist_ok=True)
        for im in d["images"]:
            p = PD / d["id"] / im["file"]
            Image.new("RGB", (w, h), RED).save(p)
            im["sha256"] = P.sha256_file(p)
        (CONTENT / jp.name).write_text(json.dumps(d), encoding="utf-8")


def product_folder(name, secs, presenter, lines=None, kinds=None, topic=False, extra=None):
    d = T / name
    d.mkdir()
    Image.new("RGB", (900, 900), (30, 60, 120)).save(d / "anh.png")
    segs = []
    for i, s in enumerate(secs):
        ff("-f", "lavfi", "-i", f"sine=frequency={300 + 37 * i}:duration={s}", "-b:a", "128k", str(d / f"audio_{i}.mp3"))
        line = (lines or {}).get(i, "Một hai ba bốn năm sáu bảy tám")
        segs.append({"kind": (kinds or ["product"] * len(secs))[i], "speaker": "narrator", "line": line,
                     "audio_line": line, "text": "Nhãn", "audio_path": str(d / f"audio_{i}.mp3"), "duration": s})
    script = {"hook": "Hook thử", "voice_persona": "nam_bac", "tts_provider": "edge", "segments": segs}
    if presenter:
        script["presenter"] = presenter
    script.update(extra or {})
    product = {"name": "x", "price": 189000, "images": ["anh.png"]}
    if topic:
        product["kind"] = "topic"
    (d / "script.json").write_text(json.dumps(script), encoding="utf-8")
    (d / "product.json").write_text(json.dumps(product), encoding="utf-8")
    return d


def cli(*args):
    env = dict(os.environ)
    return subprocess.run([sys.executable, str(ROOT / "demo.py"), *args], capture_output=True, text=True, env=env, cwd=T)


ON = {"id": "chang-trai-san-pham", "image": 0, "layout": "xen_ke", "position": "auto", "on": True}
make_presenters()
SECS = [4.0, 3.5, 3.5, 3.5, 3.0, 3.5]

# ---- 1. presenter off: the join command is the one of HEAD (D-11/12)
src = subprocess.run(["git", "-C", str(ROOT), "show", "origin/main:video_motion.py"], capture_output=True, text=True)
if src.returncode != 0:   # no origin/main in this clone: the previous commit is the next best reference
    src = subprocess.run(["git", "-C", str(ROOT), "show", "HEAD:video_motion.py"], capture_output=True, text=True)
if src.returncode == 0:
    (T / "vm_head.py").write_text(src.stdout, encoding="utf-8")
    spec = importlib.util.spec_from_file_location("vm_head", T / "vm_head.py")
    vm_head = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(vm_head)
    d = product_folder("regress", [2.0, 1.6, 1.6], None)
    script, product = json.loads((d / "script.json").read_text()), json.loads((d / "product.json").read_text())
    scenes = demo._motion_scenes(script, product, d)

    def capture(mod, **kw):
        cmds, orig = [], mod.run

        def spy(cmd, timeout):
            cmds.append(list(cmd))
            return orig(cmd, timeout)
        mod.run = spy
        try:
            mod.render(FF, scenes, str(d / "video.mp4"), **kw)
        finally:
            mod.run = orig
        return [c for c in cmds if "[vout]" in " ".join(c)][0]

    base = capture(vm_head, sfx=False)
    assert capture(vm, sfx=False) == base, "no presenter argument: command differs from HEAD"
    assert capture(vm, sfx=False, presenter=P.build_plan(d, script, "product", [], None, "male")) == base, "off plan differs"
    print("1 presenter off: join command identical to HEAD OK")
else:
    print("1 skipped (no git HEAD)")

# ---- 2. --presenter-lipsync order: stage -> 9, stale line -> 13, no presenter -> nothing
d = product_folder("staged", [2.0, 2.0], ON, extra={"stage": "script_review"})
assert cli("--presenter-lipsync", str(d)).returncode == 9
d = product_folder("stale", [2.0, 2.0], ON)
s = json.loads((d / "script.json").read_text())
s["segments"][1]["line"] = "Câu đã sửa chưa đọc lại"
(d / "script.json").write_text(json.dumps(s))
r = cli("--presenter-lipsync", str(d))
assert r.returncode == 13, (r.returncode, r.stderr[-300:])
d = product_folder("nopres", [2.0, 2.0], None)
r = cli("--presenter-lipsync", str(d), "--estimate")
assert r.returncode == 0 and json.loads(r.stdout.strip().splitlines()[-1])["status"] == "nothing", (r.stdout, r.stderr[-300:])
r = cli("--estimate")
assert r.returncode != 0
print("2 exit 9 / 13 / nothing OK")

# ---- 3. estimate -> one JSON line; run (fake provider) -> clips; second run -> nothing; estimate after = cached
d = product_folder("main", SECS, ON, lines={4: "Mình đã dùng và rất thích nó"})
r = cli("--presenter-lipsync", str(d), "--estimate")
assert r.returncode == 0, r.stderr[-500:]
lines = r.stdout.strip().splitlines()
assert len(lines) == 1, f"estimate stdout must be one JSON line, got {lines}"
est = json.loads(lines[0])
assert est["status"] == "estimate" and est["need"] >= 2 and est["estimate_usd"] > 0, est
assert est["layout"] == "xen_ke" and est["render_layout"] == "goc" and est["pieces"][0]["scene"] == 0 and not est["pieces"][0]["cached"], est
assert est["record"]["keys"] and est["record"]["usd"] == est["estimate_usd"], est
assert not (PD / "_cache").exists() or not list((PD / "_cache").glob("*.mp4")), "estimate must not create clips"
assert not (PD / "_spend.json").exists() or not json.loads((PD / "_spend.json").read_text()), "estimate must not spend"
modes = [(p["scene"], p["mode"]) for p in est["pieces"]]
assert (0, "full") in modes and (1, "split") in modes, modes
r = cli("--presenter-lipsync", str(d))
assert r.returncode == 0, r.stderr[-500:]
out = json.loads(r.stdout.strip().splitlines()[-1])
assert out["status"] == "ok" and len(out["done"]) == est["need"], out
assert "[LIPSYNC_PROGRESS]" in r.stdout
assert "[LIPSYNC_REBUILT]" in r.stdout and out.get("rebuilt") is True, r.stdout[-400:]   # Q-11: the job rebuilds video.mp4
after = json.loads((d / "script.json").read_text())
assert not after.get("needs_render") and (d / "video.mp4").is_file() and after.get("presenter_layout") == "xen_ke", after.keys()
assert [p["mode"] for p in after["presenter_pieces"] if p["scene"] in (0, 1)] == ["full", "split"]
assert after["presenter_claims"] and after["presenter_claims"][0]["scene"] == 4   # C-0025-1 refreshed by that rebuild
r = cli("--presenter-lipsync", str(d))
assert json.loads(r.stdout.strip().splitlines()[-1])["status"] == "nothing"
print(f"3 estimate / run / cache OK ({est['need']} clips, ${est['estimate_usd']})")

# ---- 4. render with the clips: face full screen at the hook, split at scene 1, text on top, claims recorded
script, product = json.loads((d / "script.json").read_text()), json.loads((d / "product.json").read_text())
demo.render_video(script, product, str(d / "video.mp4"))
assert [p["mode"] for p in script["presenter_pieces"] if p["scene"] in (0, 1)] == ["full", "split"]
assert script["presenter_claims"] and script["presenter_claims"][0]["scene"] == 4, script.get("presenter_claims")
n = len(SECS)
fr = [vm.scene_frames(len(vm.decode_audio(FF, d / f"audio_{i}.mp3")), demo.GAP + (demo.END_HOLD if i == n - 1 else 0))
      for i in range(n)]
t0, t1 = fr[0] / 25, (fr[0] + fr[1]) / 25
im = grab(d / "video.mp4", 0.8)
assert is_red(im.getpixel((30, 700))) and is_red(im.getpixel((1050, 1100))), "hook: face not full screen"
im = grab(d / "video.mp4", 3.6)
assert not is_red(im.getpixel((30, 700))), "face still shown after the piece ended"
im = grab(d / "video.mp4", t0 + 0.9)
assert is_red(im.getpixel((30, 300))) and not is_red(im.getpixel((30, 1700))), "split: face on top, picture below"
assert not (d / "post.txt").exists()
demo.publish_to_tiktok(str(d / "video.mp4"), script, product)
post = (d / "post.txt").read_text(encoding="utf-8")
assert "Video có người dẫn do AI tạo" in post, post
try:
    demo.publish(d, script, product)
    raise AssertionError("claims must block publish")
except SystemExit as e:
    assert e.code == demo.EXIT_NOT_READY
print("4 render (full + split + claims + post.txt) OK")

# ---- 5. missing hook clip -> whole video uses the corner still; presenter off again -> keys removed
d2 = product_folder("corner", [3.5, 3.0, 3.0], ON)
script, product = json.loads((d2 / "script.json").read_text()), json.loads((d2 / "product.json").read_text())
demo.render_video(script, product, str(d2 / "video.mp4"))
assert script["presenter_pieces"] is not None and script.get("presenter_claims") == []
sc = demo._motion_scenes(script, product, d2)
plan = demo._presenter_plan(d2, script, product, sc)
assert plan.layout == "goc" and any(p["position"] for p in plan.goc)
box = next(p["box"] for p in plan.goc if p["scene"] == 1 and p["position"])
im = grab(d2 / "video.mp4", sum(fr[:0]) + 3.5 + 1.2)
cx, cy = box[0] + box[2] // 2, box[1] + box[3] // 2
assert is_red(im.getpixel((cx, cy))), f"corner still missing at {(cx, cy)}"
script["presenter"]["on"] = False
demo.render_video(script, product, str(d2 / "video.mp4"))
assert "presenter_pieces" not in script and "presenter_claims" not in script
print("5 corner fallback + off OK")

# ---- 6. a broken presenter id never stops the render (C-0025-5)
d3 = product_folder("broken", [2.0, 2.0], dict(ON, id="khong-co"))
script, product = json.loads((d3 / "script.json").read_text()), json.loads((d3 / "product.json").read_text())
demo.render_video(script, product, str(d3 / "video.mp4"))
assert (d3 / "video.mp4").is_file() and "presenter_pieces" not in script
print("6 broken presenter id OK")
# ---- 7. --estimate writes nothing: no audio, no script.json; Gemini audio still to clean -> needs_render (reviewer 4, techlead 6)
def snapshot(d):
    return {f.name: f.read_bytes() for f in sorted(d.iterdir()) if f.is_file()}


d4 = product_folder("est_ro", [3.1, 2.6, 2.6], ON)
before = snapshot(d4)
r = cli("--presenter-lipsync", str(d4), "--estimate")
assert r.returncode == 0 and json.loads(r.stdout.strip().splitlines()[-1])["status"] == "estimate", (r.stdout, r.stderr[-300:])
assert snapshot(d4) == before, "--estimate changed a file of the folder"
d5 = product_folder("est_gem", [3.3, 2.7, 2.7], ON)
s5 = json.loads((d5 / "script.json").read_text())
s5["tts_provider"] = "gemini"
(d5 / "script.json").write_text(json.dumps(s5), encoding="utf-8")
before = snapshot(d5)
r = cli("--presenter-lipsync", str(d5), "--estimate")
res5 = json.loads(r.stdout.strip().splitlines()[-1])
assert r.returncode == 0 and res5["status"] == "needs_render" and snapshot(d5) == before, (r.stdout, r.stderr[-300:])
print("7 --estimate is read-only (+ needs_render for unclean Gemini audio) OK")

# ---- 8. --max-usd: a price more than 20 % above the confirmed one sends no job (exit 15, no money); within 20 % runs
d6 = product_folder("maxusd", [3.4, 2.8, 2.8], ON)
est6 = json.loads(cli("--presenter-lipsync", str(d6), "--estimate").stdout.strip().splitlines()[-1])
clips_before = len(list((PD / "_cache").glob("*.mp4")))
spend_before = (PD / "_spend.json").read_bytes() if (PD / "_spend.json").exists() else b""
r = cli("--presenter-lipsync", str(d6), "--max-usd", f"{est6['estimate_usd'] / 2:.4f}")
out6 = json.loads(r.stdout.strip().splitlines()[-1])
assert r.returncode == demo.EXIT_LIPSYNC_PRICE_CHANGED and out6["status"] == "price_changed" and not out6["done"], (r.returncode, out6)
assert len(list((PD / "_cache").glob("*.mp4"))) == clips_before
assert ((PD / "_spend.json").read_bytes() if (PD / "_spend.json").exists() else b"") == spend_before
r = cli("--presenter-lipsync", str(d6), "--max-usd", f"{est6['estimate_usd'] / 1.1:.4f}")
assert r.returncode == 0 and json.loads(r.stdout.strip().splitlines()[-1])["status"] == "ok", (r.returncode, r.stdout[-300:])
print("8 --max-usd price_changed (exit 15) / within 20 % OK")

# ---- 9. the rebuild fails after the clips are made: exit 14, needs_render stays, the clips are kept (Q-11)
import contextlib  # noqa: E402
import io  # noqa: E402
d7 = product_folder("rebuild_fail", [3.6, 2.9, 2.9], ON)
orig_render_only = demo.render_only


def boom(*a, **k):
    raise RuntimeError("ffmpeg exploded")


demo.render_only = boom
buf = io.StringIO()
with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(io.StringIO()):
    code = demo.presenter_lipsync_cmd(d7, False)
demo.render_only = orig_render_only
res7 = json.loads(buf.getvalue().strip().splitlines()[-1])
assert code == demo.EXIT_LIPSYNC_RENDER_FAILED and res7["rebuilt"] is False and res7["done"], (code, res7)
assert json.loads((d7 / "script.json").read_text()).get("needs_render") is True
assert "[LIPSYNC_REBUILT]" not in buf.getvalue()
r = cli("--presenter-lipsync", str(d7))   # Dựng lại: nothing is paid twice, the video is rebuilt
assert r.returncode == 0 and "[LIPSYNC_REBUILT]" in r.stdout and not json.loads((d7 / "script.json").read_text()).get("needs_render")
print("9 rebuild failure -> exit 14, retry rebuilds without paying again OK")

# ---- 10. a crop outside the picture, or any error while building with the presenter, never stops the video (C-0025-5)
bad = json.loads((CONTENT / "chang-trai-san-pham.json").read_text())
bad["id"] = "anh-nho"
bad["images"][0]["file"] = "tiny.png"
(PD / "anh-nho").mkdir(exist_ok=True)
Image.new("RGB", (64, 64), RED).save(PD / "anh-nho" / "tiny.png")
bad["images"][0]["sha256"] = P.sha256_file(PD / "anh-nho" / "tiny.png")
(CONTENT / "anh-nho.json").write_text(json.dumps(bad), encoding="utf-8")
d8 = product_folder("tinyimg", [2.0, 2.0], dict(ON, id="anh-nho"))
script, product = json.loads((d8 / "script.json").read_text()), json.loads((d8 / "product.json").read_text())
buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    demo.render_video(script, product, str(d8 / "video.mp4"))
assert "[PRESENTER_SKIPPED] bad_image_box" in buf.getvalue() and (d8 / "video.mp4").is_file() and "presenter_pieces" not in script, buf.getvalue()
d9 = product_folder("valerr", [2.0, 2.0], ON)
script, product = json.loads((d9 / "script.json").read_text()), json.loads((d9 / "product.json").read_text())
orig_vm_render = demo.video_motion.render


def raising(ffmpeg, scenes, out, **kw):
    if kw.get("presenter") is not None and kw["presenter"].active:
        raise ValueError("bad_image_box")
    return orig_vm_render(ffmpeg, scenes, out, **kw)


demo.video_motion.render = raising
buf = io.StringIO()
try:
    with contextlib.redirect_stdout(buf):
        demo.render_video(script, product, str(d9 / "video.mp4"))
finally:
    demo.video_motion.render = orig_vm_render
assert "[PRESENTER_SKIPPED] render_failed" in buf.getvalue() and (d9 / "video.mp4").is_file(), buf.getvalue()
assert "presenter_pieces" not in script and "presenter_layout" not in script
print("10 crop outside the picture / ValueError while building -> video without the presenter OK")

# ---- 11. one "has the presenter" key for post.txt and approve: presenter_layout (reviewer 7)
script, product = json.loads((d / "script.json").read_text()), json.loads((d / "product.json").read_text())
demo.render_video(script, product, str(d / "video.mp4"))
assert script["presenter_layout"] == "xen_ke"
s_off = dict(script, presenter={**ON, "on": False})
demo.render_video(s_off, product, str(d / "video.mp4"))
assert not any(k in s_off for k in ("presenter_pieces", "presenter_layout", "presenter_claims"))
assert "Video có người dẫn" not in (demo.publish_to_tiktok(str(d / "video.mp4"), s_off, product) and (d / "post.txt").read_text(encoding="utf-8"))
print("11 presenter_layout is the one key OK")
print("ALL OK")
