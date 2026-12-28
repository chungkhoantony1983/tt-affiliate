"""
Daily no-equipment exercise video (not a sales video).

Every series runs: intro video (curiosity: origin, who it is for, 1–2 sourced highlights, when to
practise) → one video per move → summary video recapping every move in at most 3 minutes.

Next item in content/exercise_curriculum.json → narration from the curriculum text (no LLM, so the
text is exactly what the operator approved) → Gemini TTS → clips with captions → approval →
Google Drive → item marked done.

Series listed in ink_figure.STEPS are drawn by code (ink figure on a paper scroll, DR-0036). For any
other series, clips that show the actual move are made by hand in the Gemini app from prompts this module writes
(storage/clips/<series>/prompts_*.txt). An item without clips stops before any voice call.

  python demo.py --exercise                    # make the next item (or write its clip prompts)
  python demo.py --exercise --allow-stock      # generic Pixabay clips instead (needs PIXABAY_API_KEY)
  python demo.py --exercise-rerender DIR       # re-render a folder (no new TTS calls)

Voice: training content uses the northern male narrator.
"""
import json
import os
import subprocess
import time
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path

import demo
import ink_figure

CURRICULUM = Path("content/exercise_curriculum.json")
PIXABAY_CACHE = Path("storage/pixabay_cache")   # Pixabay terms: cache search results for 24 h
LOCAL_CLIPS = Path("storage/clips")              # operator's own clips, used before Pixabay
VIDEO_BOX = (360, 920)                           # top y and height of the clip area (texts above/below)
UA = {"User-Agent": "tt-affiliate-video/1.0"}    # Pixabay answers 403 to Python's default UA
# Separate daily quota from the product videos (gemini-3.8-flash-tts). Not the -lite model:
# it read the director's notes aloud (2026-11-12 test).
DEFAULT_TTS_MODEL = "gemini-3.1-flash-tts-preview"
# Intro (6 lines) and summary (10 lines) use yet another model so they never eat the move videos' quota
EXTRA_TTS_MODEL = "gemini-2.5-flash-preview-tts"
SUMMARY_MAX_SECONDS = 180
BACKDROP = "nen_cuon_giay.mp4"                   # scroll behind the ink figure, one per video folder
CLIPS_PER_VIDEO = 3
W, H = demo.W, demo.H


# ---------------------------------------------------------------------------
# Curriculum
# ---------------------------------------------------------------------------

def load_curriculum() -> dict:
    return json.loads(CURRICULUM.read_text(encoding="utf-8"))


def next_move(cur: dict):
    """First move not done yet that has steps written. Returns (series, move) or (None, None)."""
    for series in cur["series"]:
        for move in series["moves"]:
            if not move.get("done") and move.get("steps"):
                return series, move
    return None, None


def next_item(cur: dict):
    """What to make next: ("intro", series, None), ("move", series, move) or ("summary", series, None).

    A series is finished before the next one starts. A series whose intro or moves are not written
    yet blocks (returns ("blocked", series, None)) rather than being skipped."""
    for series in cur["series"]:
        intro, summary = series.get("intro_video"), series.get("summary_video")
        if not intro or not intro.get("segments"):
            if not all(m.get("done") for m in series["moves"]):
                return "blocked", series, None
        elif not intro.get("done"):
            return "intro", series, None
        for move in series["moves"]:
            if not move.get("done"):
                return ("move", series, move) if move.get("steps") else ("blocked", series, None)
        if summary and not summary.get("done"):
            return "summary", series, None
    return None, None, None


def mark_done(series_id: str, item) -> None:
    """item: move number, "intro" or "summary"."""
    cur = load_curriculum()
    for series in cur["series"]:
        if series["id"] != series_id:
            continue
        if item in ("intro", "summary"):
            series[f"{item}_video"]["done"] = True
        for move in series["moves"]:
            if move["n"] == item:
                move["done"] = True
    CURRICULUM.write_text(json.dumps(cur, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _following(cur: dict, series: dict, move: dict):
    """The move after this one (for the 'see you tomorrow' line), or None."""
    moves = series["moves"]
    idx = next(i for i, m in enumerate(moves) if m["n"] == move["n"])
    return moves[idx + 1] if idx + 1 < len(moves) else None


def _preceding(series: dict, move: dict):
    """The move before this one in the series (for the 'yesterday we did' line), or None."""
    moves = series["moves"]
    idx = next(i for i, m in enumerate(moves) if m["n"] == move["n"])
    return moves[idx - 1] if idx > 0 else None


def _opening_line(series: dict, move: dict) -> str:
    """Spoken opening of a move video. From the second move of a series that has a 'welcome' line:
    greeting + link to the previous move; otherwise the series title and move name."""
    prev = _preceding(series, move)
    if series.get("welcome") and prev:
        return (f"{series['welcome']} Hôm qua mình tập {prev['name']}, bạn nào chưa xem thì tìm bài "
                f"{prev['n']} trong kênh nhé. Hôm nay mình tập bài {move['n']}, {move['name']}.")
    return f"{series['title']}, bài {move['n']}: {move['name']}."


def build_script(cur: dict, series: dict, move: dict) -> dict:
    """Segments straight from the approved curriculum text: intro, one per step, closing.
    On-screen texts (series 'prepare_screen', move 'screens') never change the spoken 'line'."""
    title = f"Bài {move['n']}: {move['name']}"
    segs = [{"kind": "ex_intro", "speaker": "narrator",
             "line": f"{_opening_line(series, move)} {series['prepare']}",
             # the title is already at the top of the frame
             "screen": series.get("prepare_screen") or series["prepare"],
             "text": "Chuẩn bị"}]
    steps = move["steps"]
    screens = move.get("screens") or []
    for i, step in enumerate(steps, 1):
        seg = {"kind": "ex_step", "speaker": "narrator", "line": step, "text": f"Bước {i}/{len(steps)}"}
        short = screens[i - 1].strip() if i <= len(screens) and isinstance(screens[i - 1], str) else ""
        if short:  # shorter on-screen text; an empty entry shows the spoken line
            seg["screen"] = short
        segs.append(seg)

    nxt = _following(cur, series, move)
    if nxt:
        tomorrow = f"Ngày mai mình tập bài {nxt['n']}, {nxt['name']} nhé."
    elif series.get("summary_video"):
        tomorrow = f"Ngày mai mình tổng kết lại cả {len(series['moves'])} động tác nhé."
    else:
        tomorrow = "Theo dõi để tập chuỗi tiếp theo nhé."
    careful = move.get("careful", "")
    segs.append({"kind": "ex_end", "speaker": "narrator",
                 "line": f"Làm {move['reps'].lower()}. {careful} "
                         f"Đây là bài vận động nhẹ, không phải phương pháp chữa bệnh. {tomorrow}",
                 "text": move["reps"]})
    for s in segs:
        s["line"] = " ".join(s["line"].split())

    caption = (f"{series['title']} – {title}. {series['intro']} "
               f"Lưu lại để tập mỗi sáng. Bài tập vận động nhẹ, không phải phương pháp chữa bệnh.")
    return {"hook": title, "series_id": series["id"], "series_title": series["title"], "item": move["n"],
            "careful": careful, "caption": caption, "hashtags": series.get("hashtags", [])[:5],
            "segments": segs}


def build_intro_script(series: dict) -> dict:
    """Series intro: lines and screen texts as written (and source-checked) in the curriculum."""
    intro = series["intro_video"]
    segs = [{"kind": s["kind"], "speaker": "narrator", "line": " ".join(s["line"].split()),
             "screen": s.get("screen", ""), "text": s["text"], "clip": s.get("clip", "00.mp4")}
            for s in intro["segments"]]
    return {"hook": intro["title"], "series_id": series["id"], "series_title": series["title"],
            "item": "intro", "caption": intro["caption"], "hashtags": series.get("hashtags", [])[:5],
            "segments": segs}


def build_summary_script(series: dict) -> dict:
    """Series summary: opening, one quick line per move (name + cue + reps), closing."""
    summary = series["summary_video"]
    segs = [{"kind": "ex_info", "speaker": "narrator", "line": summary["opening"],
             "screen": f"{len(series['moves'])} động tác · tập liền một mạch", "text": "Tổng kết"}]
    for m in series["moves"]:
        segs.append({"kind": "ex_recap", "speaker": "narrator", "move_n": m["n"],
                     "line": f"Bài {m['n']}, {m['name']}. {m['cue']} {m['reps']}.",
                     "screen": f"{m['cue']} {m['reps']}.", "text": f"Bài {m['n']} · {m['name']}"})
    segs.append({"kind": "ex_info", "speaker": "narrator", "line": summary["closing"],
                 "screen": "Tập đều mỗi sáng · chỉ làm trong sức mình", "text": "Hết bài"})
    for s in segs:
        s["line"] = " ".join(s["line"].split())
    return {"hook": summary["title"], "series_id": series["id"], "series_title": series["title"],
            "item": "summary", "caption": summary["caption"], "hashtags": series.get("hashtags", [])[:5],
            "segments": segs}


# ---------------------------------------------------------------------------
# Pixabay illustration clips
# ---------------------------------------------------------------------------

def _pixabay_search(query: str) -> list:
    PIXABAY_CACHE.mkdir(parents=True, exist_ok=True)
    cache = PIXABAY_CACHE / f"{demo._slug(query)}.json"
    if cache.exists() and time.time() - cache.stat().st_mtime < 24 * 3600:
        return json.loads(cache.read_text(encoding="utf-8"))
    key = os.environ.get("PIXABAY_API_KEY", "").strip()
    if not key:
        raise RuntimeError("PIXABAY_API_KEY not set in .env")
    url = "https://pixabay.com/api/videos/?" + urllib.parse.urlencode(
        {"key": key, "q": query, "per_page": 200, "safesearch": "true"})
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
        hits = json.load(r).get("hits", [])
    cache.write_text(json.dumps(hits), encoding="utf-8")
    return hits


def _is_ink(series: dict) -> bool:
    """Drawn by ink_figure.py (DR-0036) instead of clips made by hand in the Gemini app."""
    return series["id"] in ink_figure.STEPS


def _clip_dir(series: dict) -> Path:
    # ink clips get their own folder: they never replace the operator's older clips
    return LOCAL_CLIPS / series["id"] / "ink" if _is_ink(series) else LOCAL_CLIPS / series["id"]


def ink_names(series: dict, kind: str = "", move: dict = None) -> list:
    """Clip files one item needs from ink_figure; without kind, everything the series can ask for."""
    names = ["backdrop.mp4", "00.mp4"]
    if kind in ("", "intro"):
        names += [s["clip"] for s in (series.get("intro_video") or {}).get("segments", []) if s.get("clip")]
    if kind == "summary":
        names += [f"{m['n']:02d}_{m.get('peak_step', 1)}.mp4" for m in series["moves"]]
    if kind in ("", "move"):
        for m in [move] if move else series["moves"]:
            names += [f"{m['n']:02d}_flow.mp4"] + [f"{m['n']:02d}_{k}.mp4" for k in range(1, len(m["steps"]) + 1)]
            names += [name for _, _, name in _angle_wanted(m)]
    return names


def draw_ink(series: dict, kind: str, move: dict = None) -> None:
    if _is_ink(series):
        ink_figure.ensure_clips(series["id"], ink_names(series, kind, move), _clip_dir(series))


def set_ink(script: dict, series: dict, out_dir: Path) -> None:
    """Mark the script as ink style and put the scroll backdrop in the video folder."""
    if _is_ink(series):
        script["look"] = "ink"
        (out_dir / BACKDROP).write_bytes((_clip_dir(series) / "backdrop.mp4").read_bytes())


def scene_clip_files(series: dict, move: dict):
    """Per-scene clip files that show the actual move, or None if this move has no step clips yet.

    storage/clips/<series>/00.mp4      ready stance, shared by every move (intro + closing scenes)
    storage/clips/<series>/NN_K.mp4    step K of move NN
    A step without its own clip uses the nearest earlier step's clip."""
    d, nn = _clip_dir(series), f"{move['n']:02d}"
    steps = [d / f"{nn}_{k}.mp4" for k in range(1, len(move["steps"]) + 1)]
    if not any(p.exists() for p in steps):
        return None
    resolved, last = [], next(p for p in steps if p.exists())
    for p in steps:
        last = p if p.exists() else last
        resolved.append(last)
    ready = d / "00.mp4"
    calm = ready if ready.exists() else resolved[0]
    if _is_ink(series):   # the whole move as a preview and a recap, instead of a man standing still
        calm = d / f"{nn}_flow.mp4"
    return [calm] + resolved + [calm]


# Extra camera angles for steps that are hard to read from the front (move["angles"] = {"K": view}).
# The angle clip plays in a small panel beside the front clip, so the front view stays the main one.
ANGLE_VIEWS = {
    "side": ("Góc nghiêng", "side view from his left, the whole body in profile"),
    "back": ("Nhìn từ sau", "back view from behind him, so left and right match the viewer's"),
}


def _angle_wanted(move: dict) -> list:
    """[(step k, view, file name)] for the angle clips this move asks for."""
    nn = f"{move['n']:02d}"
    return [(int(k), view, f"{nn}_{k}_{view}.mp4") for k, view in sorted(move.get("angles", {}).items())
            if view in ANGLE_VIEWS and 1 <= int(k) <= len(move["steps"])]


def scene_angle_files(series: dict, move: dict) -> list:
    """Per scene (same order as scene_clip_files): (path, view) of an existing angle clip, or None."""
    d = _clip_dir(series)
    by_step = {k: (d / name, view) for k, view, name in _angle_wanted(move) if (d / name).exists()}
    return [None] + [by_step.get(k) for k in range(1, len(move["steps"]) + 1)] + [None]


def attach_angles(script: dict, series: dict, move: dict, out_dir: Path) -> None:
    """Copy the move's angle clips into the video folder; script["scene_angle"][i] = {clip, label} or None."""
    angles = scene_angle_files(series, move)
    script["scene_angle"] = [None] * len(script["segments"])
    for i, a in enumerate(angles[:len(script["segments"])]):
        if not a:
            continue
        path, view = a
        dest = out_dir / f"clip_{len(script['clips'])}.mp4"
        dest.write_bytes(path.read_bytes())
        script["clips"].append({"file": dest.name, "source": f"local:{path.name}"})
        script["scene_angle"][i] = {"clip": len(script["clips"]) - 1, "label": ANGLE_VIEWS[view][0]}


def missing_clips(series: dict, move: dict) -> list:
    """File names of the clips this move needs that are not in the clip folder yet:
    the shared ready stance, one clip per step, and the angle clips listed in move['angles']."""
    d, nn = _clip_dir(series), f"{move['n']:02d}"
    names = ["00.mp4"] + [f"{nn}_{k}.mp4" for k in range(1, len(move["steps"]) + 1)]
    names += [name for _, _, name in _angle_wanted(move)]
    return [n for n in names if not (d / n).exists()]


def _step_action(en: str) -> str:
    """Prompt sentence for a step clip. A scene shorter than its clip only plays the start of the
    clip, so the main action has to come first (C-0006-6)."""
    return (f"He {en}. The main action happens within the first three seconds, "
            f"then he holds the final pose still until the end of the clip.")


def write_prompts(series: dict, move: dict) -> Path:
    """prompts_NN.txt with one Gemini-app video prompt per clip still missing for this move."""
    d, nn = _clip_dir(series), f"{move['n']:02d}"
    d.mkdir(parents=True, exist_ok=True)
    wanted = []
    if not (d / "00.mp4").exists() and series.get("ready_en"):
        wanted.append(("00.mp4", "Tư thế chuẩn bị (dùng chung cho mọi bài)",
                       f"Over about eight seconds he {series['ready_en']}."))
    for k, (vi, en) in enumerate(zip(move["steps"], move.get("steps_en", [])), 1):
        if not (d / f"{nn}_{k}.mp4").exists():
            wanted.append((f"{nn}_{k}.mp4", f"Bước {k}: {vi}", _step_action(en)))
    steps_en = move.get("steps_en", [])
    for k, view, name in _angle_wanted(move):
        if not (d / name).exists() and k <= len(steps_en):
            label, framing = ANGLE_VIEWS[view]
            wanted.append((name, f"Bước {k} – {label} (khung nhỏ cạnh clip chính): {move['steps'][k - 1]}",
                           _step_action(steps_en[k - 1]),
                           MOVE_LOOK.replace("front view", framing)))
    return _write_prompt_file(series, d / f"prompts_{nn}.txt",
                              f"{series['title']} bài {move['n']}: {move['name']}", wanted)


def _first_existing(paths: list):
    return next((p for p in paths if p.exists()), None)


def intro_clip_files(series: dict):
    """Per-scene clips for the intro (each scene names its clip; missing ones fall back to the
    other intro clips or the ready stance). None if no usable clip exists yet."""
    d = _clip_dir(series)
    pool = [d / "00.mp4"] + [d / n for n in series["intro_video"].get("clip_prompts", {})]
    if not _first_existing(pool):
        return None
    return [(d / s.get("clip", "00.mp4")) if (d / s.get("clip", "00.mp4")).exists() else _first_existing(pool)
            for s in series["intro_video"]["segments"]]


def summary_clip_files(series: dict, script: dict):
    """Per-scene clips for the summary: each move shows its key step (peak_step), the opening and
    closing show the ready stance. None if no clip exists at all."""
    d = _clip_dir(series)
    moves = {m["n"]: m for m in series["moves"]}
    files = []
    for seg in script["segments"]:
        m = moves.get(seg.get("move_n"))
        if m:
            nn = f"{m['n']:02d}"
            order = [d / f"{nn}_{m.get('peak_step', 1)}.mp4"] + \
                    [d / f"{nn}_{k}.mp4" for k in range(1, len(m["steps"]) + 1)]
            files.append(_first_existing(order) or _first_existing([d / "00.mp4"]))
        else:
            files.append(_first_existing([d / "00.mp4"]))
    if not any(files):
        return None
    fallback = next(f for f in files if f)
    return [f or fallback for f in files]


def write_intro_prompts(series: dict) -> Path:
    """prompts_intro.txt: the shared ready stance plus the intro's own clips, whichever are missing."""
    d = _clip_dir(series)
    d.mkdir(parents=True, exist_ok=True)
    wanted = []
    if not (d / "00.mp4").exists() and series.get("ready_en"):
        wanted.append(("00.mp4", "Tư thế chuẩn bị (dùng chung cho mọi bài)",
                       f"Over about eight seconds he {series['ready_en']}."))
    segs = series["intro_video"]["segments"]
    for name, action in series["intro_video"].get("clip_prompts", {}).items():
        if not (d / name).exists():
            # Show which narration each clip plays under, so the operator can judge the fit
            used = [f"cảnh {i}: {s.get('screen') or s.get('text', '')}" for i, s in enumerate(segs, 1)
                    if s.get("clip") == name]
            # Intro shots set their own framing (wide, close-up), so no full-body rule
            wanted.append((name, "; ".join(used) or "Cảnh cho video mở đầu", action, CINEMATIC_LOOK))
    return _write_prompt_file(series, d / "prompts_intro.txt",
                              f"{series['title']} — video mở đầu", wanted)


# Avoid the word "tripod": video models tend to draw one in the frame. Describe the framing instead.
MOVE_LOOK = ("Realistic vertical 9:16 video, full body visible from head to feet, front view, locked-off "
             "static shot from chest height with no camera movement, slow smooth tai chi tempo, natural light. "
             "No text, no captions, no music, no other people, no camera equipment or stands visible in the frame.")
CINEMATIC_LOOK = ("Realistic vertical 9:16 video, slow smooth tai chi tempo, natural light. "
                  "No text, no captions, no music, no other people.")


def _write_prompt_file(series: dict, path: Path, heading: str, wanted: list) -> Path:
    """wanted: (file name, Vietnamese description, action sentence[, look]) per missing clip."""
    d = path.parent
    lines = [f"PROMPT VIDEO CHO APP GEMINI — {heading}", "",
             "Cách làm:",
             "1. Mở gemini.google.com (hoặc app Gemini) → Video → chọn khung Dọc (9:16).",
             "2. Dán từng prompt bên dưới, MỖI PROMPT MỘT CUỘC TRÒ CHUYỆN MỚI (chat cũ làm Gemini bám theo clip",
             "   trước và làm sai động tác). Nhân vật giữ giống nhau nhờ phần mô tả người trong prompt.",
             "3. Xem kỹ: tay, chân, hướng nhìn có đúng như dòng tiếng Việt không. Sai thì tạo lại.",
             f"4. Tải video về, đổi tên đúng như dòng 'Lưu thành', bỏ vào thư mục {d}/",
             "5. Đủ clip thì chạy lại: .venv/bin/python demo.py --exercise",
             "   (Phải đủ mọi clip trong danh sách rồi mới chạy lệnh. Hết lượt tạo video thì để hôm sau làm tiếp.)",
             ""]
    for name, vi, action, *look in wanted:
        lines += ["=" * 70, f"Lưu thành: {name}", f"Nội dung: {vi}", "",
                  f"{look[0] if look else MOVE_LOOK} The person is "
                  f"{series.get('character_en', 'a calm middle-aged person')}. {action}", ""]
    if not wanted:
        lines.append("Đã đủ clip.")
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def copy_scene_clips(files: list, out_dir: Path) -> tuple:
    """Copy the distinct clips into the video folder. Returns (clips, scene index → clip index)."""
    clips, index = [], {}
    for f in files:
        if f not in index:
            dest = out_dir / f"clip_{len(clips)}.mp4"
            dest.write_bytes(f.read_bytes())
            index[f] = len(clips)
            clips.append({"file": dest.name, "source": f"local:{f.name}"})
    return clips, [index[f] for f in files]


def pick_clips(series: dict, move_n: int) -> list:
    """Relevant real-footage Pixabay clips (required tag present, excluded ids and AI-generated
    dropped), rotated per move."""
    tag = series.get("clip_tag", "").lower()
    exclude = set(series.get("clip_exclude", []))
    hits = [h for h in _pixabay_search(series.get("clip_query", tag))
            if tag in h.get("tags", "").lower() and "ai generated" not in h.get("tags", "").lower()
            and h["id"] not in exclude]
    if not hits:
        raise RuntimeError(f"No Pixabay clips tagged '{tag}'")
    hits.sort(key=lambda h: h["id"])
    start = (move_n - 1) % len(hits)
    return [hits[(start + k) % len(hits)] for k in range(min(CLIPS_PER_VIDEO, len(hits)))]


def download_clips(hits: list, out_dir: Path) -> list:
    clips = []
    for k, h in enumerate(hits):
        v = h["videos"]
        # 'medium' is ~1280–1920 wide: sharp enough for the 1080-wide frame, quick to decode
        src = next((v[s] for s in ("medium", "large", "small") if v.get(s, {}).get("url")), None)
        if not src:
            continue
        dest = out_dir / f"clip_{k}.mp4"
        req = urllib.request.Request(src["url"], headers=UA)
        dest.write_bytes(demo._http_bytes(req, timeout=180))
        clips.append({"file": dest.name, "source": f"pixabay:{h['id']}", "page": h["pageURL"]})
    if not clips:
        raise RuntimeError("Could not download any Pixabay clip")
    return clips


# ---------------------------------------------------------------------------
# Render
# ---------------------------------------------------------------------------

DISCLAIMER = "Bài vận động nhẹ, không phải phương pháp chữa bệnh"
INK_RED, INK_DARK, INK_SOFT = "#A3161C", "#2A241C", "#5E5240"


def _ink_texts(draw, script: dict, i: int, angle_box: tuple = None) -> None:
    """Texts on the paper scroll: title band above, the step under the figure's feet."""
    seg = script["segments"][i]
    x0, _, x1, _ = ink_figure.SHEET
    wide = x1 - x0 - 70

    def block(text, y, size, color, bold=True, gap=10):
        return demo._text_block(draw, text, y, demo._font(size, bold=bold), color=color, max_w=wide, stroke=0, gap=gap)

    block(script["series_title"].upper(), 138, 38, INK_SOFT)
    size = next((s for s in (70, 62, 54, 46) if draw.textlength(script["hook"], font=demo._font(s)) <= wide), 40)
    block(script["hook"], 200, size, INK_RED)
    if angle_box:
        x, y, w, h = angle_box
        label = script["scene_angle"][i]["label"]
        font = demo._font(30)
        draw.text((x + (w - draw.textlength(label, font=font)) / 2, y + h + 4), label, font=font, fill=INK_SOFT)

    pill = demo._font(50)
    title = "Xem trước & chuẩn bị" if seg["kind"] == "ex_intro" else seg["text"]   # this scene previews the move
    y = demo._pill(draw, title, 1272, pill, fill=INK_RED, color="white") + 20
    if seg["kind"] == "ex_end":
        y = block(script["careful"], y, 44, INK_DARK) + 12 if script.get("careful") else y
        block(DISCLAIMER, y, 32, INK_SOFT, bold=False)
    else:
        y = block(seg.get("screen", seg["line"]), y, 44, INK_DARK)
        if seg["kind"] == "ex_end_intro":
            block(DISCLAIMER, y + 12, 32, INK_SOFT, bold=False)


def _overlay(script: dict, i: int, angle_box: tuple = None):
    """Transparent 1080x1920 layer with the texts for scene i (kept clear of TikTok's bottom UI).
    angle_box: (x, y, w, h) of the angle panel, labelled above it."""
    from PIL import Image, ImageDraw
    seg = script["segments"][i]
    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(canvas)
    if script.get("look") == "ink":
        _ink_texts(draw, script, i, angle_box)
        return canvas
    if angle_box:
        label = (script.get("scene_angle") or [])[i]["label"]
        x, y, w, _ = angle_box
        font = demo._font(30)
        tw = draw.textlength(label, font=font)
        draw.text((x + (w - tw) / 2, y - 44), label, font=font, fill="#FFE14D",
                  stroke_width=4, stroke_fill="black")
    demo._text_block(draw, script["series_title"].upper(), 120, demo._font(40), color="#FFE14D", stroke=4)
    demo._text_block(draw, script["hook"], 180, demo._font(70), stroke=7)
    if script.get("stock", True):  # generic stock footage, not the move itself
        demo._text_block(draw, "Hình minh hoạ", 300, demo._font(30, bold=False), color="#DDDDDD", stroke=3)

    if seg["kind"] == "ex_end":
        y = demo._pill(draw, seg["text"], 1330, demo._font(60), fill="#FFE14D", color="black") + 30
        if script.get("careful"):
            y = demo._text_block(draw, script["careful"], y, demo._font(46), stroke=5, gap=10) + 20
        demo._text_block(draw, DISCLAIMER, y, demo._font(34, bold=False), color="#DDDDDD", stroke=4)
    else:
        y = demo._pill(draw, seg["text"], 1310, demo._font(52), fill="#FFE14D", color="black") + 26
        y = demo._text_block(draw, seg.get("screen", seg["line"]), y, demo._font(50), stroke=5, gap=10)
        if seg["kind"] == "ex_end_intro":  # the intro states health benefits, so it carries the disclaimer too
            demo._text_block(draw, DISCLAIMER, y + 20, demo._font(34, bold=False), color="#DDDDDD", stroke=4)
    return canvas


def _clip_info(path: Path) -> tuple:
    """(width, height, seconds) of a clip, read from ffmpeg's stream info."""
    import re
    err = subprocess.run([demo._ffmpeg_bin(), "-i", str(path)], capture_output=True, text=True).stderr
    m = re.search(r"Video:.*?(\d{3,5})x(\d{3,5})", err)
    d = re.search(r"Duration: (\d+):(\d+):([\d.]+)", err)
    secs = int(d.group(1)) * 3600 + int(d.group(2)) * 60 + float(d.group(3)) if d else 0.0
    return (int(m.group(1)), int(m.group(2))) + (secs,) if m else (1920, 1080, secs)


MAX_SLOWDOWN = 1.6  # a clip shorter than its scene plays up to this much slower before it loops


def _clip_fps(path: Path) -> float:
    import re
    err = subprocess.run([demo._ffmpeg_bin(), "-i", str(path)], capture_output=True, text=True).stderr
    m = re.search(r"Video:.*?([\d.]+) fps", err)
    return float(m.group(1)) if m else float(demo.FPS)


# Gemini app (Veo) 720x1280 clips carry a ~52 px sparkle mark at the bottom right, on the floor; its
# centre moves between clips (seen 600–620, 1155–1210), so the box covers all of them
GEMINI_MARK = {(720, 1280): "delogo=x=566:y=1122:w=88:h=122"}


def _fg_filter(path: Path) -> str:
    """Landscape clips fill the clip box (sides cropped) so people are big enough to see;
    portrait clips are fitted whole so heads and feet stay in frame."""
    bw, bh = W, VIDEO_BOX[1]
    w, h, _ = _clip_info(path)
    mark = GEMINI_MARK.get((w, h))
    pre = f"{mark}," if mark else ""
    if w >= h:
        return f"{pre}scale={bw}:{bh}:force_original_aspect_ratio=increase,crop={bw}:{bh}"
    return f"{pre}scale={bw}:{bh}:force_original_aspect_ratio=decrease"


SPEECH_LEAD, SPEECH_TAIL = 0.06, 0.15  # silence kept before/after the voice in each audio file
XFADE = 0.3                             # picture cross-fade between scenes (voice is not overlapped)


def _speech_bounds(audio: Path, total: float) -> tuple:
    """(start, end) of the voice in an audio file: TTS pads ~0.3 s before and ~0.8 s after the line,
    which stacked with GAP into a 1.3 s dead pause at every scene change."""
    import re
    err = subprocess.run([demo._ffmpeg_bin(), "-i", str(audio), "-af", "silencedetect=noise=-45dB:d=0.1",
                          "-f", "null", "-"], capture_output=True, text=True).stderr
    starts = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", err)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", err)]
    start = ends[0] if starts and starts[0] < 0.01 and ends else 0.0
    end = starts[-1] if starts and (len(ends) < len(starts) or ends[-1] >= total - 0.05) else total
    if end <= start:
        return 0.0, total
    return max(start - SPEECH_LEAD, 0.0), min(end + SPEECH_TAIL, total)


def _pingpong(clip: Path) -> Path:
    """clip played forward then backward: loops without the jump back to the first frame
    (slow tai chi motion reads naturally in reverse). Cached next to the clip."""
    pp = clip.with_name(f"_pp_{clip.name}")
    if not pp.exists():
        subprocess.run([demo._ffmpeg_bin(), "-y", "-v", "error", "-i", str(clip), "-filter_complex",
                        "[0:v]split[f][b];[b]reverse[r];[f][r]concat=n=2:v=1:a=0[v]", "-map", "[v]",
                        "-an", "-map_metadata", "-1", "-map_chapters", "-1", "-c:v", "libx264", "-crf", "16", "-preset", "fast", str(pp)], check=True)
    return pp


def _clip_input(clip: Path, dur: float) -> tuple:
    """ffmpeg input args for a scene of dur seconds and the slowdown factor. Short clips (Gemini makes
    8–10 s) are slowed a little to fit the narration; if still too short they ping-pong instead of
    jumping back to the start."""
    clip_secs = _clip_info(clip)[2] or dur
    slow = min(max(dur / clip_secs, 1.0), MAX_SLOWDOWN)
    src = _pingpong(clip) if dur / slow > clip_secs + 0.05 else clip
    return ["-stream_loop", "-1", "-t", f"{dur / slow + 0.1:.3f}", "-i", str(src)], slow


# Angle clip panel, left of the (portrait) front clip: the right side sits under TikTok's button column.
# x = 60 clears the ~54 px that tall phones crop; the panel overlaps the front clip's left edge by ~29 px.
ANGLE_PANEL_W, ANGLE_PANEL_X = 250, 60
INK_PANEL = (56, 330, 360, 368)
STEP_MIN_SECONDS = 5.0       # an ex_step scene lasts at least this long: the picture holds after the line
EDGE_NARRATOR_RATE = "-10%"  # edge-tts narrator rate for exercise videos (product videos keep demo.VOICES)


def _angle_panel_box(clip: Path) -> tuple:
    """(x, y, w, h) of the angle panel: bottom-left of the clip box; ink figures go in the empty top-left corner."""
    w, h, _ = _clip_info(clip)
    if (w, h) == (ink_figure.FIG_W, ink_figure.FIG_H):
        return INK_PANEL
    ph = round(ANGLE_PANEL_W * h / w / 2) * 2
    top, box_h = VIDEO_BOX
    return ANGLE_PANEL_X, top + box_h - ph, ANGLE_PANEL_W, ph


def _alpha_bands(img, gap: int = 24, pad: int = 6) -> list:
    """Boxes (x0, y0, x1, y1) of the text blocks on the transparent `_overlay` layer: rows with ink, split where
    >= `gap` empty rows separate them (DR-0025 Q-6: the presenter's mouth must not sit under any of them)."""
    a = img.getchannel("A")
    w, h = a.size
    bands, start, last = [], None, None
    for y in range(h):
        if a.crop((0, y, w, y + 1)).getbbox():
            if start is None:
                start = y
            elif y - last > gap:
                bands.append((start, last))
                start = y
            last = y
    if start is not None:
        bands.append((start, last))
    boxes = []
    for y0, y1 in bands:
        bb = a.crop((0, y0, w, y1 + 1)).getbbox()
        boxes.append((max(bb[0] - pad, 0), max(y0 - pad, 0), min(bb[2] + pad, w), min(y1 + 1 + pad, h)))
    return boxes


def _timing(script: dict, out_dir: Path) -> tuple:
    """(fps, [(speech start, speech end)], [scene seconds]): the one place that decides how long a scene lasts
    (render() and presenter_scenes() both use it, so the lip-sync clips are cut for the lengths the render uses)."""
    segs, clips = script["segments"], script["clips"]
    n = len(segs)
    # Gemini clips are 24 fps: keep that rate instead of duplicating one frame a second for 25 fps
    clip_rates = {round(_clip_fps(out_dir / c["file"])) for c in clips}
    fps = clip_rates.pop() if len(clip_rates) == 1 else demo.FPS
    bounds = []
    for seg in segs:
        audio = out_dir / Path(seg["audio_path"]).name
        bounds.append(_speech_bounds(audio, seg["duration"]))
    durs = []
    for i, seg in enumerate(segs):
        s0, s1 = bounds[i]
        dur = (s1 - s0) + demo.GAP + (demo.END_HOLD if i == n - 1 else 0)
        if seg["kind"] == "ex_step":
            dur = max(dur, STEP_MIN_SECONDS)  # audio is padded with silence to scene_dur below
        durs.append(dur)
    return fps, bounds, durs


def _overlays(script: dict, out_dir: Path) -> dict:
    """The text layers of every scene, drawn once (only when a presenter needs their boxes)."""
    segs, clips = script["segments"], script["clips"]
    angles = script.get("scene_angle") or [None] * len(segs)
    overlays = {}
    for i in range(len(segs)):
        angle = angles[i] if i < len(angles) else None
        overlays[i] = _overlay(script, i, _angle_panel_box(out_dir / clips[angle["clip"]]["file"]) if angle else None)
    return overlays


def _presenter_scene_data(script: dict, out_dir: Path, bounds: list, durs: list, overlays: dict) -> tuple:
    scenes, boxes = [], {}
    for i, seg in enumerate(script["segments"]):
        boxes[i] = _alpha_bands(overlays[i])
        scenes.append({"kind": seg["kind"], "duration": durs[i], "s0": bounds[i][0],
                       "audio": out_dir / Path(seg["audio_path"]).name})
    return scenes, boxes


def presenter_scenes(d: Path) -> dict:
    """DR-0025: what presenter.build_plan needs for a built exercise folder (demo.py --presenter-lipsync): the same
    scenes, lengths, fps and text boxes render() uses. Only the hook (scene 0) ever gets a face clip."""
    import presenter

    script = json.loads((d / "script.json").read_text(encoding="utf-8"))
    fps, bounds, durs = _timing(script, d)
    overlays = _overlays(script, d)
    scenes, boxes = _presenter_scene_data(script, d, bounds, durs, overlays)
    return {"script": script, "kind": "exercise", "scenes": scenes, "boxes": boxes,
            "gender": presenter.voice_gender("exercise", script), "fps": fps}


def _presenter_drop(script: dict) -> None:
    for key in ("presenter_pieces", "presenter_layout", "presenter_claims"):
        script.pop(key, None)


def _presenter_setup(script: dict, out_dir: Path, bounds: list, durs: list, fps: float, overlays: dict) -> tuple:
    """DR-0025: (plan, goc inputs). No `presenter` / on=false -> (None, {}) and nothing else runs, so the FFmpeg
    command is exactly as before (D-11). Exercise videos only get the face on the hook (scene 0, no split: it
    would cover the movement clip) or the corner still. Presenter problems come back as plan.messages; the caller
    also catches anything unexpected (C-0025-5)."""
    setting = script.get("presenter")
    _presenter_drop(script)
    if not isinstance(setting, dict) or not setting.get("on"):
        return None, {}
    import presenter

    if script.get("look") == "ink":   # a full-screen face would be printed onto the paper: corner still only
        script["presenter"] = {**setting, "layout": "goc"}
    scenes, boxes = _presenter_scene_data(script, out_dir, bounds, durs, overlays)
    plan = presenter.build_plan(out_dir, script, "exercise", scenes, boxes, presenter.voice_gender("exercise", script),
                                fps)
    for msg in plan.messages:
        print(f"   {msg}")
    if not plan.active:
        return plan, {}
    script["presenter_pieces"] = plan.to_json()
    script["presenter_layout"] = plan.layout
    script["presenter_claims"] = presenter.report_claims(script["segments"])   # Q-17 / C-0025-1
    goc = {}
    if plan.layout == "goc":
        size = int(plan.presenter.get("size", 300))
        goc = {"still": presenter.goc_png(plan.presenter, plan.image_index, out_dir / "_pgoc.png", size),
               "ring": presenter.goc_ring_png(size, out_dir / "_pgoc_ring.png", plan.presenter.get("shape", "circle")),
               "size": size, "placements": plan.goc}
    return plan, goc


def _ink_chain(i: int, fig: int, slow: float, fps: float) -> str:
    """Ink scenes are built black on white; the finished video is then multiplied onto the scroll once.
    One scroll input per scene made ffmpeg hang on the summary (30 video inputs)."""
    x, y = (W - ink_figure.FIG_W) // 2, ink_figure.HEADER_BOTTOM + 6
    return f"[{fig}:v]setpts={slow:.3f}*PTS,fps={fps},format=gbrp,pad={W}:{H}:{x}:{y}:white[base{i}];"


def render(script: dict, out_dir: Path) -> str:
    """Render video.mp4. A presenter that breaks the build never stops the video: one more try without it (C-0025-5)."""
    try:
        return _render(script, out_dir)
    except Exception:
        if not script.get("presenter_layout"):   # set only after the presenter was planned: this failure is its fault
            raise
        print("[PRESENTER_SKIPPED] render_failed: building the video without the presenter")
        return _render(script, out_dir, use_presenter=False)


def _render(script: dict, out_dir: Path, use_presenter: bool = True) -> str:
    segs, clips = script["segments"], script["clips"]
    n = len(segs)
    angles = script.get("scene_angle") or [None] * n
    inputs, filters, temp = [], [], []
    for p in out_dir.glob("_pp_*.mp4"):  # left over from a failed render; the clip may have changed
        p.unlink()
    fps, bounds, durs = _timing(script, out_dir)
    presenter_on = isinstance(script.get("presenter"), dict) and bool(script["presenter"].get("on")) and use_presenter
    overlays = {}
    pres_plan, pgoc = None, {}
    if presenter_on:   # only when asked for: the text layers are drawn once here and saved below
        try:
            overlays = _overlays(script, out_dir)
            pres_plan, pgoc = _presenter_setup(script, out_dir, bounds, durs, fps, overlays)
        except Exception as e:
            print(f"   [PRESENTER_SKIPPED] error ({type(e).__name__})")
            _presenter_drop(script)
            overlays, pres_plan, pgoc = {}, None, {}
    else:
        _presenter_drop(script)
    ink = script.get("look") == "ink"
    k = 0  # next ffmpeg input index
    for i, seg in enumerate(segs):
        s0, s1 = bounds[i]
        dur = durs[i]
        seg["scene_dur"] = round(dur, 3)
        seg["speech_trim"] = [round(s0, 3), round(s1, 3)]
        vdur = dur + (XFADE if i < n - 1 else 0)  # overlaps the next scene by the cross-fade
        ci = script["scene_clip"][i] if script.get("scene_clip") else i % len(clips)
        clip = out_dir / clips[ci]["file"]
        angle = angles[i] if i < len(angles) else None
        aclip = out_dir / clips[angle["clip"]]["file"] if angle else None
        png = out_dir / f"_scene_{i}.png"
        (overlays[i] if i in overlays else _overlay(script, i, _angle_panel_box(aclip) if aclip else None)).save(png)
        temp.append(png)
        args, slow = _clip_input(clip, vdur)
        inputs += args
        v = k
        k += 1
        # Blurred full-frame copy behind, clip in the box between the texts, texts on top
        top, box_h = VIDEO_BOX
        chain = _ink_chain(i, v, slow, fps) if ink else (f"[{v}:v]setpts={slow:.3f}*PTS,fps={fps},split=2[bgs{i}][fgs{i}];"
                 f"[bgs{i}]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},"
                 f"boxblur=25:2,eq=brightness=-0.18[bg{i}];"
                 f"[fgs{i}]{_fg_filter(clip)}[fg{i}];"
                 f"[bg{i}][fg{i}]overlay=(W-w)/2:{top}+({box_h}-h)/2[base{i}];")
        if aclip:
            aargs, aslow = _clip_input(aclip, vdur)
            inputs += aargs
            x, y, pw, ph = _angle_panel_box(aclip)
            if ink:
                chain += (f"[{k}:v]setpts={aslow:.3f}*PTS,fps={fps},scale={pw}:{ph}:flags=area,format=gbrp,"
                          f"pad={W}:{H}:{x}:{y}:white[ang{i}];"
                          f"[base{i}][ang{i}]blend=all_mode=multiply:shortest=1[based{i}];")
            amark = GEMINI_MARK.get(_clip_info(aclip)[:2])
            chain += "" if ink else (f"[{k}:v]setpts={aslow:.3f}*PTS,fps={fps},{amark + ',' if amark else ''}"
                      f"scale={pw - 8}:{ph - 8},"
                      f"pad={pw}:{ph}:4:4:white[ang{i}];"
                      f"[base{i}][ang{i}]overlay={x}:{y}[based{i}];")
            k += 1
            base_label = f"based{i}"
        else:
            base_label = f"base{i}"
        piece = pres_plan.piece_for(i) if pres_plan and pres_plan.layout == "xen_ke" else None
        if piece:   # face clip on the scene picture, under the text layer (hook only: no split in exercise videos)
            import presenter

            inputs += ["-i", str(piece["clip"])]
            chain += ";".join(presenter.piece_filter(piece, pres_plan, f"{k}:v", base_label, f"{base_label}p", fps,
                                                     f"p{i}")) + ";"
            base_label += "p"
            k += 1
            print(f"   Scene {i + 1}: presenter {piece['mode']} {piece['seconds']:g}s")
        inputs += ["-loop", "1", "-framerate", str(fps), "-t", f"{vdur:.3f}", "-i", str(png)]
        o = k
        k += 1
        filters.append(chain + f"[{base_label}][{o}:v]overlay=0:0,setsar=1,format=yuv420p,"
                               f"trim=duration={vdur:.3f},setpts=PTS-STARTPTS,fps={fps}[v{i}]")
        print(f"   Scene {i + 1} [{seg['kind']}]: {dur:.1f}s  {clips[ci]['source']}"
              + (f" (x{slow:.2f} slower)" if slow > 1.01 else "")
              + (f" + {angle['label']}: {clips[angle['clip']]['source']}" if angle else ""))
    base = k
    for i, seg in enumerate(segs):
        inputs += ["-i", str(out_dir / Path(seg["audio_path"]).name)]
        s0, s1 = bounds[i]
        fade_out_at = max(s1 - s0 - 0.05, 0)
        filters.append(f"[{base + i}:a]atrim=start={s0:.3f}:end={s1:.3f},asetpts=PTS-STARTPTS,"
                       f"aresample=44100,aformat=channel_layouts=mono,"
                       f"afade=t=in:st=0:d=0.02,afade=t=out:st={fade_out_at:.3f}:d=0.05,"
                       f"apad=whole_dur={seg['scene_dur']:.3f}[a{i}]")
    final = "vpre" if pgoc else "vout"
    joined = "vink" if ink else final
    # Picture cross-fades; scene i+1 starts XFADE early, so total length = sum of scene_dur (matches audio)
    prev, offset = "v0", 0.0
    for i in range(1, n):
        offset += segs[i - 1]["scene_dur"]
        out = joined if i == n - 1 else f"x{i}"
        filters.append(f"[{prev}][v{i}]xfade=transition=fade:duration={XFADE}:offset={offset:.3f}[{out}]")
        prev = out
    if n == 1:
        filters.append(f"[v0]null[{joined}]")
    if ink:
        inputs += ["-stream_loop", "-1", "-i", str(out_dir / BACKDROP)]
        filters.append(f"[vink]format=gbrp[ink];[{base + n}:v]fps={fps},format=gbrp[scroll];"
                       f"[ink][scroll]blend=all_mode=multiply:shortest=1,format=yuv420p[{final}]")
    if pgoc:   # corner still over the finished picture; scene i spans [sum of earlier scene_dur, + scene_dur]
        import presenter

        spans, glow, t = {}, [], 0.0
        for i, seg in enumerate(segs):
            spans[i] = (t, t + seg["scene_dur"])
            glow.append((t, t + bounds[i][1] - bounds[i][0]))
            t += seg["scene_dur"]
        g = base + n + (1 if ink else 0)
        tt = f"{t:.3f}"   # looped stills must end: overlay would otherwise wait for them forever
        inputs += ["-loop", "1", "-framerate", str(fps), "-t", tt, "-i", str(pgoc["still"]),
                   "-loop", "1", "-framerate", str(fps), "-t", tt, "-i", str(pgoc["ring"])]
        filters += presenter.goc_filter(final, f"{g}:v", "vout", pgoc["placements"], spans, pgoc["size"], f"{g + 1}:v",
                                        glow)
    filters.append("".join(f"[a{i}]" for i in range(n)) + f"concat=n={n}:v=0:a=1[aout]")

    video_path = out_dir / "video.mp4"
    cmd = [demo._ffmpeg_bin(), "-y", *inputs, "-filter_complex", ";".join(filters),
           "-map", "[vout]", "-map", "[aout]", "-map_metadata", "-1", "-map_chapters", "-1", "-c:v", "libx264", "-preset", "medium", "-crf", "21",
           "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", str(video_path)]
    print(f"🎬 Rendering exercise video ({n} scenes, {len(clips)} clip(s))...")
    result = subprocess.run(cmd, capture_output=True, text=True)
    temp += [out_dir / "_pgoc.png", out_dir / "_pgoc_ring.png"]
    for p in temp + list(out_dir.glob("_pp_*.mp4")):  # ping-pong copies are rebuilt on each render
        p.unlink(missing_ok=True)
    if result.returncode != 0:
        print(result.stderr[-3000:])
        raise RuntimeError(f"FFmpeg failed with exit code {result.returncode}")
    size = video_path.stat().st_size / 1e6
    print(f"✅ Video: {video_path}  ({size:.1f} MB, {sum(s['scene_dur'] for s in segs):.1f}s)")
    return str(video_path)


# ---------------------------------------------------------------------------
# Flow
# ---------------------------------------------------------------------------

def _post_line(script: dict) -> str:
    import presenter
    return presenter.post_line(script)


def write_post_kit(out_dir: Path, script: dict) -> None:
    caption = f"{script['caption']} {' '.join(script['hashtags'])}".strip()
    credits = "\n".join(f"- {c.get('page', c['source'])}" for c in script["clips"])
    (out_dir / "post.txt").write_text(
        "=== CAPTION (copy) ===\n"
        f"{caption}\n\n"
        "=== CHECKLIST ĐĂNG ===\n"
        "[ ] Lấy video.mp4 về điện thoại (app Google Drive)\n"
        "[ ] TikTok → + → Tải lên → chọn video, dán caption\n"
        "[ ] KHÔNG gắn sản phẩm (video bài tập, không phải video bán hàng)\n"
        "[ ] Cài đặt khác → BẬT nhãn 'Nội dung do AI tạo' (giọng đọc và hình do AI tạo)\n"
        f"{_post_line(script)}"
        "[ ] Đăng\n\n"
        "=== CLIP MINH HOẠ (Pixabay không bắt buộc ghi nguồn) ===\n"
        f"{credits}\n",
        encoding="utf-8")


def _item_label(script: dict) -> str:
    return {"intro": "video mở đầu", "summary": "video tổng kết"}.get(script["item"], f"bài {script['item']}")


def finish(out_dir: Path, script: dict, skip_approval: bool) -> dict:
    video_path = render(script, out_dir)
    total = sum(s["scene_dur"] for s in script["segments"])
    if script["item"] == "summary" and total > SUMMARY_MAX_SECONDS:
        print(f"⚠️  Summary is {total:.0f}s, over the {SUMMARY_MAX_SECONDS}s limit — shorten the cues")
    (out_dir / "script.json").write_text(json.dumps(script, ensure_ascii=False, indent=2), encoding="utf-8")
    import presenter
    if presenter.has_presenter(script) and script.get("presenter_claims"):   # C-0025-1: even with --skip-approval
        print("❌ Video có người dẫn mà lời kể trải nghiệm cá nhân (xem [PRESENTER_CLAIM] ở trên): sửa lời rồi dựng lại; "
              "chưa duyệt, giáo trình chưa đánh dấu xong")
        return {"status": "rejected", "dir": str(out_dir)}
    if not skip_approval and not demo.approval_step(script, video_path):
        print("❌ Rejected — files kept. Re-render without new voice calls: "
              f"python demo.py --exercise-rerender {out_dir}")
        return {"status": "rejected", "dir": str(out_dir)}
    write_post_kit(out_dir, script)
    mark_done(script["series_id"], script["item"])
    print(f"📚 Curriculum: {script['series_title']} {_item_label(script)} → done")
    sent = True
    if not skip_approval:   # DR-0037: only a video a person said yes to is queued on Buffer
        import buffer_publish
        sent = buffer_publish.auto_send(out_dir)
    result = {"status": "ready_for_manual_upload", "dir": str(out_dir)}
    if os.environ.get("DRIVE_FOLDER_ID"):
        result.update(demo.move_to_drive(out_dir, f"Bài tập - {script['series_title']}", keep=not sent))
    return result


def run_next(base_dir: Path, skip_approval: bool, allow_stock: bool = False) -> dict:
    cur = load_curriculum()
    kind, series, move = next_item(cur)
    if kind is None:
        raise RuntimeError(f"Every series in {CURRICULUM} is done — add the next series")
    if kind == "blocked":
        raise RuntimeError(f"Series '{series['title']}' is not written yet (intro_video, steps of every move, "
                           f"summary_video) — fill it in {CURRICULUM} and have it approved")

    draw_ink(series, kind, move)
    if kind == "intro":
        script, files, slug = build_intro_script(series), intro_clip_files(series), "00_gioithieu"
        prompts_fn = lambda: write_intro_prompts(series)
        heading = f"{series['title']} — video mở đầu"
    elif kind == "summary":
        script = build_summary_script(series)
        files, slug = summary_clip_files(series, script), "99_tongket"
        prompts_fn, heading = None, f"{series['title']} — video tổng kết"
    else:
        script, files, slug = build_script(cur, series, move), scene_clip_files(series, move), f"{move['n']:02d}"
        prompts_fn = lambda: write_prompts(series, move)
        heading = f"{series['title']} — bài {move['n']}: {move['name']}"

    if files is None and not allow_stock:
        # Stop before any voice call: the clips have to be made in the Gemini app first
        if not prompts_fn:
            raise RuntimeError("No clips at all for the summary — the move clips are missing from storage/clips")
        prompts = prompts_fn()
        print(f"🎞️  {heading}: chưa có clip. Làm clip theo {prompts}")
        return {"status": "needs_clips", "dir": str(prompts)}
    if files is not None and prompts_fn and not _is_ink(series):
        prompts_fn()  # keeps the list of clips still missing up to date
    if files is not None and kind == "move":
        missing = missing_clips(series, move)
        if missing:  # still renders (stand-in clips, no angle panel), but says so before the voice is made
            print(f"⚠️  Thiếu clip: {', '.join(missing)} — cảnh thiếu sẽ mượn clip khác, clip góc phụ thiếu thì "
                  f"không có khung nhỏ. Nên làm đủ clip trong {_clip_dir(series)}/ rồi mới chạy lại.")

    out_dir = base_dir / f"{datetime.now():%Y%m%d_%H%M%S}_baitap_{series['id']}_{slug}"
    out_dir.mkdir(parents=True, exist_ok=True)
    print("\n" + "=" * 60)
    print(f"🧘 {heading}")
    print("=" * 60)

    if files is not None:
        script["clips"], script["scene_clip"] = copy_scene_clips(files, out_dir)
        script["stock"] = False
        set_ink(script, series, out_dir)
        if kind == "move":
            attach_angles(script, series, move, out_dir)
    else:
        script["clips"] = download_clips(pick_clips(series, move["n"] if move else 1), out_dir)
        script["stock"] = True
    persona = demo.choose_persona({"category": "tập luyện"})
    model = (os.environ.get("EXERCISE_TTS_MODEL", DEFAULT_TTS_MODEL) if kind == "move"
             else os.environ.get("EXERCISE_EXTRA_TTS_MODEL", EXTRA_TTS_MODEL))
    # Slower edge-tts narrator for this call only (Gemini ignores the rate); product videos keep theirs
    narrator = demo.VOICES["narrator"]
    demo.VOICES["narrator"] = (narrator[0], EDGE_NARRATOR_RATE, narrator[2])
    try:
        demo.generate_voiceovers(script["segments"], out_dir, persona, model=model)
    finally:
        demo.VOICES["narrator"] = narrator
    script["voice_persona"] = persona
    return finish(out_dir, script, skip_approval)


def rerender(out_dir: Path, skip_approval: bool) -> dict:
    """Re-render with the existing voice. Picks up clips added to storage/clips/ since the first run,
    so a video made with stand-in clips can get the real ones without new voice calls."""
    script = json.loads((out_dir / "script.json").read_text(encoding="utf-8"))
    cur = load_curriculum()
    series = next((s for s in cur["series"] if s["id"] == script["series_id"]), None)
    if series:
        item = script["item"]
        draw_ink(series, item if item in ("intro", "summary") else "move",
                 next((m for m in series["moves"] if m["n"] == item), None))
        if item == "intro":
            files = intro_clip_files(series)
        elif item == "summary":
            files = summary_clip_files(series, script)
        else:
            move = next(m for m in series["moves"] if m["n"] == item)
            files = scene_clip_files(series, move)
        if files is not None:
            for old in out_dir.glob("clip_*.mp4"):
                old.unlink()
            script["clips"], script["scene_clip"] = copy_scene_clips(files, out_dir)
            script["stock"] = False
            set_ink(script, series, out_dir)
            script.pop("scene_angle", None)
            if item not in ("intro", "summary"):
                attach_angles(script, series, move, out_dir)
            print(f"🎞️  Clips: {[c['source'] for c in script['clips']]}")
    return finish(out_dir, script, skip_approval)


def render_existing(out_dir: Path) -> str:
    """Rebuild video.mp4 from the files in the folder (new lip-sync clips): no clip lookup, no approval, no
    curriculum mark, no Drive. Used by demo.py --presenter-lipsync."""
    script = json.loads((out_dir / "script.json").read_text(encoding="utf-8"))
    video_path = render(script, out_dir)
    script.pop("needs_render", None)
    (out_dir / "script.json").write_text(json.dumps(script, ensure_ascii=False, indent=2), encoding="utf-8")
    return video_path
