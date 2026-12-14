"""Self-check of the AI presenter (DR-0025, A1 + A2): presenter.py and presenter_lipsync.py.

Runs in a temp dir with fake images, the fake provider (ffmpeg clips, virtual clock) and a local fake Hedra HTTP
server. No network, no Gemini / Groq / Drive / Sheet, no money. Covers DR-0025 D-1..D-10, D-12 (unit part), D-13..D-18,
D-20, D-21, D-25..D-33, D-35, D-37 as far as they belong to the planner / filters / lip-sync client.
Usage: .venv/bin/python scripts/selfcheck_presenter.py   (prints ALL OK or the failed assert)
"""
import hashlib
import http.server
import json
import multiprocessing
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
T = Path(tempfile.mkdtemp(prefix="presenter_check_"))
CONTENT, PD = T / "content", T / "pd"
os.environ.update(PRESENTER_DIR=str(PD), PRESENTER_CONTENT_DIR=str(CONTENT), VIDEO_ROOT=str(T / "vroot"),
                  PRESENTER_LIPSYNC="fake", PRESENTER_LIPSYNC_POLL_S="1", PRESENTER_BUDGET_USD="10",
                  PRESENTER_LIPSYNC_MAX_S="12", HEDRA_API_KEY="", PRESENTER_LIPSYNC_MODEL="m-test")
import presenter as P  # noqa: E402
import presenter_lipsync as L  # noqa: E402
from PIL import Image  # noqa: E402

FF = P.ffmpeg_bin()
RED, BLUE = (220, 30, 30), (30, 30, 220)
KEY = "K-SECRET-0123456789"
FAILS = []


def check(cond, msg):
    if not cond:
        FAILS.append(msg)
        print("FAIL:", msg)


def ff(*a):
    subprocess.run([FF, "-y", "-v", "error", *a], check=True)


def is_red(px):
    return px[0] > 150 and px[1] < 90 and px[2] < 90


def is_blue(px):
    return px[2] > 150 and px[0] < 90 and px[1] < 90


# ---------------------------------------------------------------- fixtures

def make_presenters():
    """Copy the 4 real JSON files into CONTENT but with solid-colour fake images (same geometry, matching sha256)."""
    CONTENT.mkdir(parents=True)
    for jp in sorted((ROOT / "content" / "presenters").glob("*.json")):
        d = json.loads(jp.read_text(encoding="utf-8"))
        w = max(max(i["portrait"][2], i["crop"][2], i["mouth"][2]) for i in d["images"]) + 8
        h = max(max(i["portrait"][3], i["crop"][3], i["mouth"][3]) for i in d["images"]) + 8
        (PD / d["id"]).mkdir(parents=True, exist_ok=True)
        for k, im in enumerate(d["images"]):
            p = PD / d["id"] / im["file"]
            Image.new("RGB", (w, h), RED).save(p)
            im["sha256"] = P.sha256_file(p)
        (CONTENT / jp.name).write_text(json.dumps(d), encoding="utf-8")


def tone(path, secs, freq=300):
    ff("-f", "lavfi", "-i", f"sine=frequency={freq}:duration={secs}", "-b:a", "128k", str(path))


def video_folder(name, durations, kinds=None, persona="nam_bac", presenter=None, extra=None):
    f = T / name
    f.mkdir()
    segs = []
    for i, d in enumerate(durations):
        tone(f / f"audio_{i}.mp3", d, 300 + 37 * i)      # distinct bytes per scene -> distinct cache keys
        k = (kinds or ["product"] * len(durations))[i]
        segs.append({"kind": k, "line": f"Cau {i}", "audio_line": f"Cau {i}", "duration": d,
                     "audio_path": str(f / f"audio_{i}.mp3")})
    script = {"voice_persona": persona, "segments": segs}
    if presenter is not False:
        script["presenter"] = presenter or {"id": "chang-trai-san-pham", "image": 0, "layout": "xen_ke",
                                           "position": "auto", "on": True}
    script.update(extra or {})
    (f / "script.json").write_text(json.dumps(script), encoding="utf-8")
    return f, script


def scenes_of(folder, script, beats=None):
    return [{"kind": s["kind"], "duration": s["duration"] + 0.3, "audio": folder / f"audio_{i}.mp3",
             "beat": (beats or {}).get(i)} for i, s in enumerate(script["segments"])]


class VClock:
    """Virtual clock: sleep() advances time; no real waiting. kill_on_sleep simulates killpg of the job."""

    def __init__(self):
        self.t, self.sleeps, self.kill_on_sleep = 1_800_000_000.0, 0, False

    def time(self):
        return self.t

    def monotonic(self):
        return self.t

    def sleep(self, s):
        if self.kill_on_sleep:
            self.kill_on_sleep = False
            raise L.Killed()
        self.t += s
        self.sleeps += 1


def cfg(**env):
    e = dict(os.environ)
    e.update({k: str(v) for k, v in env.items()})
    return L.config(e)


def frames_rgb(video, w=108, h=192):
    r = subprocess.run([FF, "-v", "error", "-i", str(video), "-vf", f"scale={w}:{h}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                       capture_output=True, check=True)
    n = w * h * 3
    return [r.stdout[i:i + n] for i in range(0, len(r.stdout) - n + 1, n)]


def px(frame, x, y, w=108):
    i = (y * w + x) * 3
    return tuple(frame[i:i + 3])


# ---------------------------------------------------------------- 1. JSON files
def t_json():
    make_presenters()
    ids = {}
    for pid in ("co-gai-du-lich", "chang-trai-san-pham", "co-trung-nien", "chu-khi-cong"):
        d, bad = P.load_presenter(pid)
        check(d is not None, f"load {pid}: {bad}")
        ids[pid] = d
        for k, im in enumerate(d["images"]):
            check(P.split_window(im) is not None, f"{pid}[{k}] has a split window")
            m = P.mouth_in_frame(im, "full")
            check(P.SAFE_TOP < m[1] and m[3] < P.SAFE_BOTTOM and 0 < m[0] and m[2] < P.W, f"{pid}[{k}] mouth in the frame")
            check(P.goc_box_ok(P.position_box("top_right", d["size"])), "top_right box is safe")
    check([i["file"] for i in ids["co-gai-du-lich"]["images"]] == ["IMG_6595.png", "IMG_6605.png"], "P1 without IMG_6596 (Q-1)")
    check(ids["chu-khi-cong"]["applies_to"] == ["exercise"] and ids["chang-trai-san-pham"]["gender"] == "male", "applies/gender")
    real = Path("/mnt/project-files/nguoi-dan/anh-goc")
    if real.is_dir():     # the committed sha256 are those of the real originals
        for jp in (ROOT / "content" / "presenters").glob("*.json"):
            for im in json.loads(jp.read_text(encoding="utf-8"))["images"]:
                check(P.sha256_file(real / im["file"]) == im["sha256"], f"real sha {im['file']}")
    check(not [p for p in (ROOT / "content" / "presenters").iterdir() if p.suffix.lower() in (".png", ".jpg", ".mp4")], "no image committed")
    # invalid ones
    check(P.load_presenter("../etc/passwd")[1] == "unknown_id" and P.load_presenter("nope")[1] == "unknown_id", "unknown id")
    bad = json.loads((CONTENT / "chang-trai-san-pham.json").read_text())
    bad["images"][0]["file"] = "../x.png"
    check(P.validate_presenter(bad, "chang-trai-san-pham") == "bad_image_file", "file with .. refused")
    (CONTENT / "hong.json").write_text("{nope", encoding="utf-8")
    check(P.load_presenter("hong")[1] == "bad_json", "broken JSON")


# ---------------------------------------------------------------- 2. planner
def sc(kinds, durs, beats=None):
    return [{"kind": k, "duration": d, "beat": (beats or {}).get(i)} for i, (k, d) in enumerate(zip(kinds, durs))]


def total(pieces):
    return round(sum(p["seconds"] for p in pieces), 3)


def t_planner():
    img = P.load_presenter("chang-trai-san-pham")[0]["images"][0]
    # D-1 product
    s = sc(["product"] * 4 + ["cta"], [5, 8, 8, 8, 6])
    pcs, m = P.plan_pieces("product", s, img)
    check([(p["scene"], p["mode"], p["seconds"]) for p in pcs] == [(0, "full", 3.0), (1, "split", 1.5), (2, "full", 1.5), (3, "full", 1.5)],
          f"D-1 product pieces {pcs}")
    check(all(p["scene"] != 4 for p in pcs), "never cta")
    check(P.plan_pieces("product", s, img)[0] == pcs, "deterministic")
    check(not P.plan_pieces("product", sc(["story", "product", "product"], [5, 5, 5]), img)[0][:1] or
          P.plan_pieces("product", sc(["story", "product", "product"], [5, 5, 5]), img)[0][0]["scene"] != 0, "no story hook")
    # D-2 topic / travel / exercise
    t = sc(["topic"] * 5 + ["outro"], [5, 6, 6, 6, 6, 5])
    pcs, _ = P.plan_pieces("topic", t, img)
    check([p["scene"] for p in pcs][:2] == [0, 1] and all(p["scene"] != 5 for p in pcs), f"D-2 topic no outro {pcs}")
    kinds = ["hook", "bridge", "answer", "answer", "answer", "teaser", "outro"]
    beats = {0: "hook", 1: "hook", 2: "a", 3: "b", 4: "b", 5: "teaser", 6: "teaser"}
    pcs, _ = P.plan_pieces("travel", sc(kinds, [5, 5, 6, 6, 6, 4, 4], beats), img)
    check([(p["scene"], p["mode"]) for p in pcs] == [(0, "full"), (1, "split"), (3, "full")], f"D-2 travel {pcs}")
    pcs, _ = P.plan_pieces("exercise", sc(["ex_intro", "ex_step", "ex_step", "ex_end"], [8, 9, 9, 6]), img)
    check([(p["scene"], p["mode"]) for p in pcs] == [(0, "full")], f"D-2 exercise hook only {pcs}")
    pcs, _ = P.plan_pieces("exercise", sc(["ex_step", "ex_step"], [8, 9]), img)
    check(pcs == [], "exercise: ex_step never")
    # D-5 cap 30 %
    pcs, _ = P.plan_pieces("product", sc(["product"] * 4 + ["cta"], [4, 4, 4, 4, 4]), img)
    check(total(pcs) <= 6.0 + 1e-6 and [p["role"] for p in pcs][:2] == ["hook", "split"], f"D-5 20 s <= 6 s {pcs}")
    pcs, _ = P.plan_pieces("product", sc(["product"] * 4 + ["cta"], [3.2, 3.2, 3.2, 3.2, 3.2]), img)
    check(total(pcs) <= 4.8 + 1e-6, f"D-5 16 s <= 4.8 s {pcs}")
    check(P.plan_pieces("product", sc(["product"] * 5, [20] * 5), img, max_s=5.0)[0] and total(P.plan_pieces("product", sc(["product"] * 5, [20] * 5), img, max_s=5.0)[0]) <= 5.0, "max_s")
    # D-35 spread
    pcs, _ = P.plan_pieces("topic", sc(["topic"] * 9 + ["outro"], [6] * 10), img, max_s=9.0)
    ch = [p["scene"] for p in pcs if p["role"] == "chapter"]
    check(ch == [2, 5, 8], f"D-35 spread {ch}")
    check(any(c >= 5 for c in ch) and ch != [2, 3, 4], "D-35 not three in a row")
    # short scene: piece < 1 s dropped
    pcs, _ = P.plan_pieces("product", sc(["product"] * 3, [1.2, 8, 8]), img)
    check(all(p["scene"] != 0 for p in pcs), "scene too short -> no piece under 1 s")
    # D-6 / D-33 mouth vs text
    m1 = P.mouth_in_frame(img, "split")
    over = (m1[0] - 5, m1[1] - 5, m1[2] + 5, m1[3] + 5)
    pcs, msgs = P.plan_pieces("product", sc(["product"] * 4 + ["cta"], [5, 8, 8, 8, 6]), img, {1: [over]})
    check(all(p["scene"] != 1 for p in pcs) and "[LIPSYNC_FALLBACK] scene=2 mouth_covered" in msgs and any(p["scene"] == 0 for p in pcs),
          f"D-6 split dropped {pcs} {msgs}")
    mf = P.mouth_in_frame(img, "full")
    pcs, msgs = P.plan_pieces("travel", sc(kinds, [5, 5, 6, 6, 6, 4, 4], beats), img, {0: [(60, 100, 1020, 300)]})
    check(any(p["scene"] == 0 for p in pcs) and not msgs, "D-33 text block elsewhere: hook kept, no mouth_covered")
    pcs, msgs = P.plan_pieces("travel", sc(kinds, [5, 5, 6, 6, 6, 4, 4], beats), img, {0: [(mf[0], mf[1] - 20, mf[2], mf[3] + 20)]})
    check(all(p["scene"] != 0 for p in pcs) and "[LIPSYNC_FALLBACK] scene=1 mouth_covered" in msgs, "hook mouth covered")
    # D-17/Q-14 goc
    pres = P.load_presenter("chang-trai-san-pham")[0]
    infos = [{"scene": i, "kind": k, "card": False} for i, k in enumerate(["product", "product", "cta"])]
    pl, msgs = P.plan_goc(pres, infos, {})
    check([p["position"] for p in pl] == ["top_right", "top_right"] and not msgs, "goc first position, no cta")
    tr = P.position_box("top_right", 300)
    pl, msgs = P.plan_goc(pres, infos, {0: [(tr[0] + 10, tr[1] + 10, tr[0] + 50, tr[1] + 50)]})
    check(pl[0]["position"] == "mid_left" and pl[1]["position"] == "top_right", "goc avoids text")
    full = [(0, 0, 1080, 1920)]
    pl, msgs = P.plan_goc(pres, infos[:1], {0: full})
    check(pl[0]["position"] is None and msgs == ["[PRESENTER_HIDDEN] scene=1"], "goc hidden")
    check(not P.goc_box_ok(P.position_box("mid_right", 400)) and P.goc_box_ok(P.position_box("mid_left", 400)), "button column rule")
    pl, _ = P.plan_goc(pres, [{"scene": 0, "kind": "answer", "card": True}], {})
    check(pl == [], "text card: no goc")


# ---------------------------------------------------------------- 3. claims
def t_claims():
    yes = ["Mình đã dùng thử 1 tuần.", "Mình hay bị khô da.", "Mình từng đi Đà Lạt.", "Mình rất thích món này!",
           "Mình khuyên bạn mua.", "I love this.", "I recommend it.", "I visited Hoi An."]
    no = ["Giữ cơ thể mình ấm.", "Bạn nên thử.", "Nhà mình hay ăn sớm?"]
    for s in yes:
        check(P.find_claims(s), f"D-21 should flag: {s}")
    for s in no:
        check(not P.find_claims(s), f"D-21 should not flag: {s}")
    segs = [{"line": "Bạn nên thử.", "sid": "s1"}, {"line": "Hay lắm. Mình đã dùng thử.", "audio_line": "Hay lắm. Mình đã dùng thử.", "sid": "s2"}]
    r = P.scan_claims(segs)
    check(len(r) == 1 and r[0]["scene"] == 1 and r[0]["sid"] == "s2", f"scan_claims {r}")


# ---------------------------------------------------------------- 4. plan skip reasons
def t_skips():
    f, sc_ = video_folder("skips", [5, 8, 8, 8, 6], kinds=["product"] * 4 + ["cta"])
    scenes = scenes_of(f, sc_)
    g = P.voice_gender("product", sc_)
    check(g == "male", "voice_gender persona")
    check(P.voice_gender("product", {"voice_persona": "nu_nam"}) == "female", "nu_nam female")
    check(P.voice_gender("travel", {"voice": "en-US-GuyNeural"}, {"male": "en-US-GuyNeural", "female": "en-US-AvaNeural"}) == "male", "travel voice")

    def msgs_for(setting, gender="male", script=None):
        s = dict(sc_ if script is None else script)
        s["presenter"] = setting
        pl = P.build_plan(f, s, "product", scenes, None, gender)
        return pl, pl.messages

    pl, m = msgs_for({"id": "chang-trai-san-pham", "on": False})
    check(not pl.active and pl.layout == "off" and m == [], "D-11 off: nothing")
    s2 = dict(sc_)
    s2.pop("presenter")
    check(P.build_plan(f, s2, "product", scenes, None, "male").layout == "off", "D-11 no field")
    check(msgs_for({"id": "zzz", "on": True})[1] == ["[PRESENTER_SKIPPED] unknown_id"], "unknown id skipped")
    check(msgs_for({"id": "chang-trai-san-pham", "on": True}, "female")[1] == ["[PRESENTER_SKIPPED] voice_mismatch"], "D-16 mismatch")
    check(msgs_for({"id": "co-gai-du-lich", "on": True})[1] == ["[PRESENTER_SKIPPED] wrong_kind"], "wrong kind")
    check(msgs_for({"id": "chang-trai-san-pham", "on": True}, None)[1] == ["[PRESENTER_SKIPPED] voice_unknown"], "voice unknown")
    check(msgs_for({"id": "chang-trai-san-pham", "image": 9, "on": True})[1] == ["[PRESENTER_SKIPPED] bad_image"], "bad image index")
    img = PD / "chang-trai-san-pham" / "IMG_6594.png"
    data = img.read_bytes()
    img.write_bytes(data + b"x")
    check(msgs_for({"id": "chang-trai-san-pham", "on": True})[1] == ["[PRESENTER_SKIPPED] image_hash"], "D-15 hash mismatch")
    img.unlink()
    check(msgs_for({"id": "chang-trai-san-pham", "on": True})[1] == ["[PRESENTER_SKIPPED] image_missing"], "D-15 image missing")
    img.write_bytes(data)
    check(msgs_for({"id": "hong", "on": True})[1] == ["[PRESENTER_SKIPPED] bad_json"], "D-15 broken json")
    # an image outside the presenter folder (symlink) is refused
    outside = T / "outside.png"
    Image.new("RGB", (4000, 4000), RED).save(outside)
    link = PD / "chang-trai-san-pham" / "IMG_6600.png"
    keep = link.read_bytes()
    link.unlink()
    link.symlink_to(outside)
    check(P.image_path(P.load_presenter("chang-trai-san-pham")[0], 1)[1] in ("bad_image", "image_hash"), "symlink out refused")
    link.unlink()
    link.write_bytes(keep)
    # PRESENTER_AUTO
    os.environ["PRESENTER_AUTO"] = "1"
    check(P.default_setting("product", "male")["id"] == "chang-trai-san-pham" and P.default_setting("product", "female") is None, "AUTO")
    os.environ["PRESENTER_AUTO"] = "0"
    check(P.default_setting("product", "male") is None, "AUTO off by default")


# ---------------------------------------------------------------- 5. filters (real ffmpeg)
def t_filters():
    red_png = T / "red.png"
    Image.new("RGB", (1080, 1920), RED).save(red_png)
    tone(T / "f_a.mp3", 3.0)
    clip = T / "fclip.mp4"
    L.make_fake_clip(red_png, T / "f_a.mp3", 3.0, 30, clip)
    info = P.probe_clip(clip)
    check(info and info["frames"] == 90 and abs(info["fps"] - 30) < 0.01, f"fake clip frames/fps {info}")
    check(P.clip_ok(clip, 3.0) and not P.clip_ok(clip, 3.2) and P.clip_ok(clip, 3.0, 25), "clip_ok by duration")
    base = ["-f", "lavfi", "-i", "color=c=0x1e1edc:s=1080x1920:r=25:d=6,drawbox=x=0:y=0:w=1080:h=40:color=white:t=fill"]
    out = T / "full.mp4"
    lines = P.full_filter("1:v", "0:v", "o", 3.0, 25, "t") + ["[o]format=yuv420p[v]"]
    ff(*base, "-i", str(clip), "-filter_complex", ";".join(lines), "-map", "[v]", "-an", "-c:v", "libx264", "-crf", "18", str(out))
    fr = frames_rgb(out)
    check(len(fr) == 150, f"D-10 total frames {len(fr)}")
    nred = sum(1 for f in fr if is_red(px(f, 54, 96)))
    check(abs(nred - 75) <= 1, f"D-10 30 fps clip -> 75 frames at 25 fps, got {nred}")
    check(is_red(px(fr[25], 54, 96)) and is_blue(px(fr[100], 54, 96)), "D-3 second 1 = clip, second 4 = scene")
    # speed 1.0: the clip is not stretched (no setpts factor, no 'slower')
    check("setpts=PTS-STARTPTS" in lines[0] and "*" not in lines[0].split("setpts=")[1].split("[")[0], "speed 1.0")
    # D-34 split
    y0 = P.split_window(P.load_presenter("chang-trai-san-pham")[0]["images"][0])
    out2 = T / "split.mp4"
    lines = P.split_filter("1:v", "0:v", "o", 1.5, y0, 25, "s") + ["[o]format=yuv420p[v]"]
    ff(*base, "-i", str(clip), "-filter_complex", ";".join(lines), "-map", "[v]", "-an", "-c:v", "libx264", "-crf", "18", str(out2))
    fr = frames_rgb(out2)
    f10 = fr[10]
    check(is_red(px(f10, 54, 20)) and is_red(px(f10, 54, 80)), "split: face on top (y 0-864)")
    check(px(f10, 54, 87)[0] > 150 and px(f10, 54, 87)[1] > 150, "split: shrunk scene (white strip) starts at y 864")
    check(is_blue(px(f10, 10, 87)) and is_blue(px(f10, 54, 140)), "split: blurred backdrop, scene below")
    check(is_blue(px(fr[60], 54, 20)) and px(fr[60], 54, 2)[0] > 150 and px(fr[60], 54, 2)[2] > 150, "after L: plain scene (white strip at top, blue below)")
    check(sum(1 for f in fr if is_red(px(f, 54, 20))) in (37, 38), "split lasts 1.5 s")
    # goc
    pres = P.load_presenter("chang-trai-san-pham")[0]
    still = P.goc_png(pres, 0, T / "goc.png", 300)
    im = Image.open(still)
    check(im.size == (300, 300) and im.mode == "RGBA" and im.getpixel((0, 0))[3] == 0 and im.getpixel((150, 150))[3] == 255, "goc png circle")
    check(min(im.getpixel((150, 3))[:3]) > 240, "goc white border")
    ring = P.goc_ring_png(300, T / "ring.png")
    pl = [{"scene": 0, "position": "top_right", "box": P.position_box("top_right", 300)}, {"scene": 1, "position": "top_right", "box": P.position_box("top_right", 300)}]
    out3 = T / "goc.mp4"
    lines = P.goc_filter("0:v", "1:v", "o", pl, {0: (0.0, 2.0), 1: (2.0, 4.0)}, 300, ring="2:v", glow_spans=[(0.5, 1.0)], tag="g") + ["[o]format=yuv420p[v]"]
    ff(*base, "-loop", "1", "-framerate", "25", "-i", str(still), "-loop", "1", "-framerate", "25", "-i", str(ring),
       "-filter_complex", ";".join(lines), "-map", "[v]", "-t", "6", "-an", "-c:v", "libx264", "-crf", "18", str(out3))
    fr = frames_rgb(out3)
    bx = P.position_box("top_right", 300)
    cx, cy = int((bx[0] + 150) / 10), int((bx[1] + 150) / 10)
    check(is_red(px(fr[10], cx, cy)) and is_red(px(fr[60], cx, cy)) and is_blue(px(fr[120], cx, cy)), "goc shown during scenes 0-1 only")
    check(is_blue(px(fr[10], 20, 120)), "goc: elsewhere untouched")
    check(P.goc_filter("0:v", "1:v", "o", [], {}, 300) == ["[0:v]null[o]"], "goc with no placement is a no-op")


# ---------------------------------------------------------------- 6. lip-sync flows (fake provider)
def spend(path=None):
    p = path or PD / "_spend.json"
    return json.loads(p.read_text()) if p.exists() else {}


def jobs_of():
    return [j for blk in spend().values() for j in blk["jobs"]]


def fresh_ledger():
    for f in PD.glob("_spend.json*"):
        f.unlink()
    shutil.rmtree(PD / "_cache", ignore_errors=True)


def plan_for(f, script, durs_scene=None, kind="product", boxes=None, fps=25):
    return P.build_plan(f, script, kind, scenes_of(f, script), boxes, P.voice_gender(kind, script), fps)


def t_flows():
    fresh_ledger()
    f, s = video_folder("v1", [5, 8, 8, 8, 6], kinds=["product"] * 4 + ["cta"])
    before = {p.name: P.sha256_file(p) for p in f.glob("audio_*.mp3")}
    out = []
    ck = VClock()
    fp = L.FakeProvider(clock=ck, delay_s=4)
    plan = plan_for(f, s)
    check(plan.layout == "goc" and "[LIPSYNC_FALLBACK] layout" in plan.messages, "no cache yet -> goc (Q-13)")
    plan = P.build_plan(f, s, "product", scenes_of(f, s), None, "male")
    # D-20 estimate only
    r = L.run(f, plan, cfg(), fp, estimate_only=True, clock=ck, out=out.append)
    check(r["status"] == "estimate" and abs(r["estimate_usd"] - 7.5 * 0.05) < 1e-6 and r["need"] == 4, f"D-20 estimate {r}")
    check(fp.calls["files"] == 0 and fp.calls["models"] == 0 and not (PD / "_spend.json").exists(), "D-20 no upload, no job, no ledger")
    rec = L.estimate_record(plan, r, ck)
    check(len(rec["keys"]) == 4 and rec["usd"] == 0.375, "estimate_record")
    # D-1 / D-31 real run
    t0 = ck.monotonic()
    r = L.run(f, plan, cfg(), fp, clock=ck, out=out.append)
    check(r["status"] == "ok" and len(r["done"]) == 4, f"D-1 {r}")
    check(ck.monotonic() - t0 < 10, f"D-31 shared poll: waited {ck.monotonic() - t0}")
    check(fp.calls["models"] == 4 and fp.calls["files"] == 5, f"one portrait upload + 4 audio, got {fp.calls}")
    plan2 = plan_for(f, s)
    check(plan2.layout == "xen_ke" and all(p["clip"] for p in plan2.pieces) and not plan2.messages, f"cache hit {plan2.messages}")
    check(len(list((PD / "_cache").glob("*.mp4"))) == 4 and not list((PD / "_cache").glob("_tmp_*")), "4 cache files, no _tmp_")
    js = jobs_of()
    check(len(js) == 4 and all(j["status"] == "done" and j["cost"] > 0 for j in js), f"ledger {js}")
    check(abs(spend()[next(iter(spend()))]["spent_usd"] - 0.375) < 1e-6, "spent_usd")
    check(before == {p.name: P.sha256_file(p) for p in f.glob("audio_*.mp3")}, "D-4 audio_*.mp3 untouched")
    # D-4: what was sent
    sent = [(j["seconds"]) for j in fp.jobs.values()]
    check(sorted(sent) == [1.5, 1.5, 1.5, 3.0], f"sent seconds {sent}")
    wav = T / "sent.wav"
    wav.write_bytes(fp.inputs["job-0"]["audio"])
    ai = subprocess.run([FF, "-i", str(wav)], capture_output=True, text=True).stderr
    check("Duration: 00:00:03.00" in ai, "D-4 hook audio is [0, 3.0] long")
    img = Image.open(T / "sent.png") if False else None
    # D-3: another run does nothing
    n = dict(fp.calls)
    r = L.run(f, plan2, cfg(), fp, clock=ck, out=out.append)
    check(r["status"] == "nothing" and fp.calls == n, "D-3 re-run: 0 provider calls")
    # temp files removed
    check(not list(f.glob("_lip_*")) and not list(f.glob("_presenter_*")), "temp files removed")
    # D-28: same bytes -> same keys; other bytes -> other key
    k1 = [p["key"] for p in plan2.pieces]
    check(k1 == [p["key"] for p in plan_for(f, s).pieces], "keys stable")
    shutil.copy(f / "audio_0.mp3", T / "a0.bak")
    tone(f / "audio_0.mp3", 5.5)
    plan3 = plan_for(f, s)
    check(plan3.pieces[0]["key"] != k1[0] and not plan3.pieces[0]["clip"] and plan3.layout == "goc", "D-28 audio bytes -> new key -> missing")
    shutil.copy(T / "a0.bak", f / "audio_0.mp3")
    # D-13 hook missing / D-14 other missing / D-30 cut file
    hook = Path(plan2.pieces[0]["clip"])
    hook_b = hook.read_bytes()
    hook.unlink()
    p13 = plan_for(f, s)
    check(p13.layout == "goc" and "[LIPSYNC_FALLBACK] layout" in p13.messages, "D-13 hook gone -> goc")
    hook.write_bytes(hook_b[: len(hook_b) // 2])
    check(plan_for(f, s).layout == "goc", "D-30 cut cache file = missing")
    hook.write_bytes(hook_b)
    ch = Path(plan2.pieces[2]["clip"])
    ch_b = ch.read_bytes()
    ch.unlink()
    p14 = plan_for(f, s)
    check(p14.layout == "xen_ke" and "[LIPSYNC_FALLBACK] scene=3 missing" in p14.messages and p14.piece_for(2) is None, f"D-14 {p14.messages}")
    ch.write_bytes(ch_b)
    # D-37 short clip
    tone(T / "sh.mp3", 1.0)
    red = T / "red.png"
    L.make_fake_clip(red, T / "sh.mp3", 1.0, 25, ch)
    check(not P.clip_ok(ch, 1.5, 25), "D-37 clip shorter than L - 1 frame")
    ch.write_bytes(ch_b)
    check(P.clip_ok(ch, 1.5, 25), "restored")
    # D-7 budget
    for case, seed in (("a", [("done", 9.70, 0)]), ("b", [("done", 9.20, 0), ("pending", 0.0, 0.50)])):
        fresh_ledger()
        ck = VClock()
        fp = L.FakeProvider(clock=ck)
        led = L.Ledger(PD / "_spend.json")
        for st, cost, est in seed:
            led.update(lambda d, st=st, cost=cost, est=est: L.ledger_mark(d, L.ledger_add(d, "x", "other-key", "other-job", est, ck.time(), "pending")["job_id"], st, cost) if st == "done" else L.ledger_add(d, "x", "other-key", "other-job2", est, ck.time()))
        f2, s2 = video_folder(f"b{case}", [5, 8, 8, 8, 6], kinds=["product"] * 4 + ["cta"])
        pl = plan_for(f2, s2)
        out = []
        r = L.run(f2, pl, cfg(), fp, clock=ck, out=out.append)
        check(r["status"] == "budget" and fp.calls["models"] == 0 and fp.calls["files"] == 0 and "[LIPSYNC_FALLBACK] budget" in out, f"D-7{case} {r}")
        check(plan_for(f2, s2).layout == "goc", "D-7 video is built with goc")
    # D-8 off / no key
    fresh_ledger()
    fp = L.FakeProvider(clock=ck)
    for env, why in (({"PRESENTER_LIPSYNC": "none"}, "off"), ({"PRESENTER_LIPSYNC": "hedra", "HEDRA_API_KEY": ""}, "no_key")):
        out = []
        r = L.run(f, plan_for(f, s), cfg(**env), fp, clock=ck, out=out.append)
        check(r["status"] == "off" and out == [f"[LIPSYNC_FALLBACK] {why}"] and sum(fp.calls.values()) == 0, f"D-8 {why}")
    check(L.available(cfg(PRESENTER_LIPSYNC="hedra", HEDRA_API_KEY="x"))[0] and not L.available(cfg(PRESENTER_LIPSYNC="none"))[0], "available()")
    # layout goc chosen: nothing to buy
    f3, s3 = video_folder("g1", [5, 8, 8], kinds=["product"] * 3, presenter={"id": "chang-trai-san-pham", "image": 0, "layout": "goc", "on": True})
    pl = plan_for(f3, s3)
    check(pl.layout == "goc" and pl.goc and L.run(f3, pl, cfg(), fp, clock=ck, out=out.append)["status"] == "nothing" and sum(fp.calls.values()) == 0, "layout goc: no spend")


def t_failures():
    # D-9: FAILED on job 2; 402 on submit 1
    fresh_ledger()
    ck = VClock()
    f, s = video_folder("v9", [5, 8, 8, 8, 6], kinds=["product"] * 4 + ["cta"])
    fp = L.FakeProvider(clock=ck, fail_jobs={2})
    out = []
    r = L.run(f, plan_for(f, s), cfg(), fp, clock=ck, out=out.append)
    st = sorted(j["status"] for j in jobs_of())
    check(r["status"] == "partial" and len(r["done"]) == 3 and len(r["failed"]) == 1 and st == ["done", "done", "done", "failed"], f"D-9 FAILED {r} {st}")
    check(len(list((PD / "_cache").glob("*.mp4"))) == 3, "D-9 failed piece not cached")
    pl = plan_for(f, s)
    check(pl.layout == "xen_ke" and len(pl.missing()) == 1, "D-9 video still built, failed piece = illustration")
    fresh_ledger()
    fp = L.FakeProvider(clock=ck, balance_at=1)
    out = []
    r = L.run(f, plan_for(f, s), cfg(), fp, clock=ck, out=out.append)
    check(r["status"] == "partial" and fp.calls["models"] == 2 and "[LIPSYNC_FALLBACK] balance" in out, f"D-9 402 stops submitting {fp.calls}")
    check(any(j["status"] == "failed" and j["job_id"] is None for j in jobs_of()) and len(r["done"]) == 1, "402 recorded failed, first clip kept")
    # hook failed -> goc
    fresh_ledger()
    fp = L.FakeProvider(clock=ck, fail_jobs={0})
    L.run(f, plan_for(f, s), cfg(), fp, clock=ck, out=out.append)
    check(plan_for(f, s).layout == "goc", "hook failed -> goc")
    # oversize result: billed, not cached
    fresh_ledger()
    fp = L.FakeProvider(clock=ck, too_big={1})
    r = L.run(f, plan_for(f, s), cfg(), fp, clock=ck, out=out.append)
    check(len(r["failed"]) == 1 and len(list((PD / "_cache").glob("*.mp4"))) == 3 and not list((PD / "_cache").glob("_tmp_*"))
          and any(j["status"] == "failed" and j["cost"] > 0 for j in jobs_of()), "D-29 too large: not cached, cost kept in ledger")
    # D-30 truncated download: retried by job id on the next press, no _tmp_ left
    fresh_ledger()
    fp = L.FakeProvider(clock=ck, truncate={0})
    r = L.run(f, plan_for(f, s), cfg(), fp, clock=ck, out=out.append)
    check(not list((PD / "_cache").glob("_tmp_*")) and len(list((PD / "_cache").glob("*.mp4"))) <= 3, "D-30 truncated: no _tmp_, no bad file")
    check(any(not (PD / "_cache" / f"{p['key']}.mp4").exists() for p in plan_for(f, s).pieces), "D-30 treated as missing")
    # D-31 timeout: slow job stays pending
    fresh_ledger()
    fp = L.FakeProvider(clock=ck, never_done={3})
    r = L.run(f, plan_for(f, s), cfg(PRESENTER_LIPSYNC_TIMEOUT_S=5), fp, clock=ck, out=out.append)
    check(len(r["done"]) == 3 and len(r["pending"]) == 1 and sorted(j["status"] for j in jobs_of()).count("pending") == 1, f"D-31 timeout {r}")
    # D-25 killed after POST /models, then re-run: no new job, download by job id
    fresh_ledger()
    ck = VClock()
    fp = L.FakeProvider(clock=ck, delay_s=30)
    ck.kill_on_sleep = True
    pl = plan_for(f, s)
    try:
        L.run(f, pl, cfg(), fp, clock=ck, out=out.append)
        check(False, "D-25 expected Killed")
    except L.Killed:
        pass
    check(fp.calls["models"] == 4 and [j["status"] for j in jobs_of()] == ["pending"] * 4 and all(j["job_id"] for j in jobs_of()), "D-25 4 pending with job ids")
    leftover = list(f.glob("_lip_*"))
    r = L.run(f, plan_for(f, s), cfg(), fp, clock=ck, out=out.append)
    check(fp.calls["models"] == 4 and r["status"] == "ok" and r["resume"] == 4, f"D-25 resume {fp.calls} {r}")
    check(all(j["status"] == "done" for j in jobs_of()) and len(jobs_of()) == 4, "D-25 pending -> done, still 4 entries")
    check(abs(sum(j["cost"] for j in jobs_of()) - 0.375) < 1e-6, "D-25 paid once")
    check(not list(f.glob("_lip_*")), f"temp cleaned ({leftover})")
    # pending budget: while 4 jobs are pending a new video sees less budget
    fresh_ledger()
    led = L.Ledger(PD / "_spend.json")
    led.update(lambda d: L.ledger_add(d, "x", "k1", "j1", 9.9, ck.time()))
    f2, s2 = video_folder("bp", [5, 8, 8, 8, 6], kinds=["product"] * 4 + ["cta"])
    fp = L.FakeProvider(clock=ck)
    r = L.run(f2, plan_for(f2, s2), cfg(), fp, clock=ck, out=out.append)
    check(r["status"] == "budget" and fp.calls["models"] == 0, "pending counts in the budget")
    # D-26 stale pending -> lost, new job if the budget allows
    fresh_ledger()
    pl = plan_for(f, s)
    old = ck.time() - 3 * 86400
    led = L.Ledger(PD / "_spend.json")
    led.update(lambda d: L.ledger_add(d, "x", pl.pieces[0]["key"], "old-job", 0.15, old))
    fp = L.FakeProvider(clock=ck)
    r = L.run(f, pl, cfg(), fp, clock=ck, out=out.append)
    js = jobs_of()
    check(any(j["job_id"] == "old-job" and j["status"] == "lost" for j in js) and fp.calls["models"] == 4 and r["status"] == "ok", f"D-26 {js}")
    check(abs(L.ledger_remaining(spend(), 10, ck.time()) - (10 - 0.15 - 0.375)) < 1e-6, "lost still counts in the budget")
    # ledger fail closed
    (PD / "_spend.json").write_text("{broken", encoding="utf-8")
    fp = L.FakeProvider(clock=ck)
    fresh = plan_for(f, s)
    shutil.rmtree(PD / "_cache")
    out = []
    r = L.run(f, plan_for(f, s), cfg(), fp, clock=ck, out=out.append)
    check(r["status"] == "ledger" and fp.calls["models"] == 0 and "[LIPSYNC_FALLBACK] ledger" in out, "D-: corrupt ledger fails closed")
    fresh_ledger()


def t_fixes():
    """Fix round 1 (issue #95): crop outside the picture, whole-run deadline, 'submitting' record, budget inside
    the lock, confirmed price, leftovers."""
    # image box check (techlead 1): a crop outside the real picture is a skip reason, not a crash later
    pres, _ = P.load_presenter("chang-trai-san-pham")
    tiny = dict(pres, id="tiny-x", images=[dict(pres["images"][0], file="t.png")])
    (PD / "tiny-x").mkdir(parents=True, exist_ok=True)
    Image.new("RGB", (50, 50), (200, 0, 0)).save(PD / "tiny-x" / "t.png")
    tiny["images"][0]["sha256"] = P.sha256_file(PD / "tiny-x" / "t.png")
    path, why = P.image_path(tiny, 0)
    check(path is None and why == "bad_image_box", f"image_path: box outside the picture -> bad_image_box, got {why}")
    path, why = P.image_path(pres, 0)
    check(path is not None, f"image_path: real picture still fine ({why})")
    # clamp
    check(cfg(PRESENTER_LIPSYNC_TIMEOUT_S=1500).timeout_s == 900 and cfg().timeout_s == 600, "timeout clamped to 900 s")
    # deadline counted from the process start: no time left -> nothing is submitted
    fresh_ledger()
    ck = VClock()
    f, s = video_folder("fx1", [5, 8, 8, 8, 6], kinds=["product"] * 4 + ["cta"])
    fp = L.FakeProvider(clock=ck)
    out = []
    r = L.run(f, plan_for(f, s), cfg(), fp, clock=ck, out=out.append, started=ck.monotonic() - 601)
    check(fp.calls["models"] == 0 and "[LIPSYNC_FALLBACK] timeout" in out and not jobs_of(), f"deadline from process start: {fp.calls} {out}")
    fresh_ledger()
    fp = L.FakeProvider(clock=ck, delay_s=60)
    r = L.run(f, plan_for(f, s), cfg(), fp, clock=ck, out=out.append, started=ck.monotonic() - 590)
    check(len(r["pending"]) == 4 and not r["done"] and fp.calls["download"] == 0, f"deadline reached while polling: pending {r['pending']}")
    # 'submitting' record before the POST; a POST whose answer is unknown is not repeated for 10 minutes
    fresh_ledger()
    ck = VClock()

    class Cut(L.FakeProvider):
        mode = "net"

        def submit(self, image_handle, audio_handle, seconds):
            self.calls["models"] += 1
            seen = [j["status"] for j in jobs_of()]
            self.seen_during_post = seen
            raise L.LipsyncError(self.mode, "network error at fake.invalid")

    fp = Cut(clock=ck)
    f2, s2 = video_folder("fx2", [5, 8, 8, 8, 6], kinds=["product"] * 4 + ["cta"])
    r = L.run(f2, plan_for(f2, s2), cfg(), fp, clock=ck, out=out.append)
    check("submitting" in fp.seen_during_post, f"ledger already has a 'submitting' record during the POST: {fp.seen_during_post}")
    js = jobs_of()
    check(js and all(j["status"] == "submitting" and j["job_id"] is None for j in js) and len(js) == fp.calls["models"], f"unknown answer stays submitting {js}")
    n = fp.calls["models"]
    ck.t += 120
    fp2 = L.FakeProvider(clock=ck)
    out2 = []
    r = L.run(f2, plan_for(f2, s2), cfg(), fp2, clock=ck, out=out2.append)
    check(fp2.calls["models"] == len(r["done"]) and any("submitting_wait" in m for m in out2) and r["resume"] >= 1, f"waits, does not resend {fp2.calls} {out2}")
    check(abs(L.ledger_remaining(spend(), 10, ck.time()) - (10 - sum(j["estimate"] for j in jobs_of() if j["status"] in ("submitting", "pending", "lost")) - sum(j["cost"] for j in jobs_of() if j["status"] == "done"))) < 1e-6, "submitting counts in the budget")
    ck.t += 700
    fp3 = L.FakeProvider(clock=ck)
    r = L.run(f2, plan_for(f2, s2), cfg(), fp3, clock=ck, out=out2.append)
    check(any(j["status"] == "lost" for j in jobs_of()) and fp3.calls["models"] >= 1, "after 10 min: 'lost' (still counted) and the piece is sent again")
    # an HTTP error answer = refused: released, costs nothing
    fresh_ledger()
    fp = Cut(clock=ck)
    fp.mode = "http_400"
    L.run(f2, plan_for(f2, s2), cfg(), fp, clock=ck, out=out.append)
    check(jobs_of() and all(j["status"] == "failed" for j in jobs_of()) and abs(L.ledger_remaining(spend(), 10, ck.time()) - 10) < 1e-9, "refused POST released")
    # budget checked inside the same locked update as the record: another process takes the money between two jobs
    fresh_ledger()
    ck = VClock()

    class Race(L.FakeProvider):
        def upload(self, path):
            h = super().upload(path)
            if self.calls["models"] == 1 and not getattr(self, "stole", False):
                self.stole = True
                L.Ledger(PD / "_spend.json").update(lambda d: L.ledger_add(d, "other", "k-other", "j-other", 9.80, ck.time()))
            return h
    fp = Race(clock=ck)
    out = []
    f3, s3 = video_folder("fx3", [5, 8, 8, 8, 6], kinds=["product"] * 4 + ["cta"])
    r = L.run(f3, plan_for(f3, s3), cfg(), fp, clock=ck, out=out.append)
    reserved = sum(j["estimate"] for j in jobs_of())
    check(fp.calls["models"] == 2 and "[LIPSYNC_FALLBACK] budget" in out and reserved <= 10 + 1e-9,
          f"cap held by the locked check: {fp.calls['models']} jobs, reserved {reserved}")
    # --max-usd: confirmed price vs real price
    fresh_ledger()
    ck = VClock()
    f4, s4 = video_folder("fx4", [5, 8, 8, 8, 6], kinds=["product"] * 4 + ["cta"])
    fp = L.FakeProvider(clock=ck)
    out = []
    r = L.run(f4, plan_for(f4, s4), cfg(), fp, clock=ck, out=out.append, max_usd=0.10)
    check(r["status"] == "price_changed" and fp.calls["models"] == 0 and fp.calls["files"] == 0 and "[LIPSYNC_FALLBACK] price_changed" in out and not jobs_of(),
          f"price grew past 20 %: no job {r['status']}")
    r = L.run(f4, plan_for(f4, s4), cfg(), fp, clock=ck, out=out.append, max_usd=0.32)   # est 0.375 <= 0.32 * 1.2
    check(r["status"] == "ok", f"within 20 % -> runs {r['status']}")
    # leftovers of a killed run are removed; a fresh _tmp_ (maybe another run's download) is kept
    fresh_ledger()
    f5, s5 = video_folder("fx5", [5, 8, 8, 8, 6], kinds=["product"] * 4 + ["cta"])
    (f5 / "_presenter_portrait.png").write_bytes(b"x")
    (f5 / "_lip_9.wav").write_bytes(b"x")
    (PD / "_cache").mkdir(parents=True, exist_ok=True)
    old, new = PD / "_cache" / "_tmp_old.mp4", PD / "_cache" / "_tmp_new.mp4"
    old.write_bytes(b"x")
    new.write_bytes(b"x")
    os.utime(old, (time.time() - 7200, time.time() - 7200))
    L.run(f5, plan_for(f5, s5), cfg(), L.FakeProvider(clock=ck), clock=ck, out=out.append)
    check(not (f5 / "_presenter_portrait.png").exists() and not (f5 / "_lip_9.wav").exists() and not old.exists() and new.exists(),
          "leftovers cleaned (old _tmp_ gone, fresh one kept)")
    new.unlink()


def _writer(args):
    path, n = args
    led = L.Ledger(path)
    for i in range(n):
        led.update(lambda d, i=i: L.ledger_add(d, f"p{os.getpid()}", f"k{os.getpid()}-{i}", f"j{os.getpid()}-{i}", 0.01, 1_800_000_000.0))


def t_concurrency():
    path = PD / "_spend.json"
    fresh_ledger()
    with multiprocessing.Pool(4) as pool:
        pool.map(_writer, [(str(path), 25)] * 4)
    check(len(jobs_of()) == 100, f"D-32 concurrent writers: {len(jobs_of())} jobs")
    fresh_ledger()


# ---------------------------------------------------------------- 7. kinds with s0 (travel / exercise), CLI exit codes
def t_kinds_and_cli():
    ck = VClock()
    fresh_ledger()
    f, s = video_folder("tr", [5, 5, 6, 6, 6, 4, 4], kinds=["hook", "bridge", "answer", "answer", "answer", "teaser", "outro"], persona="x",
                        presenter={"id": "co-gai-du-lich", "image": 0, "layout": "xen_ke", "on": True}, extra={"voice": "en-US-AvaNeural"})
    for i, seg in enumerate(s["segments"]):
        seg["speech_trim"] = [0.4 + i * 0.1, 5.0]
    beats = {0: "hook", 1: "hook", 2: "a", 3: "b", 4: "b", 5: "teaser", 6: "teaser"}
    gender = P.voice_gender("travel", s, {"male": "en-US-GuyNeural", "female": "en-US-AvaNeural"})
    check(gender == "female", "travel voice -> female")
    pl = P.build_plan(f, s, "travel", scenes_of(f, s, beats) if False else [dict(x, speech_trim=s["segments"][i]["speech_trim"]) for i, x in enumerate(scenes_of(f, s, beats))], None, gender)
    check([p["role"] for p in pl.pieces] == ["hook", "split", "chapter"] and pl.pieces[0]["s0"] == 0.4 and pl.pieces[1]["s0"] == 0.5 and pl.pieces[2]["s0"] == 0.7, f"travel s0 from speech_trim {pl.pieces}")
    fp = L.FakeProvider(clock=ck)
    r = L.run(f, pl, cfg(), fp, clock=ck, out=lambda m: None)
    check(r["status"] == "ok" and abs(P.probe_clip(P.cache_path(pl.pieces[0]["key"]))["frames"] - 75) <= 1 and True, "travel clips made")
    # exercise: hook only
    f2, s2 = video_folder("ex", [8, 9, 9, 6], kinds=["ex_intro", "ex_step", "ex_step", "ex_end"], persona="nam_bac",
                          presenter={"id": "chu-khi-cong", "image": 0, "layout": "xen_ke", "on": True})
    pl2 = P.build_plan(f2, s2, "exercise", scenes_of(f2, s2), None, "male", fps=24)
    check([p["scene"] for p in pl2.pieces] == [0] and pl2.pieces[0]["mode"] == "full", "exercise hook only")
    # CLI exit codes (D-27, stage)
    fresh_ledger()
    f3, s3 = video_folder("cli", [5, 8, 8], kinds=["product"] * 3)
    s3["segments"][1]["line"] = "Cau da sua"
    (f3 / "script.json").write_text(json.dumps(s3))
    fp = L.FakeProvider(clock=ck)
    check(L.main([str(f3), "--estimate"]) == 13, "D-27 exit 13 when a line was edited")
    s3["segments"][1]["line"] = "Cau 1"
    s3["stage"] = "script_review"
    (f3 / "script.json").write_text(json.dumps(s3))
    check(L.main([str(f3)]) == 9, "exit 9 with stage")
    s3.pop("stage")
    (f3 / "script.json").write_text(json.dumps(s3))
    check(L.main([str(f3), "--estimate"]) == 0, "CLI estimate ok")
    check(not (PD / "_spend.json").exists(), "CLI estimate: ledger untouched")


# ---------------------------------------------------------------- 8. real HTTP client against a local fake Hedra
class FakeHedra:
    """API server (port A) + result host (port B). Records every header it receives."""

    def __init__(self, mode="ok", clip=None, host_mode="ok"):
        self.mode, self.clip, self.host_mode = mode, clip, host_mode
        self.api_hits, self.api_auth, self.host_hits, self.host_auth, self.redirect_hits, self.bodies = [], [], [], [], [], []
        self.polls = {}
        outer = self

        class Api(http.server.BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def _send(self, code, obj=None, headers=None):
                body = json.dumps(obj or {}).encode()
                self.send_response(code)
                for k, v in (headers or {}).items():
                    self.send_header(k, v)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def _handle(self):
                n = int(self.headers.get("Content-Length") or 0)
                body = self.rfile.read(n) if n else b""
                outer.api_hits.append((self.command, self.path))
                outer.api_auth.append({k: v for k, v in self.headers.items() if k.lower() in ("authorization", "x-api-key")})
                outer.bodies.append(body)
                path = self.path
                if outer.mode == "redirect":
                    return self._send(302, {}, {"Location": f"http://127.0.0.1:{outer.host_port}/redirected"})
                if outer.mode == "402" and "/models/" in path and self.command == "POST":
                    return self._send(402, {"error": "INSUFFICIENT_BALANCE", "detail": KEY})
                if path.endswith("/files"):
                    return self._send(200, {"url": f"http://127.0.0.1:{outer.api_port}/handle/{len(outer.api_hits)}"})
                if "/models/" in path and self.command == "POST":
                    d = json.loads(body)
                    outer.last_input = d
                    return self._send(200, {"job_id": f"jb{len(outer.api_hits)}-{d['input'].get('duration', 0)}"})
                if path.endswith("/status"):
                    jid = path.split("/")[-2]
                    outer.polls[jid] = outer.polls.get(jid, 0) + 1
                    return self._send(200, {"status": "IN_PROGRESS" if outer.polls[jid] < 2 else "COMPLETED"})
                if "/jobs/" in path:
                    jid = path.rsplit("/", 1)[-1]
                    return self._send(200, {"outputs": [{"url": f"http://127.0.0.1:{outer.host_port}/out/{jid}.mp4?sig=SIGNED-SECRET"}], "cost": {"usd": 0.123}})
                self._send(404)

            do_GET = do_POST = _handle

        class Host(http.server.BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_GET(self):
                outer.host_hits.append(self.path)
                outer.host_auth.append({k: v for k, v in self.headers.items() if k.lower() in ("authorization", "x-api-key")})
                if self.path.startswith("/redirected"):
                    outer.redirect_hits.append(self.path)
                data = outer.clip_bytes(self.path)
                self.send_response(200)
                if outer.host_mode == "big":
                    self.send_header("Content-Length", str(500 * 1024 * 1024))
                    self.end_headers()
                    return
                self.send_header("Content-Length", str(len(data) + (5000 if outer.host_mode == "cut" else 0)))
                self.end_headers()
                self.wfile.write(data)
                self.wfile.flush()
                self.close_connection = True

        self.api = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Api)
        self.host = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Host)
        self.api_port, self.host_port = self.api.server_address[1], self.host.server_address[1]
        for srv in (self.api, self.host):
            threading.Thread(target=srv.serve_forever, daemon=True).start()

    def clip_bytes(self, path):
        name = path.split("?")[0].split("/")[-1]
        secs = float(name.split("-")[-1].split(".mp4")[0]) if "-" in name else 1.5
        red = T / "red.png"
        tone(T / "srv.mp3", secs)
        out = T / f"srv_{secs}.mp4"
        if not out.exists():
            L.make_fake_clip(red, T / "srv.mp3", secs, 25, out)
        return out.read_bytes()

    def stop(self):
        self.api.shutdown()
        self.host.shutdown()


def http_cfg(srv, **extra):
    env = dict(PRESENTER_LIPSYNC="hedra", HEDRA_API_KEY=KEY, HEDRA_BASE_URL=f"http://127.0.0.1:{srv.api_port}/v3",
               HEDRA_INPUT_JSON='{"image":"{image_url}","audio":"{audio_url}","duration":"{duration}","resolution":"{resolution}"}',
               PRESENTER_LIPSYNC_POLL_S="0.05", **extra)
    return cfg(**env)


def t_http():
    red = T / "red.png"
    Image.new("RGB", (1080, 1920), RED).save(red)
    f, s = video_folder("h1", [5, 8, 8], kinds=["product"] * 3)
    # normal flow, real client
    fresh_ledger()
    srv = FakeHedra()
    c = http_cfg(srv)
    out = []
    pl = plan_for(f, s)
    r = L.run(f, pl, c, clock=None, out=out.append)
    check(r["status"] == "ok" and len(r["done"]) == len(pl.pieces) == 3, f"http flow {r} {out}")
    check(all(a.get("Authorization") == f"Key {KEY}" for a in srv.api_auth), "keyed calls send 'Authorization: Key <key>'")
    check(srv.host_hits and all(not a for a in srv.host_auth), "D-29 result host gets no Authorization header")
    check(srv.last_input["input"]["resolution"] == "720p" and srv.last_input["input"]["audio"].startswith("http://127.0.0.1"), "input template filled")
    blob = json.dumps(out) + (PD / "_spend.json").read_text() + json.dumps(s)
    check(KEY not in blob and "SIGNED-SECRET" not in blob and "sig=" not in blob, "D-18 no key / signed URL in log, ledger, script.json")
    check(abs(sum(j["cost"] for j in jobs_of()) - 3 * 0.123) < 1e-6, "ledger takes the real cost")
    # bearer scheme
    srv2 = FakeHedra()
    p = L.HedraProvider(http_cfg(srv2, HEDRA_AUTH_SCHEME="bearer"))
    p.upload(red)
    check(srv2.api_auth[-1] == {"Authorization": f"Bearer {KEY}"}, "HEDRA_AUTH_SCHEME=bearer")
    srv2.stop()
    # estimate over HTTP never uploads
    n = len(srv.api_hits)
    check(L.HedraProvider(c).estimate_usd([3.0, 1.5]) == round(4.5 * 0.05, 4) and len(srv.api_hits) == n, "local estimate: no call")
    p_api = L.HedraProvider(http_cfg(srv, HEDRA_ESTIMATE_MODE="api"))
    p_api.estimate_usd([3.0])
    check(srv.api_hits[-1][1].endswith("/estimate") and "/files" not in srv.api_hits[-1][1], "api estimate hits /estimate only")
    srv.stop()
    # redirect not followed
    srv = FakeHedra(mode="redirect")
    prov = L.HedraProvider(http_cfg(srv))
    try:
        prov.upload(red)
        check(False, "redirect must raise")
    except L.LipsyncError as e:
        check(e.code == "redirect" and KEY not in str(e) and "/redirected" not in str(e) and "127.0.0.1" in str(e), f"D-29 redirect error text: {e}")
    check(srv.redirect_hits == [], "redirect target never contacted")
    srv.stop()
    # 402 error text: code + host only, the body (which echoes the key) is not repeated
    srv = FakeHedra(mode="402")
    prov = L.HedraProvider(http_cfg(srv))
    try:
        prov.submit("h", "h", 1.5)
        check(False, "402 must raise")
    except L.LipsyncError as e:
        check(e.code == "http_402" and str(e) == "HTTP 402 at 127.0.0.1" and e.__cause__ is None, f"402 text {e}")
    srv.stop()
    # network down: message has the host only
    srv = FakeHedra()
    prov = L.HedraProvider(http_cfg(srv))
    srv.stop()
    srv.api.server_close()
    try:
        prov.upload(red)
    except L.LipsyncError as e:
        check(e.code == "net" and KEY not in str(e), "net error text")
    # oversize / cut download
    for mode, code in (("big", "too_large"), ("cut", "net")):
        srv = FakeHedra(host_mode=mode)
        prov = L.HedraProvider(http_cfg(srv))
        dest = T / f"dl_{mode}.mp4"
        try:
            prov.download(f"http://127.0.0.1:{srv.host_port}/out/jb-1.5.mp4?sig=SIGNED-SECRET", dest, 10 * 1024 * 1024)
            check(False, f"{mode} must raise")
        except L.LipsyncError as e:
            check(e.code == code and "SIGNED-SECRET" not in str(e) and not dest.exists(), f"D-29/D-30 {mode}: {e}")
        srv.stop()
    # insecure base url refused; non-https result refused
    try:
        L.HedraProvider(cfg(PRESENTER_LIPSYNC="hedra", HEDRA_API_KEY=KEY, HEDRA_BASE_URL="http://api.example.com/v3"))
        check(False, "http base must be refused")
    except L.LipsyncError as e:
        check(e.code == "config", "http base url refused")
    check(L.redact(f"x https://a.b/c/d?sig=1 {KEY}", KEY) == "x https://a.b ***", "redact()")


def main():
    for fn in (t_json, t_planner, t_claims, t_skips, t_filters, t_flows, t_failures, t_fixes, t_concurrency, t_kinds_and_cli, t_http):
        print(f"-- {fn.__name__}", flush=True)
        try:
            fn()
        except Exception as e:           # a crash is a failure, but keep going to show the rest
            import traceback
            traceback.print_exc()
            FAILS.append(f"{fn.__name__} crashed: {type(e).__name__}: {e}")
    shutil.rmtree(T, ignore_errors=True)
    if FAILS:
        print(f"\n{len(FAILS)} FAILED")
        sys.exit(1)
    print("\nALL OK")


if __name__ == "__main__":
    main()
