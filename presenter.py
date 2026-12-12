"""AI presenter overlay (DR-0025, capability presenter-overlay): config, planning and FFmpeg filters.

No network, no AI, no import of demo.py / backend/. The paid lip-sync call lives in presenter_lipsync.py
(which imports this module, never the other way round). Everything here is deterministic: same input -> same plan.

Public API for the three renderers (video_motion / travel / exercise) and for demo.py:

  build_plan(folder, script, video_kind, scenes, text_boxes=None, voice_gender=None, fps=25, env=None) -> Plan
      One call per render. `scenes` = [{"kind", "duration" (s), "beat" (travel), "audio" (Path audio_N.mp3),
      "s0" (optional, start of the voice in the audio)}], `text_boxes` = {scene_index: [(x0, y0, x1, y1), ...]}
      in the 1080x1920 frame (see DR-0025 Q-6 for where each renderer gets them).
      Never raises for presenter problems (C-0025-5): returns Plan.active=False + Plan.messages instead.
      Plan.layout is "off" | "xen_ke" | "goc"; Plan.pieces[i]["clip"] is the cached lip-sync file or None (= missing).
      Plan.messages are log lines ("[PRESENTER_SKIPPED] ...", "[LIPSYNC_FALLBACK] ...") - print them.
  plan_pieces(...)            the pure piece planner (DR-0025 2.2, Q-5). Used by build_plan.
  mouth_in_frame / split_window / boxes_hit   mouth-vs-text check (Q-6, Q-7); accepts a list of text boxes.
  full_filter(...)            FFmpeg filter lines: full-screen face clip on a scene stream (Q-8).
  split_filter(...)           split screen: face on top (y 0-864), the scene shrunk into y 864-1570 (Q-7).
  plan_goc(...) / goc_filter(...) / goc_png(...)   still circle in a corner (Q-14), the $0 fallback.
  scan_claims(segments)       CLAIM_PATTERNS check (Q-17) -> list of flagged sentences.
  presenter_dir() / cache_path(key) / piece_key(...) / clip_ok(...)   cache helpers shared with presenter_lipsync.

Log tags: [PRESENTER_SKIPPED] [PRESENTER_HIDDEN] [LIPSYNC_FALLBACK] (the last one is also printed by the lip-sync run).
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PRESENTERS_DIR = ROOT / "content" / "presenters"

W, H = 1080, 1920
SAFE_TOP, SAFE_BOTTOM, SAFE_SIDE = 240, 1570, 60           # DR-0003 (not yet in code elsewhere)
BUTTON_X, BUTTON_Y = 890, 1000                              # TikTok button column: x >= 890 from y >= 1000
HOOK_S, PIECE_S, MIN_PIECE_S, XFADE = 3.0, 1.5, 1.0, 0.3     # DR-0025 2.2
SPLIT_H = 864                                               # face box y 0-864
ILLUS_BOX = (0, SPLIT_H, W, SAFE_BOTTOM)                    # shrunk scene picture box
SPLIT_MOUTH_Y = 560                                         # where the mouth lands inside the 864 px face box
SPLIT_EYES_MIN_Y = SAFE_TOP                                 # eyes / forehead no higher than this
EYES_ABOVE_MOUTH = 1.3                                      # eyes_y ~ mouth_cy - 1.3 * mouth width (no "eyes" field yet)
TEXT_PAD = 4
GOC_SIZE_RANGE = (220, 400)
GOC_BORDER = 6
POSITIONS = ("top_left", "top_right", "mid_left", "mid_right")
VIDEO_KINDS = ("product", "topic", "travel", "exercise")
LAYOUTS = ("xen_ke", "goc")
GENDER_OF_PERSONA = {"nu_nam": "female", "nam_bac": "male"}
ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,63}$")
FILE_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")   # no "/", no "..": checked again below
DEFAULT_RES, DEFAULT_MODEL = "720p", "character-3"           # TODO(Dev-0): confirm the model id that gives 9:16


# ------------------------------------------------------------------ paths and config

def _env(env, name, default=""):
    return (env if env is not None else os.environ).get(name, default)


def ffmpeg_bin() -> str:
    found = shutil.which("ffmpeg")
    if found:
        return found
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()


def presenter_dir(env=None) -> Path:
    """PRESENTER_DIR, else VIDEO_ROOT/_nguoi_dan, else ~/Documents/tiktok_video/_nguoi_dan. Outside the repo (C-0025-4)."""
    raw = _env(env, "PRESENTER_DIR").strip()
    if raw:
        return Path(raw).expanduser()
    root = _env(env, "VIDEO_ROOT").strip() or "~/Documents/tiktok_video"
    return Path(root).expanduser() / "_nguoi_dan"


def presenters_content_dir(env=None) -> Path:
    raw = _env(env, "PRESENTER_CONTENT_DIR").strip()      # tests only
    return Path(raw) if raw else PRESENTERS_DIR


def cache_dir(env=None) -> Path:
    return presenter_dir(env) / "_cache"


def cache_path(key: str, env=None) -> Path:
    return cache_dir(env) / f"{key}.mp4"


def model_and_res(env=None) -> tuple:
    return (_env(env, "PRESENTER_LIPSYNC_MODEL").strip() or DEFAULT_MODEL,
            _env(env, "PRESENTER_LIPSYNC_RES").strip() or DEFAULT_RES)


def sha256_file(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _tag(tag: str, msg: str) -> str:
    return f"[{tag}] {msg}"


# ------------------------------------------------------------------ presenter JSON (Q-1, Q-2, 4.1)

def _box_ok(box, w=None, h=None) -> bool:
    if not (isinstance(box, (list, tuple)) and len(box) == 4 and all(isinstance(v, (int, float)) for v in box)):
        return False
    x0, y0, x1, y1 = box
    if not (0 <= x0 < x1 and 0 <= y0 < y1):
        return False
    return w is None or (x1 <= w and y1 <= h)


def validate_presenter(data, file_stem: str = "") -> str:
    """'' when the JSON follows DR-0025 4.1, else a short reason."""
    if not isinstance(data, dict):
        return "bad_json"
    pid = data.get("id")
    if not isinstance(pid, str) or not ID_RE.match(pid) or (file_stem and pid != file_stem):
        return "bad_id"
    if data.get("gender") not in ("male", "female"):
        return "bad_gender"
    at = data.get("applies_to")
    if not isinstance(at, list) or not at or any(a not in VIDEO_KINDS for a in at):
        return "bad_applies_to"
    imgs = data.get("images")
    if not isinstance(imgs, list) or not imgs:
        return "no_images"
    for im in imgs:
        if not isinstance(im, dict):
            return "bad_image"
        f = im.get("file")
        if not isinstance(f, str) or not FILE_RE.match(f) or ".." in f:
            return "bad_image_file"
        if not re.fullmatch(r"[0-9a-f]{64}", str(im.get("sha256", ""))):
            return "bad_image_sha"
        if not all(_box_ok(im.get(k)) for k in ("crop", "portrait", "mouth")):
            return "bad_image_box"
        px0, py0, px1, py1 = im["portrait"]
        mx0, my0, mx1, my1 = im["mouth"]
        if not (px0 <= mx0 and mx1 <= px1 and py0 <= my0 and my1 <= py1):
            return "mouth_outside_portrait"
        if abs((px1 - px0) * 16 - (py1 - py0) * 9) > 16:      # 9:16 within ~1 px
            return "portrait_not_9x16"
    di = data.get("default_image", 0)
    if not isinstance(di, int) or not 0 <= di < len(imgs):
        return "bad_default_image"
    size = data.get("size", 300)
    if not isinstance(size, int) or not GOC_SIZE_RANGE[0] <= size <= GOC_SIZE_RANGE[1]:
        return "bad_size"
    if data.get("shape", "circle") not in ("circle", "rounded"):
        return "bad_shape"
    pos = data.get("positions", list(POSITIONS))
    if not isinstance(pos, list) or not pos or any(p not in POSITIONS for p in pos):
        return "bad_positions"
    return ""


def load_presenter(pid, env=None) -> tuple:
    """(data, '') or (None, reason). `pid` must match ID_RE: it becomes a file name, so no path can escape."""
    if not isinstance(pid, str) or not ID_RE.match(pid):
        return None, "unknown_id"
    path = presenters_content_dir(env) / f"{pid}.json"
    if not path.is_file():
        return None, "unknown_id"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None, "bad_json"
    bad = validate_presenter(data, pid)
    return (None, bad) if bad else (data, "")


def list_presenters(applies_to: str = "", env=None) -> list:
    """Valid presenters, sorted by id (for Studio GET /presenters). Broken files are skipped silently."""
    out = []
    d = presenters_content_dir(env)
    for p in sorted(d.glob("*.json")) if d.is_dir() else []:
        data, bad = load_presenter(p.stem, env)
        if data and (not applies_to or applies_to in data["applies_to"]):
            out.append(data)
    return out


def image_path(pres: dict, index: int, env=None) -> tuple:
    """(Path, '') of the original image, or (None, reason). Reasons: image_missing, image_hash, bad_image, bad_image_box
    (crop / portrait / mouth outside the picture).
    The file must sit directly in PRESENTER_DIR/<id>/ (symlinks leaving it are refused)."""
    imgs = pres["images"]
    if not isinstance(index, int) or isinstance(index, bool) or not 0 <= index < len(imgs):
        return None, "bad_image"
    base = (presenter_dir(env) / pres["id"]).resolve()
    path = (base / imgs[index]["file"]).resolve()
    if path.parent != base:
        return None, "bad_image"
    if not path.is_file():
        return None, "image_missing"
    try:
        if sha256_file(path) != imgs[index]["sha256"]:
            return None, "image_hash"
    except OSError:
        return None, "image_missing"
    try:   # boxes must lie inside the real picture (the JSON check has no width / height), C-0025-5
        from PIL import Image
        with Image.open(path) as im:
            w, h = im.size
    except Exception:
        return None, "bad_image"
    if not all(_box_ok(imgs[index].get(k), w, h) for k in ("crop", "portrait", "mouth")):
        return None, "bad_image_box"
    return path, ""


def portrait_png(pres: dict, index: int, out: Path, env=None) -> Path:
    """Crop `portrait` from the original and write it PNG (the only picture ever sent out, C-0025-9)."""
    from PIL import Image
    src, why = image_path(pres, index, env)
    if not src:
        raise ValueError(why)
    box = tuple(int(v) for v in pres["images"][index]["portrait"])
    with Image.open(src) as im:
        if not _box_ok(box, *im.size):
            raise ValueError("bad_image_box")
        crop = im.convert("RGB").crop(box)
    out = Path(out)
    tmp = out.with_name(f"_tmp_{out.name}")
    crop.save(tmp, format="PNG")
    os.replace(tmp, out)
    return out


def goc_png(pres: dict, index: int, out: Path, size: int | None = None, env=None) -> Path:
    """RGBA still for the corner layout: square `crop` scaled to `size`, circle (or rounded square), white border."""
    from PIL import Image, ImageDraw
    src, why = image_path(pres, index, env)
    if not src:
        raise ValueError(why)
    size = int(size or pres.get("size", 300))
    box = tuple(int(v) for v in pres["images"][index]["crop"])
    with Image.open(src) as im:
        if not _box_ok(box, *im.size):
            raise ValueError("bad_image_box")
        face = im.convert("RGB").crop(box).resize((size, size), Image.LANCZOS)
    ss = 4
    mask = Image.new("L", (size * ss, size * ss), 0)
    d = ImageDraw.Draw(mask)
    if pres.get("shape", "circle") == "circle":
        d.ellipse((0, 0, size * ss - 1, size * ss - 1), fill=255)
    else:
        d.rounded_rectangle((0, 0, size * ss - 1, size * ss - 1), radius=size * ss // 6, fill=255)
    mask = mask.resize((size, size), Image.LANCZOS)
    canvas = Image.new("RGBA", (size, size), (255, 255, 255, 255))   # white = the border
    inner = Image.new("L", (size * ss, size * ss), 0)
    di = ImageDraw.Draw(inner)
    b = GOC_BORDER * ss
    if pres.get("shape", "circle") == "circle":
        di.ellipse((b, b, size * ss - 1 - b, size * ss - 1 - b), fill=255)
    else:
        di.rounded_rectangle((b, b, size * ss - 1 - b, size * ss - 1 - b), radius=size * ss // 6 - b, fill=255)
    inner = inner.resize((size, size), Image.LANCZOS)
    canvas.paste(face.convert("RGBA"), (0, 0), inner)
    canvas.putalpha(mask)
    out = Path(out)
    tmp = out.with_name(f"_tmp_{out.name}")
    canvas.save(tmp, format="PNG")
    os.replace(tmp, out)
    return out


def goc_ring_png(size: int, out: Path, shape: str = "circle") -> Path:
    """Soft bright ring drawn over the border while the voice speaks (Q-14)."""
    from PIL import Image, ImageDraw, ImageFilter
    pad = 14
    full = size + 2 * pad
    im = Image.new("RGBA", (full, full), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    rect = (pad - 3, pad - 3, pad + size + 2, pad + size + 2)
    if shape == "circle":
        d.ellipse(rect, outline=(255, 255, 255, 230), width=7)
    else:
        d.rounded_rectangle(rect, radius=size // 6, outline=(255, 255, 255, 230), width=7)
    im = im.filter(ImageFilter.GaussianBlur(3))
    out = Path(out)
    tmp = out.with_name(f"_tmp_{out.name}")
    im.save(tmp, format="PNG")
    os.replace(tmp, out)
    return out


# ------------------------------------------------------------------ voice <-> gender (Q-4)

def voice_gender(video_kind: str, script: dict, edge_voices: dict | None = None):
    """'male' | 'female' | None. product/topic/exercise: script.json voice_persona (nu_nam = female, nam_bac = male).
    travel: script.json voice compared with audiences/<code>.json voices.edge.<gender>.voice, passed as
    edge_voices={"male": "<voice name>", "female": "<voice name>"}. Never changes the voice (C-0025-2)."""
    if video_kind == "travel":
        voice = script.get("voice")
        if voice in ("male", "female"):
            return voice
        for g, name in (edge_voices or {}).items():
            if name and voice == name and g in ("male", "female"):
                return g
        return None
    return GENDER_OF_PERSONA.get(script.get("voice_persona"))


def default_setting(video_kind: str, gender, env=None):
    """script.json -> presenter for a NEW video: only when PRESENTER_AUTO=1 and exactly one presenter fits
    applies_to + gender (Q-3). None otherwise."""
    if _env(env, "PRESENTER_AUTO", "0").strip() != "1" or gender is None:
        return None
    fits = [p for p in list_presenters(video_kind, env) if p["gender"] == gender]
    if len(fits) != 1:
        return None
    return {"id": fits[0]["id"], "image": fits[0].get("default_image", 0), "layout": "xen_ke",
            "position": "auto", "on": True}


# ------------------------------------------------------------------ geometry (Q-6, Q-7)

def boxes_hit(a, b, pad: int = TEXT_PAD) -> bool:
    return not (a[2] + pad <= b[0] or b[2] + pad <= a[0] or a[3] + pad <= b[1] or b[3] + pad <= a[1])


def mouth_in_clip(img: dict) -> tuple:
    """Mouth box mapped from the original image into the 1080x1920 lip-sync clip (clip = `portrait`, scaled)."""
    px0, py0, px1, py1 = img["portrait"]
    sx, sy = W / (px1 - px0), H / (py1 - py0)
    mx0, my0, mx1, my1 = img["mouth"]
    return ((mx0 - px0) * sx, (my0 - py0) * sy, (mx1 - px0) * sx, (my1 - py0) * sy)


def split_window(img: dict):
    """y0 of the 1080x864 face window cut from the clip, or None when no window keeps the mouth inside and
    the eyes at y >= SAFE_TOP (Q-7). Deterministic: mouth centre lands at SPLIT_MOUTH_Y when it can."""
    m = mouth_in_clip(img)
    cy = (m[1] + m[3]) / 2
    y0 = max(0, min(H - SPLIT_H, int(round(cy - SPLIT_MOUTH_Y))))
    if m[1] < y0 or m[3] > y0 + SPLIT_H:
        return None
    eyes = cy - EYES_ABOVE_MOUTH * (m[2] - m[0]) - y0
    return y0 if eyes >= SPLIT_EYES_MIN_Y else None


def mouth_in_frame(img: dict, mode: str):
    """Mouth box in the OUTPUT frame: full = as in the clip; split = shifted by the window. None = impossible."""
    m = mouth_in_clip(img)
    if mode == "full":
        return m
    y0 = split_window(img)
    return None if y0 is None else (m[0], m[1] - y0, m[2], m[3] - y0)


def mouth_covered(img: dict, mode: str, boxes) -> bool:
    """True when the mouth box meets any text box (or no split window exists). `boxes` = [(x0, y0, x1, y1), ...]."""
    m = mouth_in_frame(img, mode)
    if m is None:
        return True
    return any(boxes_hit(m, tuple(b)) for b in (boxes or []))


# ------------------------------------------------------------------ piece planner (2.2, Q-5)

_EXCLUDE = {"product": {"cta", "story"}, "topic": {"outro", "cta", "story"},
            "travel": {"teaser", "outro"}, "exercise": set()}


def _allowed(video_kind: str, i: int, sc: dict) -> bool:
    k = sc.get("kind")
    if k in _EXCLUDE[video_kind]:
        return False
    if video_kind == "exercise":
        return i == 0 and k in ("ex_intro", "ex_info")
    return True


def _piece_len(base: float, duration: float) -> float:
    return round(min(base, duration - XFADE), 3)


def plan_pieces(video_kind: str, scenes: list, img: dict | None = None, text_boxes: dict | None = None,
                max_s: float | None = None, cap_ratio: float = 0.30, video_s: float | None = None) -> tuple:
    """-> (pieces, messages). pieces = [{"scene", "mode": full|split, "seconds", "role": hook|split|chapter}] in
    scene order. Hook -> split -> chapter heads spread evenly (Q-5). Total <= min(max_s, cap_ratio * video).
    A piece shorter than MIN_PIECE_S (scene too short) is dropped; one that does not fit the budget is dropped,
    except the hook which is shortened to what is left when that is >= MIN_PIECE_S. Mouth hidden under text ->
    dropped with '[LIPSYNC_FALLBACK] scene=N mouth_covered' (N is 1-based). max_s None -> PRESENTER_LIPSYNC_MAX_S or 12."""
    if video_kind not in VIDEO_KINDS:
        return [], []
    if max_s is None:
        try:
            max_s = float(os.environ.get("PRESENTER_LIPSYNC_MAX_S", "12"))
        except ValueError:
            max_s = 12.0
    video_s = sum(float(s.get("duration", 0)) for s in scenes) if video_s is None else video_s
    budget = min(float(max_s), cap_ratio * video_s)
    msgs, pieces = [], []
    boxes = text_boxes or {}
    eps = 1e-6

    def usable(i, mode, base):
        sc = scenes[i]
        length = _piece_len(base, float(sc.get("duration", 0)))
        if length < MIN_PIECE_S - eps:
            return None
        if img is not None and mouth_covered(img, mode, boxes.get(i)):
            msgs.append(_tag("LIPSYNC_FALLBACK", f"scene={i + 1} mouth_covered"))
            return None
        return length

    left = budget
    n = len(scenes)
    # hook
    if n and _allowed(video_kind, 0, scenes[0]):
        length = usable(0, "full", HOOK_S)
        if length is not None:
            length = min(length, round(left, 3))
            if length >= MIN_PIECE_S - eps:
                pieces.append({"scene": 0, "mode": "full", "seconds": length, "role": "hook"})
                left -= length
    # split (never in exercise: it would cover the movement clip)
    if video_kind != "exercise" and n > 1 and _allowed(video_kind, 1, scenes[1]):
        length = usable(1, "split", PIECE_S)
        if length is not None and length <= left + eps:
            pieces.append({"scene": 1, "mode": "split", "seconds": length, "role": "split"})
            left -= length
    # chapter heads
    if video_kind != "exercise":
        cand = []
        if video_kind == "travel":
            first_b = next((i for i, s in enumerate(scenes) if s.get("beat") == "b"), None)
            if first_b is not None and first_b != 1 and first_b > 0 and _allowed(video_kind, first_b, scenes[first_b]):
                cand = [first_b]
        else:
            cand = [i for i in range(2, n) if _allowed(video_kind, i, scenes[i])]
        usable_c = []
        for i in cand:
            length = usable(i, "full", PIECE_S)
            if length is not None:
                usable_c.append((i, length))
        chosen = []
        for k in range(1, len(usable_c) + 1):       # smallest step that fits, counting back from the last chapter
            picks = usable_c[::-1][::k]
            if sum(length for _, length in picks) <= left + eps:
                chosen = picks
                break
        for i, length in sorted(chosen):
            pieces.append({"scene": i, "mode": "full", "seconds": length, "role": "chapter"})
    pieces.sort(key=lambda p: p["scene"])
    return pieces, msgs


# ------------------------------------------------------------------ cache + keys (Q-10)

def piece_key(img: dict, audio_sha: str, s0: float, length: float, model: str, res: str) -> str:
    """sha256(sha256 original + portrait + sha256 audio bytes + s0/L in ms + model + res). Not PNG/PCM bytes:
    Pillow / ffmpeg are not pinned."""
    parts = [img["sha256"], ",".join(str(int(v)) for v in img["portrait"]), audio_sha,
             f"{int(round(s0 * 1000))}:{int(round(length * 1000))}", model, res]
    return hashlib.sha256("\n".join(parts).encode()).hexdigest()


_PROBE_CACHE: dict = {}


def probe_clip(path) -> dict | None:
    """{"frames", "fps", "w", "h"} by decoding the file once with ffmpeg (no ffprobe needed), None when unreadable."""
    path = Path(path)
    try:
        st = path.stat()
    except OSError:
        return None
    sig = (str(path), st.st_mtime_ns, st.st_size)
    if sig in _PROBE_CACHE:
        return _PROBE_CACHE[sig]
    try:
        r = subprocess.run([ffmpeg_bin(), "-nostats", "-v", "info", "-i", str(path), "-map", "0:v:0", "-f", "null",
                            "-progress", "pipe:1", "-"], capture_output=True, text=True, timeout=120)
    except (OSError, subprocess.SubprocessError):
        return None
    frames = re.findall(r"frame=\s*(\d+)", r.stdout)
    fps = re.search(r"(\d+(?:\.\d+)?) fps", r.stderr)
    size = re.search(r"Video:.*?, (\d{2,5})x(\d{2,5})", r.stderr)
    out = None
    if r.returncode == 0 and frames and fps and size and int(frames[-1]) > 0:
        out = {"frames": int(frames[-1]), "fps": float(fps.group(1)), "w": int(size.group(1)), "h": int(size.group(2))}
    _PROBE_CACHE[sig] = out
    return out


def clip_ok(path, length: float, fps: float | None = None) -> bool:
    """The file decodes and lasts at least L - 1 frame (D-37). `fps` = renderer fps (default: the clip's own)."""
    info = probe_clip(path)
    if not info:
        return False
    ref = fps or info["fps"]
    return info["frames"] / info["fps"] >= length - 1.0 / ref - 1e-6


def speech_start(seg: dict, audio: Path, total: float) -> float:
    """s0 for travel / exercise (Q-9): travel's recorded segments[i].speech_trim, else exercise._speech_bounds
    (imported, not copied). Falls back to 0.0 when neither is available. product/topic never call this (s0 = 0)."""
    trim = seg.get("speech_trim")
    if isinstance(trim, (list, tuple)) and len(trim) == 2 and isinstance(trim[0], (int, float)):
        return max(0.0, float(trim[0]))
    try:
        import exercise
        return float(exercise._speech_bounds(Path(audio), total)[0])
    except Exception:
        return 0.0


# ------------------------------------------------------------------ the plan (what the renderers consume)

class Plan:
    """Result of build_plan. Attributes: active (bool), layout ('off'|'xen_ke'|'goc'), presenter, image_index, image,
    image_file, pieces, goc, messages, wanted_layout, script_setting."""

    def __init__(self):
        self.active = False
        self.layout = "off"
        self.wanted_layout = "off"
        self.presenter = None
        self.image_index = 0
        self.image = None
        self.image_file = None
        self.pieces = []
        self.goc = []
        self.messages = []
        self.setting = None

    def missing(self) -> list:
        return [p for p in self.pieces if not p.get("clip")]

    def piece_for(self, scene: int):
        return next((p for p in self.pieces if p["scene"] == scene and p.get("clip")), None)

    def to_json(self) -> list:
        """script.json -> presenter_pieces (latest render): [{scene, mode, seconds, key}]."""
        return [{"scene": p["scene"], "mode": p["mode"], "seconds": p["seconds"], "key": p.get("key")}
                for p in self.pieces]


def build_plan(folder, script: dict, video_kind: str, scenes: list, text_boxes: dict | None = None,
               voice_gender_value=None, fps: float = 25, env=None) -> Plan:
    plan = Plan()
    setting = script.get("presenter")
    plan.setting = setting
    if not isinstance(setting, dict) or not setting.get("on"):
        return plan                                      # off: no message, renderers run exactly as before (D-11)

    def skip(reason):
        plan.messages.append(_tag("PRESENTER_SKIPPED", reason))
        return plan

    if video_kind not in VIDEO_KINDS:
        return skip("wrong_kind")
    pres, bad = load_presenter(setting.get("id"), env)
    if not pres:
        return skip(bad)
    if video_kind not in pres["applies_to"]:
        return skip("wrong_kind")
    if voice_gender_value is None:
        return skip("voice_unknown")
    if pres["gender"] != voice_gender_value:
        return skip("voice_mismatch")
    idx = setting.get("image", pres.get("default_image", 0))
    path, bad = image_path(pres, idx, env)
    if not path:
        return skip(bad)
    layout = setting.get("layout", "xen_ke")
    if layout not in LAYOUTS:
        layout = "xen_ke"
    plan.active, plan.presenter, plan.image_index = True, pres, idx
    plan.image, plan.image_file = pres["images"][idx], path
    plan.wanted_layout = layout
    plan.layout = layout
    boxes = text_boxes or {}
    if layout == "xen_ke":
        pieces, msgs = plan_pieces(video_kind, scenes, plan.image, boxes)
        plan.messages += msgs
        model, res = model_and_res(env)
        keep = []
        for p in pieces:
            sc = scenes[p["scene"]]
            audio = sc.get("audio")
            if not audio or not Path(audio).is_file():
                plan.messages.append(_tag("LIPSYNC_FALLBACK", f"scene={p['scene'] + 1} missing_audio"))
                continue
            s0 = sc.get("s0")
            if s0 is None:
                s0 = 0.0 if video_kind in ("product", "topic") else speech_start(sc, Path(audio), float(sc.get("duration", 0)))
            p["s0"] = round(float(s0), 3)
            p["audio"] = str(audio)
            p["key"] = piece_key(plan.image, sha256_file(audio), p["s0"], p["seconds"], model, res)
            cp = cache_path(p["key"], env)
            p["clip"] = str(cp) if cp.is_file() and clip_ok(cp, p["seconds"], fps) else None
            keep.append(p)
        plan.pieces = keep
        hook = next((p for p in keep if p["role"] == "hook"), None)
        if hook is None or not hook["clip"]:
            # no face clip for the hook: the whole video uses the corner still (Q-13), never a still face full screen
            plan.messages.append(_tag("LIPSYNC_FALLBACK", "layout"))
            plan.layout = "goc"
        else:
            for p in keep:
                if not p["clip"]:
                    plan.messages.append(_tag("LIPSYNC_FALLBACK", f"scene={p['scene'] + 1} missing"))
    if plan.layout == "goc":
        infos = [{"scene": i, "kind": s.get("kind"), "card": bool(s.get("card"))} for i, s in enumerate(scenes)]
        plan.goc, msgs = plan_goc(pres, infos, boxes, exclude_kinds=("cta", "story"))
        plan.messages += msgs
    return plan


# ------------------------------------------------------------------ corner layout (Q-14)

def position_box(name: str, size: int) -> tuple:
    margin = int(size * 0.01) + 2                       # room for the 1.02 breathing size
    left, right = SAFE_SIDE + margin, W - SAFE_SIDE - size - margin
    top, mid = SAFE_TOP + 20, 700
    x, y = {"top_left": (left, top), "top_right": (right, top),
            "mid_left": (left, mid), "mid_right": (right, mid)}[name]
    return (x, y, size, size)


def goc_box_ok(box: tuple, text_boxes=None) -> bool:
    """Inside the DR-0003 safe area (also at the 1.02 breathing size) and clear of every text box."""
    x, y, w, h = box
    g = w * 0.02 / 2
    x0, y0, x1, y1 = x - g, y - g, x + w + g, y + h + g
    if x0 < SAFE_SIDE or x1 > W - SAFE_SIDE or y0 < SAFE_TOP or y1 > SAFE_BOTTOM:
        return False
    if y1 > BUTTON_Y and x1 > BUTTON_X:
        return False
    return not any(boxes_hit((x0, y0, x1, y1), tuple(t)) for t in (text_boxes or []))


def plan_goc(pres: dict, scenes: list, text_boxes: dict | None = None, exclude_kinds=("cta", "story")) -> tuple:
    """-> ([{"scene", "position": name|None, "box": (x, y, size, size)|None}], messages). scenes =
    [{"scene", "kind", "card"}]. First position of pres['positions'] that is safe and clear of that scene's text.
    cta, story and text cards are skipped silently; a scene with no valid position -> '[PRESENTER_HIDDEN] scene=N'."""
    size = int(pres.get("size", 300))
    order = pres.get("positions") or list(POSITIONS)
    out, msgs = [], []
    for sc in scenes:
        if sc.get("kind") in exclude_kinds or sc.get("card"):
            continue
        tb = (text_boxes or {}).get(sc["scene"])
        for name in order:
            box = position_box(name, size)
            if goc_box_ok(box, tb):
                out.append({"scene": sc["scene"], "position": name, "box": box})
                break
        else:
            out.append({"scene": sc["scene"], "position": None, "box": None})
            msgs.append(_tag("PRESENTER_HIDDEN", f"scene={sc['scene'] + 1}"))
    return out, msgs


def _enable(spans) -> str:
    return "+".join(f"between(t,{a:.3f},{b:.3f})" for a, b in spans) or "0"


def goc_filter(base: str, still: str, out: str, placements: list, scene_spans: dict, size: int,
               ring: str | None = None, glow_spans: list | None = None, tag: str = "pg") -> list:
    """Filter lines laying the still circle on the whole-video stream `base` (labels are bare names, no brackets).
    `still` = a looped RGBA PNG input (see goc_png; feed it with `-loop 1 -framerate FPS -i`), `placements` from
    plan_goc, `scene_spans` {scene: (t0, t1)} absolute seconds. Breathing 1.00 <-> 1.02, period 4 s. Overlay
    enable windows group the scenes of one position. `ring` = optional ring PNG input shown during glow_spans."""
    groups: dict = {}
    for p in placements:
        if p["position"] and p["scene"] in scene_spans:
            groups.setdefault(p["position"], []).append((p["scene"], p["box"]))
    if not groups:
        return [f"[{base}]null[{out}]"]
    names = list(groups)
    lines = [f"[{still}]format=rgba,split={len(names)}" + "".join(f"[{tag}s{k}]" for k in range(len(names)))]
    cur = base
    for k, name in enumerate(names):
        box = groups[name][0][1]
        spans = sorted(scene_spans[s] for s, _ in groups[name])
        cx, cy = box[0] + box[2] / 2, box[1] + box[3] / 2
        lines.append(f"[{tag}s{k}]scale=w='{size}*(1.01-0.01*cos(2*PI*t/4))':h=-1:eval=frame[{tag}b{k}]")
        nxt = out if (k == len(names) - 1 and not ring) else f"{tag}o{k}"
        lines.append(f"[{cur}][{tag}b{k}]overlay=x='{cx:.1f}-w/2':y='{cy:.1f}-h/2':enable='{_enable(spans)}'"
                     f":eof_action=repeat:format=auto[{nxt}]")
        cur = nxt
    if ring and glow_spans:
        # ring is drawn for the first position only when its scene is playing: approximated by the same enable
        name = names[0]
        box = groups[name][0][1]
        cx, cy = box[0] + box[2] / 2, box[1] + box[3] / 2
        scene_win = sorted(scene_spans[s] for s, _ in groups[name])
        lines.append(f"[{cur}][{ring}]overlay=x='{cx:.1f}-w/2':y='{cy:.1f}-h/2':enable='({_enable(glow_spans)})"
                     f"*({_enable(scene_win)})':eof_action=repeat:format=auto[{out}]")
    elif ring:
        lines.append(f"[{cur}]null[{out}]")
    return lines


# ------------------------------------------------------------------ full / split filters (Q-7, Q-8)

def _clip_chain(clip: str, tag: str, fps: float, seconds: float) -> str:
    frames = max(1, int(round(seconds * fps)))
    return (f"[{clip}]fps={fps:g},scale={W}:{H}:flags=lanczos,setsar=1,trim=end_frame={frames},"
            f"setpts=PTS-STARTPTS[{tag}f]")


def full_filter(clip: str, base: str, out: str, seconds: float, fps: float = 25, tag: str = "pf") -> list:
    """Face clip full screen on `base` for the first `seconds` (speed 1.0, fps converted to the renderer's, eof pass,
    clip audio is simply never mapped). `base` is the scene stream starting at t = 0; text is drawn AFTER this
    (C-0016-1). `clip` / `base` / `out` are bare labels of the filter graph."""
    return [_clip_chain(clip, tag, fps, seconds),
            f"[{base}][{tag}f]overlay=0:0:enable='lt(t,{seconds:.3f})':eof_action=pass:format=auto[{out}]"]


def split_filter(clip: str, base: str, out: str, seconds: float, y0: int, fps: float = 25, tag: str = "ps") -> list:
    """Split screen for the first `seconds`: face = window [y0, y0+864) of the 1080x1920 clip on top, the scene
    shrunk (aspect kept, blurred backdrop) into y 864-1570. Same clip, same job (Q-7)."""
    ill_h = ILLUS_BOX[3] - ILLUS_BOX[1]
    return [
        _clip_chain(clip, tag, fps, seconds),
        f"[{tag}f]crop={W}:{SPLIT_H}:0:{int(y0)}[{tag}face]",
        f"[{base}]split=3[{tag}a][{tag}b][{tag}c]",
        f"[{tag}b]scale={W // 10}:{H // 10},scale={W}:{H},eq=brightness=-0.08[{tag}bg]",
        f"[{tag}c]scale=-2:{ill_h}[{tag}ill]",
        f"[{tag}bg][{tag}ill]overlay=x=(W-w)/2:y={ILLUS_BOX[1]}[{tag}mix]",
        f"[{tag}mix][{tag}face]overlay=0:0[{tag}sp]",
        f"[{tag}a][{tag}sp]overlay=0:0:enable='lt(t,{seconds:.3f})':eof_action=pass:format=auto[{out}]",
    ]


def piece_filter(piece: dict, plan: Plan, clip: str, base: str, out: str, fps: float = 25, tag: str | None = None) -> list:
    """full_filter or split_filter for one plan piece (needs piece['clip'] to exist)."""
    tag = tag or f"p{piece['scene']}"
    if piece["mode"] == "split":
        return split_filter(clip, base, out, piece["seconds"], split_window(plan.image) or 0, fps, tag)
    return full_filter(clip, base, out, piece["seconds"], fps, tag)


# ------------------------------------------------------------------ claims (Q-17, C-0025-1)

_VN_SUBJ = r"(?:tôi|mình|em|tui)"
_VN_PRED = r"(?:đã|từng|hay|rất|cực|vẫn|đang|khuyên|thích|mê|xài|dùng|thấy|bị)"
_VN_ADV = r"(?:(?:cũng|đều|luôn|chưa|không|thật|thực sự)\s+)?"
_EN_SUBJ = r"(?:i|i'm|i've|i'd|my)"
_EN_PRED = r"(?:tried|use|used|love|like|recommend|visited|been|went|felt)"
_EN_ADV = r"(?:(?:also|really|always|just|definitely|highly|personally|totally|truly|have|had|did|would)\s+)?"
CLAIM_PATTERNS = [
    re.compile(rf"(?<!\w)({_VN_SUBJ})\s+{_VN_ADV}({_VN_PRED})(?!\w)"),
    re.compile(rf"(?<![\w'])({_EN_SUBJ})\s+{_EN_ADV}({_EN_PRED})(?!\w)"),
]
# "mình" after a noun naming the listener's own things ("cơ thể mình", "nhà mình") is not a claim
CLAIM_EXCEPT_BEFORE = ("cơ thể", "nhà", "da", "tóc", "người", "sức khỏe", "sức khoẻ", "bụng", "gia đình", "bản thân",
                       "cả nhà", "lưng", "mắt", "miệng", "răng", "cổ", "tay", "chân", "dạ dày", "giấc ngủ")


def _norm(text: str) -> str:
    t = unicodedata.normalize("NFC", str(text or "")).lower().replace("’", "'").replace("‘", "'")
    t = re.sub(r"[^\w'\s]", " ", t)
    return re.sub(r"\s+", " ", t).strip()


def find_claims(sentence: str) -> list:
    """Matched snippets of one sentence (lowercase, punctuation stripped). [] = fine."""
    t = _norm(sentence)
    out = []
    for pat in CLAIM_PATTERNS:
        for m in pat.finditer(t):
            if m.group(1) == "mình":
                before = t[:m.start()].rstrip()
                if any(before == e or before.endswith(" " + e) for e in CLAIM_EXCEPT_BEFORE):
                    continue
            out.append(m.group(0))
    return out


def scan_claims(segments: list) -> list:
    """Flag first-person experience / recommendation claims in the spoken lines (audio_line, else line).
    -> [{"scene": i, "sid": ..., "match": "...", "sentence": "..."}] to store in script.json -> presenter_claims."""
    found = []
    for i, seg in enumerate(segments or []):
        seen = set()
        for field in ("audio_line", "line"):
            text = seg.get(field) or ""
            for sent in re.split(r"(?<=[.!?…])\s+|\n+", str(text)):
                for m in find_claims(sent):
                    if (m, sent) not in seen:
                        seen.add((m, sent))
                        found.append({"scene": i, "sid": seg.get("sid"), "match": m, "sentence": sent.strip()[:160]})
    return found


def report_claims(segments: list, out=print) -> list:
    """scan_claims + one '[PRESENTER_CLAIM] scene=N "match": sentence' log line each (shared by the 3 renderers)."""
    claims = scan_claims(segments)
    for c in claims:
        out(f"[PRESENTER_CLAIM] scene={c['scene'] + 1} \"{c['match']}\": {c['sentence']}")
    return claims


def has_presenter(script: dict) -> bool:
    """True when the LAST render put the presenter in video.mp4 (xen_ke or goc): the one key all renderers write."""
    return (isinstance(script.get("presenter"), dict) and bool(script["presenter"].get("on"))
            and script.get("presenter_layout") in ("xen_ke", "goc"))


def post_line(script: dict) -> str:
    """DR-0025 Q-16: the post.txt checklist line (with the character's name) when has_presenter(script), else ''."""
    if not has_presenter(script):
        return ""
    try:
        pres, _ = load_presenter(script["presenter"].get("id"))
        name = (pres or {}).get("name") or script["presenter"].get("id")
    except Exception:
        name = script["presenter"].get("id")
    return f"[ ] Video có người dẫn do AI tạo ({name}): BẮT BUỘC bật nhãn 'Nội dung do AI tạo' (Cài đặt khác)\n"


# ------------------------------------------------------------------ helpers for the lip-sync run

def speech_windows(audio: Path, noise_db: int = -35, min_silence: float = 0.15) -> list:
    """[(t0, t1)] where the voice is audible in `audio` (for the corner glow). [] when ffmpeg fails."""
    try:
        r = subprocess.run([ffmpeg_bin(), "-i", str(audio), "-af", f"silencedetect=noise={noise_db}dB:d={min_silence}",
                            "-f", "null", "-"], capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.SubprocessError):
        return []
    starts = [float(x) for x in re.findall(r"silence_start: (-?[\d.]+)", r.stderr)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", r.stderr)]
    m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", r.stderr)
    total = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3)) if m else 0.0
    spans, cur = [], 0.0
    for k, s in enumerate(starts):
        if s - cur > 0.05:
            spans.append((cur, s))
        cur = ends[k] if k < len(ends) else total
    if total - cur > 0.05:
        spans.append((cur, total))
    return spans
