"""
Motion renderer for product and topic videos (DR-0016). Imports nothing from demo.py: the caller
draws the stills and text layers with Pillow, this module turns them into video with FFmpeg.

  1. one _scene_{i}.mp4 per scene (no text, no audio): camera moves on the still, or the scene's clip
  2. join with xfade, then burn the static text layers on the joined timeline, mix voice + whoosh

Every scene lasts a whole number of frames taken from the decoded audio, and picture, text and voice
all use that same number, so they cannot drift apart.

scene = {
  "frames": int,                 # scene_frames(...)
  "audio": Path, "group": str,   # group: "story" | "body" | "cta"
  "base": RGB 1080x1920,         # full-frame still, or the blurred background behind "fg"
  "fg": None | (RGB image, (x0, y0, x1, y1), corner radius),   # stays inside the box in every frame
  "has_text": bool,              # picture carries its own text: gentle zoom only, no pan
  "clip": Path | None, "fill_from_clip": bool,   # no own still: fill a short clip with its last frame
  "static": RGBA 1080x1920 (optional),           # text shown for the whole scene
  "layers": [(RGBA 1080x1920, frames), ...],     # shown one after another (captions)
}
"""
import math
import os
import re
import subprocess
from array import array
from pathlib import Path

W, H, FPS = 1080, 1920, 25
RATE = 44100
SPF = RATE // FPS                 # audio samples per video frame
SHOT_MAX_F = 87                   # a camera shot lasts at most 3.5 s
HOOK_F, HOOK_MIN_SCENE_F = 37, 75  # first scene of 3 s or more: first shot changes at ~1.5 s
OVERLAP_F = 5                     # 0.2 s picture overlap between two shots
XFADE = 0.3                       # picture cross-fade between scenes (voice is never overlapped)
MAX_SLOWDOWN = 1.6                # a clip shorter than its scene plays at most this much slower
MIN_CLIP_S = 0.5
FG_ZOOM, FG_ZOOM_TEXT = 1.18, 1.05   # largest zoom of a boxed picture (it still fits the box then)
WHOOSH_S = 0.2                    # shorter than demo.GAP
SCENE_TIMEOUT_S, JOIN_TIMEOUT_S = 600, 900
GEMINI_MARK = "delogo=x=566:y=1122:w=88:h=122"   # sparkle of 720x1280 Gemini clips (see exercise.py)
TMP_VIDEO = "_video.tmp.mp4"

# name -> picture zoom from/to, x from/to, y from/to (share of the free travel), boxed zoom from/to
SHOTS = {
    "wide-in":     (1.00, 1.04, .5, .5, .5, .5, 1.00, 1.05),
    "wide-out":    (1.04, 1.00, .5, .5, .5, .5, 1.05, 1.00),
    "close-left":  (1.15, 1.15, 1, 0, .5, .5, 1.18, 1.16),
    "close-right": (1.15, 1.15, 0, 1, .5, .5, 1.18, 1.16),
    "close-up":    (1.15, 1.15, .5, .5, 1, 0, 1.16, 1.18),
    # opening scene with a boxed picture: first as large as the box allows, then clearly smaller
    "hook-big":    (1.15, 1.12, .5, .5, .5, .5, 1.18, 1.15),
    "hook-wide":   (1.00, 1.04, .5, .5, .5, .5, 1.00, 1.04),
    # pictures with their own text: in and out meet at the same frame, so there is no visible cut
    "soft-in":     (1.00, 1.05, .5, .5, .5, .5, 1.00, 1.05),
    "soft-out":    (1.05, 1.00, .5, .5, .5, .5, 1.05, 1.00),
}


class ClipError(RuntimeError):
    """The scene's clip cannot be used; the scene is rendered from its picture instead."""


def run(cmd: list, timeout: int) -> subprocess.CompletedProcess:
    """One FFmpeg call with a time limit; raises RuntimeError on failure or timeout."""
    try:
        res = subprocess.run(cmd, capture_output=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        raise RuntimeError(f"FFmpeg did not finish in {timeout} s") from None
    if res.returncode != 0:
        err = res.stderr.decode(errors="replace")[-3000:]
        print(f"❌ FFmpeg stderr:\n{err}")
        raise RuntimeError(f"FFmpeg failed with exit code {res.returncode}")
    return res


def decode_audio(ffmpeg: str, path: Path) -> array:
    """Mono 44.1 kHz samples as FFmpeg decodes them (mutagen reports 0.05-0.07 s more per mp3)."""
    pcm = run([ffmpeg, "-v", "error", "-i", str(path), "-vn", "-f", "s16le", "-ac", "1", "-ar", str(RATE), "-"],
              SCENE_TIMEOUT_S).stdout
    return array("h", pcm)


def scene_frames(samples: int, hold_s: float) -> int:
    """Scene length in whole frames: decoded voice plus the silence after it."""
    return max(round((samples / RATE + hold_s) * FPS), 1)


def audio_filter(index: int, label: str, samples: int, frames: int) -> str:
    """Voice of one scene, padded / cut to exactly the scene's length. 15/30 ms fades stop clicks."""
    fade_out_at = max(samples / RATE - 0.03, 0)
    return (f"[{index}:a]aresample={RATE},aformat=channel_layouts=mono,"
            f"afade=t=in:st=0:d=0.015,afade=t=out:st={fade_out_at:.3f}:d=0.03,"
            f"apad=whole_len={frames * SPF},atrim=end_sample={frames * SPF}[{label}]")


def split_frames(frames: int, weights: list) -> list:
    """Share `frames` between caption chunks in proportion to their weights (characters)."""
    total, acc, edges = sum(weights), 0, [0]
    for w in weights:
        acc += w
        edges.append(round(frames * acc / total))
    return [b - a for a, b in zip(edges, edges[1:])]


def plan_shots(frames: int, first: bool = False) -> list:
    """Shot lengths in frames: each at most SHOT_MAX_F; the opening scene changes early (hook)."""
    if first and frames >= HOOK_MIN_SCENE_F:
        return [HOOK_F] + plan_shots(frames - HOOK_F)
    n = max(math.ceil(frames / SHOT_MAX_F), 1)
    edges = [round(k * frames / n) for k in range(n + 1)]
    return [b - a for a, b in zip(edges, edges[1:])]


def shot_names(scene: int, count: int, has_text: bool = False, hook: bool = False) -> list:
    """Deterministic: a re-render gives the same moves. Wide and close shots alternate, so the first
    frame of a shot is clearly different from the last frame of the one before."""
    if has_text:
        return [("soft-in", "soft-out")[k % 2] for k in range(count)]
    if hook:   # then continue with a close shot, as after any wide one
        return (["hook-big", "hook-wide"] + shot_names(0, count)[1:])[:count]
    out = []
    for k in range(count):
        group = ("wide-in", "wide-out") if (scene + k) % 2 == 0 else ("close-left", "close-right", "close-up")
        out.append(group[(scene + k // 2) % len(group)])
    return out


def _lerp(a: float, b: float, n: int) -> str:
    return f"({a}+({b - a:.4f})*on/{max(n - 1, 1)})"


def _fg_canvas(img, box: tuple, radius: int, zmax: float):
    """Transparent box-sized layer with the picture small enough to stay whole at zoom `zmax`."""
    from PIL import Image, ImageDraw
    bw, bh = box[2] - box[0], box[3] - box[1]
    scale = min((bw / zmax - 4) / img.width, (bh / zmax - 4) / img.height)
    im = img.resize((max(int(img.width * scale), 1), max(int(img.height * scale), 1)))
    mask = Image.new("L", im.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, im.width, im.height], radius=radius, fill=255)
    canvas = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    canvas.paste(im.convert("RGBA"), ((bw - im.width) // 2, (bh - im.height) // 2), mask)
    return canvas


def _still_files(scene: dict, stem: Path) -> tuple:
    """Write the scene's still (and boxed picture) once; returns (base_png, (fg_png, box) or None)."""
    base = Path(f"{stem}_base.png")
    scene["base"].save(base)
    if not scene.get("fg"):
        return base, None
    img, box, radius = scene["fg"]
    fg = Path(f"{stem}_fg.png")
    _fg_canvas(img, box, radius, FG_ZOOM_TEXT if scene.get("has_text") else FG_ZOOM).save(fg)
    return base, (fg, box)


def _shots_graph(base: Path, fg, lengths: list, names: list, first_input: int) -> tuple:
    """(input args, filters, output label) for the camera shots of one still; output is sum(lengths) frames."""
    inputs, filters, k = [], [], first_input
    for j, (length, name) in enumerate(zip(lengths, names)):
        n = length + (OVERLAP_F if j < len(lengths) - 1 else 0)
        z0, z1, x0, x1, y0, y1, f0, f1 = SHOTS[name]
        inputs += ["-i", str(base)]
        filters.append(
            f"[{k}:v]scale={W * 2}:{H * 2},format=yuv444p,"
            f"zoompan=z='{_lerp(z0, z1, n)}':x='(iw-iw/zoom)*{_lerp(x0, x1, n)}':"
            f"y='(ih-ih/zoom)*{_lerp(y0, y1, n)}':d={n + 1}:s={W}x{H}:fps={FPS}[bg{j}]")   # +1: fps drops the last
        k += 1
        last = f"bg{j}"
        if fg:
            png, (bx0, by0, bx1, by1) = fg
            bw, bh = bx1 - bx0, by1 - by0
            inputs += ["-i", str(png)]
            filters.append(
                f"[{k}:v]scale={bw * 2}:{bh * 2},format=yuva444p,"
                f"zoompan=z='{_lerp(f0, f1, n)}':x='(iw-iw/zoom)/2':y='(ih-ih/zoom)/2':d={n + 1}:s={bw}x{bh}:fps={FPS}[fg{j}]")
            k += 1
            filters.append(f"[{last}][fg{j}]overlay={bx0}:{by0}[boxed{j}]")
            last = f"boxed{j}"
        filters.append(f"[{last}]format=yuv420p,setsar=1,settb=AVTB,fps={FPS}[s{j}]")
    prev, offset = "s0", 0
    for j in range(1, len(lengths)):
        offset += lengths[j - 1]
        filters.append(f"[{prev}][s{j}]xfade=transition=fade:duration={OVERLAP_F / FPS}:offset={offset / FPS}[m{j}]")
        prev = f"m{j}"
    return inputs, filters, prev


def _encode_scene(ffmpeg: str, inputs: list, filters: list, label: str, frames: int, out: Path) -> None:
    run([ffmpeg, "-y", "-v", "error", *inputs, "-filter_complex", ";".join(filters), "-map", f"[{label}]",
         "-frames:v", str(frames), "-r", str(FPS), "-an", "-map_metadata", "-1", "-map_chapters", "-1",  "-c:v", "libx264", "-preset", "veryfast", "-crf", "16",
         "-pix_fmt", "yuv420p", str(out)], SCENE_TIMEOUT_S)


def probe_clip(ffmpeg: str, path: Path) -> tuple:
    """(seconds, use_delogo) of a clip: one frame of its first video stream is decoded, the length comes
    from the container (a cut-off file is caught later by counting the encoded frames). A garbage or
    audio-only file fails here (exercise._clip_info would accept both)."""
    try:
        res = subprocess.run([ffmpeg, "-hide_banner", "-nostats", "-i", str(path), "-map", "0:v:0", "-frames:v", "1",
                              "-f", "null", "-progress", "pipe:1", "-"], capture_output=True, text=True,
                             errors="replace", timeout=60)
    except subprocess.TimeoutExpired:
        raise ClipError("reading the clip timed out") from None
    info = res.stderr.split("Output #0")[0]
    length = re.search(r"Duration: (\d+):(\d+):([\d.]+)", info)
    if res.returncode != 0 or not length or not re.search(r"^frame=\s*[1-9]", res.stdout, re.M):
        raise ClipError("not a readable video file")
    secs = int(length[1]) * 3600 + int(length[2]) * 60 + float(length[3])
    if secs < MIN_CLIP_S:
        raise ClipError(f"clip is only {secs:.2f} s long")
    size = re.search(r"Video:.*?, (\d{2,5})x(\d{2,5})", info)
    rotated = re.search(r"rotation of -?(?!0\.0)\d|rotate\s*:\s*[1-9]", info)
    return secs, bool(size) and size.groups() == ("720", "1280") and not rotated


def _clip_scene(ffmpeg: str, scene: dict, i: int, frames: int, stem: Path, out: Path) -> str:
    """Clip fills the frame (display orientation, sound dropped). Too short: slowed up to 1.6x, then
    camera shots on the scene's picture, or on the clip's last frame when it has no picture."""
    secs, mark = probe_clip(ffmpeg, scene["clip"])
    slow = min(max(frames / FPS / secs, 1.0), MAX_SLOWDOWN)
    part = Path(f"{stem}_clip.mp4")
    mark = mark and not scene.get("own")   # C-0029-7: own clips are never delogo'd
    chain = ((GEMINI_MARK + ",") if mark else "") + (
        f"scale='trunc(iw*sar/2)*2':ih,setsar=1,scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},"
        f"setpts=(PTS-STARTPTS)*{slow:.4f},fps={FPS},format=yuv420p,settb=AVTB")
    _encode_scene(ffmpeg, ["-i", str(scene["clip"])], [f"[0:v:0]{chain}[v]"], "v", frames, part)
    got = int(re.findall(r"frame=(\d+)", run(
        [ffmpeg, "-v", "error", "-nostats", "-i", str(part), "-f", "null", "-progress", "pipe:1", "-"],
        SCENE_TIMEOUT_S).stdout.decode())[-1])
    note = f"clip {secs:.1f}s" + (f" x{slow:.2f} slower" if slow > 1.01 else "") + (", delogo" if mark else "")
    if got >= frames:
        os.replace(part, out)
        return note
    if got <= OVERLAP_F:
        raise ClipError("clip has too few frames")
    if scene.get("fill_from_clip"):
        last = Path(f"{stem}_base.png")
        run([ffmpeg, "-y", "-v", "error", "-sseof", "-0.2", "-i", str(part), "-update", "1", str(last)],
            SCENE_TIMEOUT_S)
        base, fg = last, None
    else:
        base, fg = _still_files(scene, stem)
    lengths = plan_shots(frames - got + OVERLAP_F)
    names = shot_names(i, len(lengths), scene.get("has_text"))
    inputs, filters, label = _shots_graph(base, fg, lengths, names, 1)
    filters.append(f"[0:v]settb=AVTB,fps={FPS},setsar=1[clip]")
    filters.append(f"[clip][{label}]xfade=transition=fade:duration={OVERLAP_F / FPS}:"
                   f"offset={(got - OVERLAP_F) / FPS}[v]")
    _encode_scene(ffmpeg, ["-i", str(part), *inputs], filters, "v", frames, out)
    return note + f" + {(frames - got) / FPS:.1f}s on {'its last frame' if scene.get('fill_from_clip') else 'picture'}"


def _render_scene(ffmpeg: str, scene: dict, i: int, frames: int, out_dir: Path) -> tuple:
    """Write _scene_{i}.mp4 (`frames` frames, scene length plus the cross-fade tail).
    Returns (log text, clip warning or None)."""
    stem, out, warning = out_dir / f"_scene_{i}", out_dir / f"_scene_{i}.mp4", None
    if scene.get("clip"):
        try:
            return _clip_scene(ffmpeg, scene, i, frames, stem, out), None
        except Exception as e:   # any clip problem: the video is still built, from the picture
            warning = str(e)
            print(f"[CLIP_SKIPPED] scene {i + 1}: {warning}")
    # shots are planned on the scene's own length; the cross-fade tail extends the last one
    lengths = plan_shots(scene["frames"], first=i == 0)
    names = shot_names(i, len(lengths), scene.get("has_text"), hook=i == 0 and bool(scene.get("fg")))
    shown =[round(n / FPS, 2) for n in lengths]
    lengths[-1] += frames - scene["frames"]
    base, fg = _still_files(scene, stem)
    inputs, filters, label = _shots_graph(base, fg, lengths, names, 0)
    _encode_scene(ffmpeg, inputs, filters, label, frames, out)
    return f"{len(lengths)} shot(s) {list(zip(names, shown))}", warning


def _lead_silence(samples: array) -> float:
    """Seconds before the voice starts (first 10 ms window above -45 dB)."""
    win = RATE // 100
    limit = (32768 * 10 ** (-45 / 20)) ** 2
    for k in range(len(samples) // win):
        if sum(x * x for x in samples[k * win:(k + 1) * win]) / win > limit:
            return k / 100
    return 0.0


def whoosh_times(scenes: list, leads: list) -> list:
    """Start time of each whoosh: only where the scene group changes; it ends before the next voice."""
    out, t = [], 0.0
    for i in range(1, len(scenes)):
        t += scenes[i - 1]["frames"] / FPS
        if scenes[i]["group"] != scenes[i - 1]["group"]:
            out.append(round(max(t + min(leads[i], 0.15) - 0.01 - WHOOSH_S, 0), 3))
    return out


def text_boxes(scenes: list) -> dict:
    """{scene index: [(x0, y0, x1, y1), ...]}: bounding box of every text layer of each scene (static text and each
    caption chunk), in the 1080x1920 frame. The presenter planner checks the mouth against these (DR-0025 Q-6)."""
    out = {}
    for i, scene in enumerate(scenes):
        layers = ([scene["static"]] if scene.get("static") else []) + [layer for layer, _ in scene.get("layers", [])]
        boxes = [b for b in (layer.getbbox() for layer in layers) if b]
        if boxes:
            out[i] = boxes
    return out


def _goc_inputs_and_filters(presenter, scenes: list, out_dir: Path, prev: str, k: int) -> tuple:
    """Corner still (the $0 layout): (extra input args, filter lines, output label, next input index)."""
    import presenter as P
    placements = [p for p in presenter.goc if p.get("position")]
    if not placements:
        return [], [], prev, k
    pres = presenter.presenter
    size = int(pres.get("size", 300))
    shape = pres.get("shape", "circle")
    total = sum(s["frames"] for s in scenes) / FPS + 0.5
    still = P.goc_png(pres, presenter.image_index, out_dir / "_scene_goc.png", size)
    ring = P.goc_ring_png(size, out_dir / "_scene_goc_ring.png", shape)
    spans, glow, t = {}, [], 0.0
    placed = {p["scene"] for p in placements}
    for i, scene in enumerate(scenes):
        end = t + scene["frames"] / FPS
        spans[i] = (t, end)
        if i in placed:
            for a, b in P.speech_windows(scene["audio"]):
                a2, b2 = t + a, min(t + b, end)
                if b2 - a2 > 0.05:
                    glow.append((round(a2, 3), round(b2, 3)))
        t = end
    inputs = ["-loop", "1", "-framerate", str(FPS), "-t", f"{total:.3f}", "-i", str(still),
              "-loop", "1", "-framerate", str(FPS), "-t", f"{total:.3f}", "-i", str(ring)]
    lines = P.goc_filter(prev, f"{k}:v", "goc", placements, spans, size, ring=f"{k + 1}:v", glow_spans=glow)
    return inputs, lines, "goc", k + 2


def render(ffmpeg: str, scenes: list, output_path: str, sfx: bool = True, presenter=None) -> list:
    """Build output_path. The old file is replaced only when everything worked.
    Returns the clip warning (or None) of each scene.
    presenter (DR-0025): a presenter.Plan. xen_ke: face clips are laid on the scene streams inside the join command,
    before the text layers; goc: a corner still after the text. None / inactive / layout off: exactly the old command."""
    out_dir, n = Path(output_path).parent, len(scenes)
    pieces = {}
    if presenter is not None and presenter.active and presenter.layout == "xen_ke":
        pieces = {i: p for i in range(n) if (p := presenter.piece_for(i))}

    def clean() -> None:
        for p in list(out_dir.glob("_scene_*")) + [out_dir / TMP_VIDEO]:
            p.unlink(missing_ok=True)

    clean()
    try:
        voices = [decode_audio(ffmpeg, s["audio"]) for s in scenes]
        # cross-fade after scene i, never longer than half of either neighbour
        fades = [min(XFADE, scenes[i]["frames"] / FPS / 2, scenes[i + 1]["frames"] / FPS / 2) for i in range(n - 1)]
        warnings = []
        for i, scene in enumerate(scenes):
            tail = math.ceil(fades[i] * FPS - 1e-6) if i < n - 1 else 0
            note, warning = _render_scene(ffmpeg, scene, i, scene["frames"] + tail, out_dir)
            warnings.append(warning)
            print(f"   Scene {i + 1}: {scene['frames'] / FPS:.2f}s, {note}")

        if pieces:
            import presenter as P
        inputs, filters = [], []
        for i in range(n):
            inputs += ["-i", str(out_dir / f"_scene_{i}.mp4")]
        clip_at = {}
        for i in sorted(pieces):   # face clips: one extra input each, after the scene inputs
            clip_at[i] = n + len(clip_at)
            inputs += ["-i", str(pieces[i]["clip"])]
        for i in range(n):
            if i not in pieces:
                filters.append(f"[{i}:v]settb=AVTB,fps={FPS},format=yuv420p,setsar=1[v{i}]")
                continue
            filters.append(f"[{i}:v]settb=AVTB,fps={FPS},format=yuv420p,setsar=1[v{i}b]")
            filters += P.piece_filter(pieces[i], presenter, f"{clip_at[i]}:v", f"v{i}b", f"v{i}c", FPS, f"p{i}")
            filters.append(f"[v{i}c]settb=AVTB,fps={FPS},format=yuv420p,setsar=1[v{i}]")
        prev, start = "v0", 0
        for i in range(1, n):
            start += scenes[i - 1]["frames"]
            filters.append(f"[{prev}][v{i}]xfade=transition=fade:duration={fades[i - 1]:.3f}:"
                           f"offset={start / FPS:.3f}[x{i}]")
            prev = f"x{i}"
        k, start, t = n + len(clip_at), 0, 0
        for scene in scenes:   # text is burnt after the join: it never moves or cross-fades (C-0016-1)
            shown = [(scene["static"], start, scene["frames"])] if scene.get("static") else []
            at = start
            for layer, length in scene["layers"]:
                shown.append((layer, at, length))
                at += length
            for layer, first, length in shown:
                box = layer.getbbox()
                if length <= 0 or not box:
                    continue
                # only the text box is fed to FFmpeg (less RAM); even edges keep yuv420 chroma aligned
                x0, y0, x1, y1 = box[0] & ~1, box[1] & ~1, box[2] + (box[2] & 1), box[3] + (box[3] & 1)
                png = out_dir / f"_scene_text_{t}.png"
                layer.crop((x0, y0, x1, y1)).save(png)
                inputs += ["-i", str(png)]
                filters.append(f"[{prev}][{k}:v]overlay={x0}:{y0}:enable='gte(n,{first})*lt(n,{first + length})'[t{t}]")
                prev, k, t = f"t{t}", k + 1, t + 1
            start += scene["frames"]
        if presenter is not None and presenter.active and presenter.layout == "goc":
            extra, lines, prev, k = _goc_inputs_and_filters(presenter, scenes, out_dir, prev, k)
            inputs += extra
            filters += lines
        filters.append(f"[{prev}]format=yuv420p[vout]")
        for i, scene in enumerate(scenes):
            inputs += ["-i", str(scene["audio"])]
            filters.append(audio_filter(k + i, f"a{i}", len(voices[i]), scene["frames"]))
        filters.append("".join(f"[a{i}]" for i in range(n)) + f"concat=n={n}:v=0:a=1[voice]")
        times = whoosh_times(scenes, [_lead_silence(v) for v in voices]) if sfx else []
        for j, at in enumerate(times):   # synthesised in FFmpeg, no audio file to license (C-0016-5)
            filters.append(f"anoisesrc=d={WHOOSH_S}:c=pink:r={RATE}:a=0.5:seed={j + 1},"
                           f"bandpass=f=1800:width_type=o:w=2,afade=t=in:st=0:d=0.09,"
                           f"afade=t=out:st=0.09:d=0.11,volume=0.6,adelay={round(at * 1000)}:all=1,"
                           f"aformat=channel_layouts=mono[w{j}]")
        if times:
            filters.append("[voice]" + "".join(f"[w{j}]" for j in range(len(times)))
                           + f"amix=inputs={len(times) + 1}:duration=first:normalize=0[aout]")
            print(f"   Whoosh at {times} s")
        else:
            filters.append("[voice]anull[aout]")
        tmp = out_dir / TMP_VIDEO
        run([ffmpeg, "-y", "-v", "error", *inputs, "-filter_complex", ";".join(filters),
             "-map", "[vout]", "-map", "[aout]", "-map_metadata", "-1", "-map_chapters", "-1", "-c:v", "libx264", "-preset", "medium", "-crf", "20",
             "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", str(tmp)],
            JOIN_TIMEOUT_S)
        os.replace(tmp, output_path)
        return warnings
    finally:
        clean()
