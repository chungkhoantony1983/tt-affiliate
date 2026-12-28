"""Self-check of the presenter in the travel and exercise renderers (DR-0025 job #7 "C").

Fake presenter images, fake lip-sync clips written straight into the cache (no Hedra, no money), fake media. No network,
no Gemini / Groq / Drive / Sheet / Pixabay. Covers D-3, D-10, D-11 (FFmpeg command + video identical to origin/main when the
presenter is off), D-12 (travel join keeps -c:v copy), D-13, D-14 (missing piece), D-17 (goc), D-24 (post.txt label) and
D-33 (no dark bands under the face, text boxes tight) for travel and exercise.
Usage: .venv/bin/python scripts/selfcheck_presenter_travel_ex.py   (prints ALL OK or the failed checks)
"""
import hashlib
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
T = Path(tempfile.mkdtemp(prefix="presenter_trex_"))
CONTENT, PD = T / "content", T / "pd"
os.environ.update(PRESENTER_DIR=str(PD), PRESENTER_CONTENT_DIR=str(CONTENT), VIDEO_ROOT=str(T / "vroot"),
                  PRESENTER_LIPSYNC="fake", PRESENTER_LIPSYNC_MAX_S="12", PRESENTER_LIPSYNC_MODEL="m-test",
                  GEMINI_API_KEY="", GROQ_API_KEY="", PIXABAY_API_KEY="", DRIVE_FOLDER_ID="", BUFFER_API_KEY="", SPREADSHEET_ID="")
import presenter as P  # noqa: E402
import demo  # noqa: E402
import exercise  # noqa: E402
import travel  # noqa: E402
from PIL import Image  # noqa: E402

travel.log = lambda msg: None
# the macOS fonts of demo.py are absent on Linux: fall back to DejaVu (has the Vietnamese letters) for this check only
for _lst, _f in ((demo.FONT_BOLD, "DejaVuSans-Bold.ttf"), (demo.FONT_REGULAR, "DejaVuSans.ttf")):
    _lst.append(f"/usr/share/fonts/truetype/dejavu/{_f}")
FF = P.ffmpeg_bin()
RED, GREEN = (220, 30, 30), (30, 160, 30)
FAILS = []


def check(cond, msg):
    if not cond:
        FAILS.append(msg)
        print("FAIL:", msg)


def ff(*a):
    subprocess.run([FF, "-y", "-v", "error", *a], check=True)


def is_red(px):
    return px[0] > 170 and px[1] < 80 and px[2] < 80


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


def fake_clip(key, seconds):
    """Solid red 1080x1920 clip at 30 fps, as long as the piece (the lip-sync clip stand-in)."""
    dest = P.cache_path(key)
    dest.parent.mkdir(parents=True, exist_ok=True)
    ff("-f", "lavfi", "-i", f"color=c=red:s=1080x1920:r=30:d={seconds + 0.2}", "-c:v", "libx264", "-pix_fmt", "yuv420p",
       str(dest))


_n = [0]


def frame(video, t):
    _n[0] += 1
    out = T / f"f_{_n[0]}.png"
    ff("-ss", f"{t:.3f}", "-i", str(video), "-frames:v", "1", str(out))
    return Image.open(out).convert("RGB")


def n_frames(video):
    err = subprocess.run([FF, "-i", str(video), "-map", "0:v", "-f", "null", "-"], capture_output=True, text=True).stderr
    return int(re.findall(r"frame=\s*(\d+)", err)[-1])


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load_main(name):
    """origin/main's version of a module, loaded under another name (None when git cannot give it)."""
    r = subprocess.run(["git", "-C", str(ROOT), "show", f"origin/main:{name}.py"], capture_output=True, text=True)
    if r.returncode != 0:
        return None
    path = T / "base" / f"{name}_main.py"
    path.parent.mkdir(exist_ok=True)
    path.write_text(r.stdout, encoding="utf-8")
    spec = importlib.util.spec_from_file_location(f"{name}_main", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# ------------------------------------------------------------------ travel

SNAP = travel.load_profiles("vn", "en-us", "food")
FEMALE = SNAP["audience"]["voices"]["edge"]["female"]["voice"]
MALE = SNAP["audience"]["voices"]["edge"]["male"]["voice"]
ON = {"id": "co-gai-du-lich", "image": 0, "layout": "xen_ke", "position": "auto", "on": True}


def travel_folder(name, setting):
    f = T / name
    f.mkdir()
    for n in (1, 2):
        Image.new("RGB", (1080, 1920), GREEN).save(f / f"img_{n}.png")
    media = [{"provider": "pixabay", "id": str(i), "type": "image", "file": f"img_{i}.png",
              "page": f"https://pixabay.com/photos/{i}/", "author": "a", "license": "Pixabay Content License"}
             for i in (1, 2)]
    segs = []
    for i, (kind, beat, d) in enumerate([("hook", "hook", 4.0), ("answer", "a", 3.0), ("answer", "a", 2.5),
                                         ("answer", "b", 2.5), ("outro", "outro", 2.0)]):
        ff("-f", "lavfi", "-i", f"sine=frequency={300 + 40 * i}:duration={d}", str(f / f"audio_{i}.mp3"))
        segs.append({"kind": kind, "beat": beat, "line": f"Line number {i} is here.", "text": f"Text {i}",
                     "subs": {"vi": f"Dòng {i}."}, "duration": d, "media": i % 2, "subject": ["pho"], "fact_ids": []})
    script = {"segments": segs, "media": media, "voice": FEMALE, "caption": "c", "hashtags": ["#a"]}
    if setting is not None:
        script["presenter"] = setting
    return f, script


def run_travel(mod, f, script, record=None):
    """mod.render with FFmpeg commands recorded (paths made relative to the video folder)."""
    real = mod._ffmpeg

    def spy(cmd):
        if record is not None:
            record.append([str(c).replace(str(f), "<D>") for c in cmd])
        return real(cmd)

    mod._ffmpeg = spy
    try:
        return mod.render(script, [], SNAP, f)
    finally:
        mod._ffmpeg = real


def travel_checks():
    base = load_main("travel")
    if not base:
        print("NOTE: origin/main unavailable, regression compare skipped")
    # D-11: presenter absent / on=false -> identical commands and video as origin/main
    for label, setting in (("absent", None), ("off", {**ON, "on": False})):
        f1, s1 = travel_folder(f"tr_new_{label}", setting)
        c1 = []
        run_travel(travel, f1, s1, c1)
        check("presenter_pieces" not in s1 and "presenter_layout" not in s1, f"travel {label}: no presenter keys")
        if base:
            f2, s2 = travel_folder(f"tr_base_{label}", setting)
            c2 = []
            run_travel(base, f2, s2, c2)
            check(c1 == c2 and len(c1) == 6, f"travel {label}: FFmpeg commands equal to origin/main ({len(c1)} vs {len(c2)})")
            check(sha(f1 / "video.mp4") == sha(f2 / "video.mp4"), f"travel {label}: video.mp4 hash equal to origin/main")
    f, script = travel_folder("tr_on", ON)
    run_travel(travel, f, script)                             # pass 1: no clip yet -> keys + corner fallback
    pieces = script["presenter_pieces"]
    check(script["presenter_layout"] == "goc", "travel D-13: no hook clip -> goc")
    check([p["scene"] for p in pieces][:2] == [0, 1] and pieces[0]["mode"] == "full" and pieces[1]["mode"] == "split",
          f"travel: hook full + split planned, got {pieces}")
    segs = script["segments"]
    bounds = [tuple(s["speech_trim"]) for s in segs]
    pl = travel._presenter_setup(script, [], SNAP, f, bounds, [s["scene_dur"] for s in segs])[0]
    for p in pl.pieces:
        fake_clip(p["key"], p["seconds"])
    box = next(g["box"] for g in pl.goc if g["scene"] == 0)
    px = frame(f / "video.mp4", 1.0).getpixel((int(box[0] + box[2] / 2), int(box[1] + box[3] / 2)))
    check(is_red(px), f"travel D-17: corner circle shows the presenter still {px}")
    n_goc = n_frames(f / "video.mp4")
    cmds = []
    run_travel(travel, f, script, cmds)                       # pass 2: clips in the cache
    check(script["presenter_layout"] == "xen_ke", "travel: with clips -> xen_ke")
    join = cmds[-1]
    check("concat" in join and join[join.index("-c:v") + 1] == "copy", "travel D-12: join keeps -c:v copy")
    nf, want = n_frames(f / "video.mp4"), sum(x["scene_dur"] for x in segs) * travel.FPS
    check(abs(nf - want) <= len(segs) + 1 and abs(n_goc - want) <= len(segs) + 1, f"travel D-10: frames face {nf}, corner {n_goc}, want {want:.0f}")
    v, hook = f / "video.mp4", pieces[0]
    check(is_red(frame(v, 1.0).getpixel((20, 20))), "travel D-33: hook face full screen, NO dark band at (20,20)")
    check(is_red(frame(v, 1.0).getpixel((540, 1000))), "travel D-3: hook face centre")
    t_after = hook["seconds"] + 0.5
    check(not is_red(frame(v, t_after).getpixel((540, 1000))), "travel: after the hook the scene picture is back")
    px = frame(v, t_after).getpixel((20, 20))
    check(px[0] < 40 and px[1] < 100, f"travel: dark band is back after the face {px}")
    d0 = segs[0]["scene_dur"]
    check(is_red(frame(v, d0 + 0.5).getpixel((540, 200))), "travel: scene 2 split: face on top")
    check(not is_red(frame(v, d0 + 0.5).getpixel((540, 1500))), "travel: scene 2 split: picture below")
    # D-14: a non-hook clip gone -> that piece is the plain picture, render still succeeds
    P.cache_path(pieces[1]["key"]).unlink()
    run_travel(travel, f, script)
    check(not is_red(frame(v, d0 + 0.5).getpixel((540, 200))), "travel D-14: missing piece -> picture")
    check(is_red(frame(v, 1.0).getpixel((20, 20))), "travel D-14: hook still has its face")
    # D-13: no hook clip -> corner for the whole video
    P.cache_path(hook["key"]).unlink()
    run_travel(travel, f, script)
    check(script["presenter_layout"] == "goc" and not is_red(frame(v, 1.0).getpixel((540, 1000))),
          "travel D-13: hook clip gone -> corner, no full face")
    # text boxes come from the band-free layer; default output unchanged
    seg = segs[0]
    full, boxes, bare = travel._base_overlay(seg, script, [], SNAP, script["media"][0], parts=True)
    check(boxes and all(b[2] - b[0] < 1080 for b in boxes), f"travel: text boxes tight, not full width {boxes}")
    check(bare.getpixel((5, 5))[3] == 0 and full.getpixel((5, 5))[3] > 100, "travel: bare layer has no dark band")
    check(travel._base_overlay(seg, script, [], SNAP, script["media"][0]).tobytes() == full.tobytes(),
          "travel: _base_overlay default output unchanged")
    # post.txt (D-24)
    script["presenter_layout"] = "xen_ke"
    post = travel.write_post_kit(f, script, [], SNAP).read_text(encoding="utf-8")
    check("Video có người dẫn do AI tạo (" in post and "BẮT BUỘC bật nhãn 'Nội dung do AI tạo'" in post,
          "travel post.txt label")
    script.pop("presenter_layout")
    check("người dẫn do AI" not in travel.write_post_kit(f, script, [], SNAP).read_text(encoding="utf-8"),
          "travel post.txt: no label without a presenter in the last render")
    # voice mismatch -> no presenter keys, command back to plain
    script["voice"] = MALE
    run_travel(travel, f, script)
    check("presenter_layout" not in script and "presenter_pieces" not in script, "travel D-16: voice_mismatch -> none")


# ------------------------------------------------------------------ exercise

def exercise_folder(name, setting, persona="nam_bac"):
    f = T / name
    f.mkdir()
    ff("-f", "lavfi", "-i", "testsrc=s=640x360:r=24:d=4", "-c:v", "libx264", "-pix_fmt", "yuv420p", str(f / "clip_0.mp4"))
    segs = []
    for i, (kind, d) in enumerate([("ex_intro", 4.5), ("ex_step", 3.0), ("ex_end", 2.5)]):
        ff("-f", "lavfi", "-i", f"sine=frequency={300 + 50 * i}:duration={d}", str(f / f"audio_{i}.mp3"))
        segs.append({"kind": kind, "speaker": "narrator", "line": f"Dong tac so {i}.", "text": f"Buoc {i}", "duration": d,
                     "audio_path": str(f / f"audio_{i}.mp3")})
    script = {"series_id": "s", "series_title": "Bai tap", "hook": "Tap nhe moi ngay", "item": 1, "segments": segs,
              "clips": [{"file": "clip_0.mp4", "source": "test", "page": "x"}], "voice_persona": persona,
              "caption": "c", "hashtags": ["#a"], "scene_clip": [0, 0, 0]}
    if setting is not None:
        script["presenter"] = setting
    return f, script


def run_exercise(mod, f, script, record):
    real = mod.subprocess.run

    def spy(cmd, *a, **k):
        if "-filter_complex" in cmd and str(f / "video.mp4") in cmd:
            record.append([str(c).replace(str(f), "<D>") for c in cmd])
        return real(cmd, *a, **k)

    mod.subprocess.run = spy
    try:
        return mod.render(script, f)
    finally:
        mod.subprocess.run = real


def exercise_checks():
    base = load_main("exercise")
    EX = {"id": "chu-khi-cong", "image": 0, "layout": "xen_ke", "position": "auto", "on": True}
    for label, setting in (("absent", None), ("off", {**EX, "on": False})):
        f1, s1 = exercise_folder(f"ex_new_{label}", setting)
        c1 = []
        run_exercise(exercise, f1, s1, c1)
        check("presenter_pieces" not in s1, f"exercise {label}: no presenter keys")
        if base:
            f2, s2 = exercise_folder(f"ex_base_{label}", setting)
            c2 = []
            run_exercise(base, f2, s2, c2)
            check(len(c1) == 1 and c1 == c2, f"exercise {label}: FFmpeg command equal to origin/main")
            check(sha(f1 / "video.mp4") == sha(f2 / "video.mp4"), f"exercise {label}: video hash equal to origin/main")
    f, script = exercise_folder("ex_on", EX)
    run_exercise(exercise, f, script, [])                      # pass 1: keys; no clip -> corner
    check(script["presenter_layout"] == "goc", "exercise D-13: no hook clip -> goc")
    n_goc = n_frames(f / "video.mp4")
    pieces = script["presenter_pieces"]
    check([(p["scene"], p["mode"]) for p in pieces] == [(0, "full")], f"exercise: hook only, no split {pieces}")
    fake_clip(pieces[0]["key"], pieces[0]["seconds"])
    cmds = []
    run_exercise(exercise, f, script, cmds)
    check(script["presenter_layout"] == "xen_ke", "exercise: with the hook clip -> xen_ke")
    cmd = " ".join(cmds[0])
    check("eof_action=pass" in cmd, "exercise: eof_action=pass")
    check("fps=24" in cmd and "fps=30" not in cmd, "exercise D-10: clip converted to the renderer fps (24)")
    nf, want = n_frames(f / "video.mp4"), sum(x["scene_dur"] for x in script["segments"]) * 24
    check(abs(nf - want) <= 3 and abs(n_goc - want) <= 3, f"exercise: frames face {nf}, corner {n_goc}, want {want:.0f}")
    v = f / "video.mp4"
    check(is_red(frame(v, 1.0).getpixel((540, 1000))), "exercise: hook face full screen")
    check(not is_red(frame(v, pieces[0]["seconds"] + 0.8).getpixel((540, 1000))), "exercise: movement clip after the hook")
    check(not is_red(frame(v, script["segments"][0]["scene_dur"] + 1.0).getpixel((540, 300))),
          "exercise: no split on scene 2")
    script["voice_persona"] = "nu_nam"
    run_exercise(exercise, f, script, [])
    check("presenter_layout" not in script, "exercise D-16: voice_mismatch -> no presenter")
    script["voice_persona"], script["presenter_layout"] = "nam_bac", "xen_ke"
    exercise.write_post_kit(f, script)
    check("Video có người dẫn do AI tạo (" in (f / "post.txt").read_text(encoding="utf-8"), "exercise post.txt label")
    script.pop("presenter_layout")
    exercise.write_post_kit(f, script)
    check("người dẫn do AI" not in (f / "post.txt").read_text(encoding="utf-8"),
          "exercise post.txt: no label without a presenter")


# ------------------------------------------------------------------ fix round 1 (issue #95): lip-sync, claims, fallback

def _capture():
    import contextlib
    import io
    return contextlib.redirect_stdout(io.StringIO()), io.StringIO()


def lipsync_cmd(d, estimate, max_usd=None):
    """demo.presenter_lipsync_cmd in-process: (exit code, last stdout line parsed, whole stdout)."""
    import contextlib
    import io
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(io.StringIO()):
        code = demo.presenter_lipsync_cmd(d, estimate, max_usd)
    lines = buf.getvalue().strip().splitlines()
    return code, (json.loads(lines[-1]) if lines and lines[-1].startswith("{") else None), buf.getvalue()


def travel_lipsync_checks():
    shutil.rmtree(P.cache_dir(), ignore_errors=True)   # clips of the earlier cases share the same tones / keys
    f, script = travel_folder("tr_lip", ON)
    script["segments"][2]["line"] = "I visited Hoi An last spring and I love it."   # D-21 in English (reviewer blocking 2)
    topic = {"kind": "travel", "question": "q", "destination": "vn", "audience": "en-us", "pillar": "food",
             "profile_snapshot": SNAP}
    (f / "topic.json").write_text(json.dumps(topic), encoding="utf-8")
    (f / "facts.json").write_text("[]", encoding="utf-8")
    for seg in script["segments"]:
        seg["audio_line"] = seg["line"]
    (f / "script.json").write_text(json.dumps(script), encoding="utf-8")
    # 1. presenter_scenes = the scenes render() uses: clips made for ITS keys are found by the render (xen_ke)
    info = travel.presenter_scenes(f)
    pl = P.build_plan(f, info["script"], info["kind"], info["scenes"], info["boxes"], info["gender"], info["fps"])
    check(pl.active and pl.layout == "goc" and [p["scene"] for p in pl.pieces][:2] == [0, 1], f"travel presenter_scenes plan {pl.messages}")
    # 2. --estimate on a travel folder: one JSON line, $0, folder untouched
    before = {x.name: x.read_bytes() for x in f.iterdir() if x.is_file()}
    code, res, _ = lipsync_cmd(f, True)
    check(code == 0 and res and res["status"] == "estimate" and res["need"] >= 2 and res["record"]["keys"],
          f"travel --estimate works (was exit 4): {code} {res}")
    check(before == {x.name: x.read_bytes() for x in f.iterdir() if x.is_file()}, "travel --estimate wrote a file")
    check({p["key"] for p in pl.pieces} == {p["key"] for p in P.build_plan(f, info["script"], "travel", info["scenes"], info["boxes"],
                                                                          info["gender"], info["fps"]).pieces}, "travel plan is deterministic")
    # 3. the paid run (fake provider) -> clips -> the job rebuilds the video itself (Q-11)
    real_ro = travel.render_only

    def ro(d, revoice_all=None):   # the real render_only needs facts / media lookups: same render() underneath
        sc = json.loads((d / "script.json").read_text(encoding="utf-8"))
        travel.render(sc, [], SNAP, d)
        sc.pop("needs_render", None)
        (d / "script.json").write_text(json.dumps(sc), encoding="utf-8")
        return 0
    travel.render_only = ro
    try:
        code, res, out = lipsync_cmd(f, False)
    finally:
        travel.render_only = real_ro
    check(code == 0 and res and res["status"] == "ok" and len(res["done"]) == res["need"] and res["rebuilt"] is True
          and "[LIPSYNC_REBUILT]" in out, f"travel lip-sync run + rebuild: {code} {res}")
    sc = json.loads((f / "script.json").read_text(encoding="utf-8"))
    check(sc.get("presenter_layout") == "xen_ke" and not sc.get("needs_render"), f"travel: rebuilt with the clips (same keys) {sc.get('presenter_layout')}")
    check(sc["presenter_claims"] and sc["presenter_claims"][0]["scene"] == 2, f"travel presenter_claims {sc.get('presenter_claims')}")
    check(is_red(frame(f / "video.mp4", 1.0).getpixel((540, 1000))), "travel: the rebuilt video shows the face")
    # 4. C-0025-1: approve is blocked while a claim stands (video.mp4 exists, nothing else wrong first)
    seen = []
    old_log = travel.log
    travel.log = seen.append
    try:
        code = travel.approve(f)
    finally:
        travel.log = old_log
    check(code == travel.EXIT_NOT_READY and any("[PRESENTER_CLAIM]" in str(x) for x in seen), f"travel approve blocked by claim: {code}")
    # 5. a render error with the presenter -> one more build without it (C-0025-5)
    real_scene = travel._render_scene

    def failing(*a, **k):
        if k.get("face") or k.get("goc") or (len(a) > 14 and (a[14] or (len(a) > 15 and a[15]))):
            raise RuntimeError("FFmpeg failed with exit code 1")
        return real_scene(*a, **k)
    travel._render_scene = failing
    try:
        sc = json.loads((f / "script.json").read_text(encoding="utf-8"))
        travel.render(sc, [], SNAP, f)
    finally:
        travel._render_scene = real_scene
    check(not any(k in sc for k in ("presenter_pieces", "presenter_layout", "presenter_claims")) and (f / "video.mp4").is_file(),
          "travel: presenter build error -> video without the presenter")
    # 6. a crop outside the picture -> skipped, video builds
    bad = json.loads((CONTENT / "co-gai-du-lich.json").read_text())
    bad["id"] = "anh-nho-tr"
    (PD / "anh-nho-tr").mkdir(exist_ok=True)
    Image.new("RGB", (64, 64), RED).save(PD / "anh-nho-tr" / "tiny.png")
    bad["images"][0]["file"] = "tiny.png"
    bad["images"][0]["sha256"] = P.sha256_file(PD / "anh-nho-tr" / "tiny.png")
    (CONTENT / "anh-nho-tr.json").write_text(json.dumps(bad), encoding="utf-8")
    f2, s2 = travel_folder("tr_tiny", dict(ON, id="anh-nho-tr"))
    run_travel(travel, f2, s2)
    check((f2 / "video.mp4").is_file() and "presenter_layout" not in s2, "travel: crop outside the picture -> no presenter, video built")
    # 7. old CLI of presenter_lipsync.py refuses travel (its scene lengths would not match the render)
    r = subprocess.run([sys.executable, str(ROOT / "presenter_lipsync.py"), str(f), "--estimate"], capture_output=True, text=True)
    check(r.returncode == 4, f"presenter_lipsync.py CLI on travel -> 4, got {r.returncode}")


def exercise_lipsync_checks():
    EX = {"id": "chu-khi-cong", "image": 0, "layout": "xen_ke", "position": "auto", "on": True}
    shutil.rmtree(P.cache_dir(), ignore_errors=True)
    f, script = exercise_folder("ex_lip", EX)
    script["segments"][1]["line"] = "Mình đã tập bài này mỗi ngày."
    for seg in script["segments"]:
        seg["audio_line"] = seg["line"]
    (f / "script.json").write_text(json.dumps(script), encoding="utf-8")
    info = exercise.presenter_scenes(f)
    check(info["fps"] == 24 and info["kind"] == "exercise" and info["gender"] == "male", f"exercise presenter_scenes {info['fps']} {info['gender']}")
    before = {x.name: x.read_bytes() for x in f.iterdir() if x.is_file()}
    code, res, _ = lipsync_cmd(f, True)
    check(code == 0 and res and res["status"] == "estimate" and res["need"] == 1 and [p["scene"] for p in res["pieces"]] == [0],
          f"exercise --estimate: hook only {code} {res}")
    check(before == {x.name: x.read_bytes() for x in f.iterdir() if x.is_file()}, "exercise --estimate wrote a file")
    code, res, out = lipsync_cmd(f, False)
    check(code == 0 and res and res["status"] == "ok" and res["rebuilt"] is True and "[LIPSYNC_REBUILT]" in out, f"exercise run + rebuild {code} {res}")
    sc = json.loads((f / "script.json").read_text(encoding="utf-8"))
    check(sc.get("presenter_layout") == "xen_ke" and is_red(frame(f / "video.mp4", 1.0).getpixel((540, 1000))),
          "exercise: rebuilt with the hook face (keys from presenter_scenes match the render)")
    check(sc["presenter_claims"] and sc["presenter_claims"][0]["scene"] == 1, f"exercise presenter_claims {sc.get('presenter_claims')}")
    # C-0025-1: finish() will not approve nor mark the curriculum while a claim stands, even with --skip-approval
    marked = []
    real_mark, real_ro = exercise.mark_done, demo.approval_step
    exercise.mark_done = lambda *a, **k: marked.append(a)
    try:
        import contextlib
        import io
        with contextlib.redirect_stdout(io.StringIO()):
            r = exercise.finish(f, sc, True)
    finally:
        exercise.mark_done = real_mark
    check(r["status"] == "rejected" and not marked and not (f / "post.txt").exists(), f"exercise claim blocks approval: {r}")
    # presenter build error -> one more build without it
    real_render = exercise._render

    def failing(script, out_dir, use_presenter=True):
        out = real_render(script, out_dir, use_presenter)
        if use_presenter:
            raise RuntimeError("FFmpeg failed with exit code 1")
        return out
    exercise._render = failing
    try:
        sc = json.loads((f / "script.json").read_text(encoding="utf-8"))
        with contextlib.redirect_stdout(io.StringIO()):
            exercise.render(sc, f)
    finally:
        exercise._render = real_render
    check(not any(k in sc for k in ("presenter_pieces", "presenter_layout", "presenter_claims")), "exercise: build error -> no presenter keys")
    check(not is_red(frame(f / "video.mp4", 1.0).getpixel((540, 1000))), "exercise: video rebuilt without the face")


try:
    make_presenters()
    travel_checks()
    exercise_checks()
    travel_lipsync_checks()
    exercise_lipsync_checks()
finally:
    shutil.rmtree(T, ignore_errors=True)
print("ALL OK" if not FAILS else f"{len(FAILS)} FAILED")
sys.exit(1 if FAILS else 0)
