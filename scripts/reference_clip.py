"""
Measure how a reference TikTok clip is edited (skill clip-mau): shot cuts, shot lengths, hook frames,
loudness over time and a timed transcript. The numbers are machine signals; the agent still looks at
the frames to read on-screen text, transitions and camera moves.

  PY=$(git rev-parse --path-format=absolute --git-common-dir)/../.venv/bin/python
  $PY scripts/reference_clip.py ~/Downloads/mau.mp4
  $PY scripts/reference_clip.py https://vt.tiktok.com/XXXX/      # needs yt-dlp on PATH (home machine)
  # --name <slug> (output folder name), --threshold 0.3 (scene-cut sensitivity), --no-transcript,
  # --language vi|en (Whisper language, default: auto)

Writes storage/reference-clips/<name>/ (gitignored, never uploaded to Drive):
  source.mp4                 only when downloaded from a URL
  shots.json                 [{n, start, end, dur}] from FFmpeg scene detection
  shot_NN.jpg                middle frame of each shot (360 px wide)
  hook_0.0.jpg ... hook_3.0.jpg   one frame every 0.5 s in the first 3 s
  contact_sheet.jpg          every shot frame on one sheet, with time stamps
  grid_1s.jpg                one frame per second (first 90 s): catches changes inside one layout
                             (motion-graphics clips where title/picture change without a real cut)
  loudness.json              RMS dB per 0.5 s window
  transcript.json            Whisper segments [{start, end, text}] (1 Groq call), unless --no-transcript
  summary.json               the numbers the skill fills into the edit profile

The reference clip is only studied for structure. Its pictures, music and words are never reused.
"""
import argparse
import json
import math
import re
import shutil
import statistics
import subprocess
import sys
import urllib.error
import urllib.request
from array import array
from pathlib import Path

CODE_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))

OUT_ROOT = CODE_ROOT / "storage" / "reference-clips"
WIN_S = 0.5                 # loudness window
HOOK_S = 3.0                # the hook window a TikTok viewer decides in
FRAME_W = 360
SHEET_COLS = 6
WHISPER_URL = "https://api.groq.com/openai/v1/audio/transcriptions"
WHISPER_MODEL = "whisper-large-v3"


def ffmpeg_bin() -> str:
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError:
        found = shutil.which("ffmpeg")
        if not found:
            sys.exit("ffmpeg not found: install requirements-demo.txt (imageio-ffmpeg)")
        return found


def slugify(text: str) -> str:
    text = re.sub(r"[^A-Za-z0-9]+", "-", text).strip("-").lower()
    return text[:40] or "clip"


def download(url: str, out: Path) -> Path:
    ytdlp = shutil.which("yt-dlp")
    if not ytdlp:
        sys.exit("yt-dlp is not installed. Install it (brew install yt-dlp) or save the clip as .mp4 "
                 "from the TikTok app and pass the file path.")
    target = out / "source.mp4"
    cmd = [ytdlp, "-f", "mp4/best", "--no-playlist", "-o", str(target), url]
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
    if res.returncode != 0 or not target.is_file():
        sys.exit(f"yt-dlp could not download the clip:\n{res.stderr[-800:]}")
    meta = subprocess.run([ytdlp, "--dump-json", "--no-playlist", url], capture_output=True, text=True,
                          timeout=120)
    if meta.returncode == 0:
        try:
            info = json.loads(meta.stdout)
            keep = {k: info.get(k) for k in ("webpage_url", "uploader", "description", "duration",
                                             "track", "artist", "view_count", "like_count", "upload_date")}
            (out / "meta.json").write_text(json.dumps(keep, ensure_ascii=False, indent=2), encoding="utf-8")
        except json.JSONDecodeError:
            pass
    return target


def probe(ff: str, video: Path) -> dict:
    err = subprocess.run([ff, "-hide_banner", "-i", str(video)], capture_output=True, text=True).stderr
    info = {}
    m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", err)
    if m:
        info["duration_s"] = round(int(m[1]) * 3600 + int(m[2]) * 60 + float(m[3]), 2)
    m = re.search(r"Video: (\w+).*?, (\d{2,5})x(\d{2,5})", err)
    if m:
        info["width"], info["height"] = int(m[2]), int(m[3])
    m = re.search(r"([\d.]+) fps", err)
    if m:
        info["fps"] = float(m[1])
    info["has_audio"] = "Audio:" in err
    return info


def detect_cuts(ff: str, video: Path, threshold: float) -> list:
    res = subprocess.run([ff, "-hide_banner", "-i", str(video), "-an", "-vf",
                          f"select='gt(scene,{threshold})',showinfo", "-f", "null", "-"],
                         capture_output=True, text=True, timeout=900)
    return [round(float(t), 2) for t in re.findall(r"pts_time:([\d.]+)", res.stderr)]


def build_shots(cuts: list, duration: float, min_len: float = 0.2) -> list:
    edges, last = [0.0], 0.0
    for c in cuts:
        if c - last >= min_len and duration - c >= min_len:
            edges.append(c)
            last = c
    edges.append(duration)
    return [{"n": i + 1, "start": round(a, 2), "end": round(b, 2), "dur": round(b - a, 2)}
            for i, (a, b) in enumerate(zip(edges, edges[1:]))]


def grab(ff: str, video: Path, t: float, path: Path) -> None:
    subprocess.run([ff, "-v", "error", "-y", "-ss", f"{t:.2f}", "-i", str(video), "-frames:v", "1",
                    "-vf", f"scale={FRAME_W}:-2", "-q:v", "3", str(path)], capture_output=True, timeout=60)


def contact_sheet(frames: list, path: Path, cols: int = SHEET_COLS) -> None:
    try:
        from PIL import Image, ImageDraw
    except ImportError:
        return
    imgs = [(Image.open(p), label) for p, label in frames if p.is_file()]
    if not imgs:
        return
    w, h = imgs[0][0].size
    rows = math.ceil(len(imgs) / cols)
    sheet = Image.new("RGB", (cols * w, rows * (h + 28)), "white")
    draw = ImageDraw.Draw(sheet)
    for i, (im, label) in enumerate(imgs):
        x, y = (i % cols) * w, (i // cols) * (h + 28)
        sheet.paste(im.resize((w, h)), (x, y + 28))
        draw.text((x + 6, y + 6), label, fill="black")
    sheet.save(path, quality=85)


def loudness(ff: str, video: Path) -> list:
    rate = 16000
    pcm = subprocess.run([ff, "-v", "error", "-i", str(video), "-vn", "-f", "s16le", "-ac", "1", "-ar",
                          str(rate), "-"], capture_output=True, timeout=300).stdout
    samples = array("h")
    samples.frombytes(pcm[: len(pcm) // 2 * 2])
    step = int(rate * WIN_S)
    out = []
    for i in range(0, len(samples), step):
        chunk = samples[i:i + step]
        if not chunk:
            break
        rms = math.sqrt(sum(s * s for s in chunk) / len(chunk)) / 32768
        out.append({"t": round(i / rate, 2), "db": round(20 * math.log10(rms), 1) if rms > 0 else -99.0})
    return out


def transcribe(ff: str, video: Path, out: Path, language) -> dict:
    from transcript_check import groq_key, _multipart
    key = groq_key()
    if not key:
        return {"error": "GROQ_API_KEY missing in .env"}
    audio = out / "_audio.mp3"
    subprocess.run([ff, "-v", "error", "-y", "-i", str(video), "-vn", "-ac", "1", "-ar", "16000", "-b:a",
                    "48k", str(audio)], capture_output=True, timeout=300)
    fields = {"model": WHISPER_MODEL, "temperature": "0", "response_format": "verbose_json"}
    if language:
        fields["language"] = language
    body, ctype = _multipart(fields, "file", audio)
    req = urllib.request.Request(WHISPER_URL, data=body, method="POST",
                                 headers={"Authorization": f"Bearer {key}", "Content-Type": ctype,
                                          "User-Agent": "reference-clip/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=180) as resp:
            data = json.load(resp)
    except urllib.error.HTTPError as e:
        return {"error": f"Groq HTTP {e.code}"}
    except (urllib.error.URLError, OSError) as e:
        return {"error": f"network error: {type(e).__name__}"}
    finally:
        audio.unlink(missing_ok=True)
    segs = [{"start": round(s["start"], 2), "end": round(s["end"], 2), "text": s["text"].strip()}
            for s in data.get("segments", [])]
    return {"language": data.get("language"), "text": (data.get("text") or "").strip(), "segments": segs,
            "groq_calls": 1}


def summarize(info: dict, shots: list, loud: list, tr: dict) -> dict:
    dur = info.get("duration_s") or 0
    lens = [s["dur"] for s in shots]
    hook_cuts = [s["start"] for s in shots[1:] if s["start"] < HOOK_S]
    voiced = [x for x in loud if x["db"] > -35]
    summary = {
        "duration_s": dur,
        "shots": len(shots),
        "shot_len_avg_s": round(statistics.mean(lens), 2) if lens else None,
        "shot_len_median_s": round(statistics.median(lens), 2) if lens else None,
        "shot_len_min_s": min(lens) if lens else None,
        "shot_len_max_s": max(lens) if lens else None,
        "cuts_per_10s": round(10 * (len(shots) - 1) / dur, 1) if dur else None,
        "first_cut_s": shots[1]["start"] if len(shots) > 1 else None,
        "cuts_in_hook_3s": len(hook_cuts),
        "shots_by_third": [sum(1 for s in shots if k * dur / 3 <= s["start"] < (k + 1) * dur / 3)
                           for k in range(3)] if dur else None,
        "share_with_sound": round(len(voiced) / len(loud), 2) if loud else None,
        "loudness_avg_db": round(statistics.mean(x["db"] for x in loud), 1) if loud else None,
    }
    segs = tr.get("segments") or []
    if segs:
        words = sum(len(s["text"].split()) for s in segs)
        spoken = sum(s["end"] - s["start"] for s in segs)
        summary.update({
            "speech_language": tr.get("language"),
            "first_words_at_s": segs[0]["start"],
            "first_line": segs[0]["text"],
            "last_line": segs[-1]["text"],
            "words": words,
            "words_per_s": round(words / spoken, 2) if spoken else None,
            "share_spoken": round(spoken / dur, 2) if dur else None,
        })
    return summary


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("source", help="local video file or TikTok URL")
    ap.add_argument("--name", help="output folder name (default: from the file name or URL)")
    ap.add_argument("--threshold", type=float, default=0.3, help="scene-cut sensitivity 0..1 (default 0.3)")
    ap.add_argument("--no-transcript", action="store_true", help="skip Groq Whisper (0 Groq calls)")
    ap.add_argument("--language", choices=["vi", "en"], help="Whisper language (default: auto)")
    args = ap.parse_args()

    is_url = re.match(r"https?://", args.source) is not None
    name = args.name or slugify(args.source.rstrip("/").rsplit("/", 1)[-1].rsplit(".", 1)[0])
    out = OUT_ROOT / name
    out.mkdir(parents=True, exist_ok=True)
    ff = ffmpeg_bin()
    video = download(args.source, out) if is_url else Path(args.source).expanduser().resolve()
    if not video.is_file():
        sys.exit(f"not a file: {video}")

    info = probe(ff, video)
    dur = info.get("duration_s") or 0
    shots = build_shots(detect_cuts(ff, video, args.threshold), dur)
    (out / "shots.json").write_text(json.dumps(shots, indent=2), encoding="utf-8")

    for old in list(out.glob("shot_*.jpg")) + list(out.glob("hook_*.jpg")):
        old.unlink()
    frames = []
    for s in shots:
        p = out / f"shot_{s['n']:02d}.jpg"
        grab(ff, video, (s["start"] + s["end"]) / 2, p)
        frames.append((p, f"#{s['n']} {s['start']:.1f}s ({s['dur']:.1f}s)"))
    t = 0.0
    while t <= min(HOOK_S, dur):
        grab(ff, video, t, out / f"hook_{t:.1f}.jpg")
        t += WIN_S
    contact_sheet(frames, out / "contact_sheet.jpg")
    grid_dir = out / "_grid"
    shutil.rmtree(grid_dir, ignore_errors=True)
    grid_dir.mkdir()
    subprocess.run([ff, "-v", "error", "-i", str(video), "-t", "90", "-vf", f"fps=1,scale={FRAME_W // 2}:-2",
                    "-q:v", "4", str(grid_dir / "%03d.jpg")], capture_output=True, timeout=300)
    contact_sheet([(f, f"{i}s") for i, f in enumerate(sorted(grid_dir.glob("*.jpg")))], out / "grid_1s.jpg",
                  cols=10)
    shutil.rmtree(grid_dir, ignore_errors=True)

    loud = loudness(ff, video) if info.get("has_audio") else []
    (out / "loudness.json").write_text(json.dumps(loud), encoding="utf-8")

    tr = {}
    if info.get("has_audio") and not args.no_transcript:
        tr = transcribe(ff, video, out, args.language)
        (out / "transcript.json").write_text(json.dumps(tr, ensure_ascii=False, indent=2), encoding="utf-8")

    summary = {"source": "url" if is_url else video.name, **info, **summarize(info, shots, loud, tr)}
    if tr.get("error"):
        summary["transcript_error"] = tr["error"]
    (out / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"Output: {out}")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    print("\n| # | start | dur |")
    print("|---|-------|-----|")
    for s in shots:
        print(f"| {s['n']} | {s['start']:.2f} | {s['dur']:.2f} |")
    return 0


if __name__ == "__main__":
    sys.exit(main())
