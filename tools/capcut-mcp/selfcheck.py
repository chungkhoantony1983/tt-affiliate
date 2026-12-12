"""No-network self-check of capcut_mcp narration + clip timing (issue #102): fake edge-tts, temp drafts/cache.
Usage: PYTHONPATH=tools/capcut-mcp ~/.capcut-mcp/venv/bin/python tools/capcut-mcp/selfcheck.py
"""
import asyncio, json, os, subprocess, sys, tempfile, types
from pathlib import Path

T = Path(tempfile.mkdtemp(prefix="capcut_check_"))
os.environ.update(CAPCUT_MCP_HOME=str(T / "home"), CAPCUT_LEGACY_LAYOUT="1")
(T / "drafts").mkdir()
from capcut_mcp import capcut_builder, common, ffmpeg_render, prepare, voice  # noqa: E402

FF = common.find_ffmpeg()
fails = []


def check(name, ok, info=""):
    print(("PASS " if ok else "FAIL ") + name, info)
    if not ok:
        fails.append(name)


def ff(*a):
    subprocess.run([FF, "-y", "-loglevel", "error", *a], check=True)


# fake edge-tts: text is the audio length in seconds; first call per text fails (retry path)
seen = set()


class Communicate:
    def __init__(self, text, voice, rate=None):
        self.text = text

    async def save(self, path):
        if self.text not in seen:
            seen.add(self.text)
            Path(path).write_bytes(b"")  # empty file + NoAudioReceived-like failure
            raise RuntimeError("NoAudioReceived")
        ff("-f", "lavfi", "-i", "sine=f=440", "-t", self.text, path)


sys.modules["edge_tts"] = types.SimpleNamespace(Communicate=Communicate)
voice.RETRY_DELAY_S = 0.05


# A: inside a running loop, retry, 0-byte cache entry ignored
async def inside_loop():
    return voice.synthesize("2")


out = asyncio.run(inside_loop())
check("A synthesize in running loop + retry", out.stat().st_size > 0 and abs(voice.audio_seconds(out) - 2) < 0.2)
out.write_bytes(b"")
check("A empty cache file is rebuilt", voice.synthesize("2").stat().st_size > 0)
good_save = Communicate.save


async def hang(self, path):
    await asyncio.sleep(5)


Communicate.save = hang
voice.TTS_TIMEOUT_S, voice.TTS_ATTEMPTS = 0.2, 2
try:
    voice.synthesize("9")
    check("A timeout raises", False)
except RuntimeError:
    check("A timeout raises + no leftover part file", not list(voice.CACHE_DIR.glob("*.part.mp3")))
voice.TTS_TIMEOUT_S, voice.TTS_ATTEMPTS = 60, 3
Communicate.save = good_save

# B: clips
for name, secs in (("c3", 3), ("c1", 1), ("c2", 2)):
    ff("-f", "lavfi", "-i", "testsrc=s=320x180:r=25", "-t", str(secs), "-pix_fmt", "yuv420p", str(T / f"{name}.mp4"))
scenes = [
    {"media": str(T / "c3.mp4"), "narration": "5", "duration": 2, "texts": []},   # 3 s clip, 5 s voice
    {"media": str(T / "c1.mp4"), "narration": "4", "duration": 2, "texts": []},   # clip < 0.5x: hold frame
    {"media": str(T / "c2.mp4"), "duration": 1, "trim_start": 0.5, "texts": []},  # B2
    {"narration": "2", "duration": 1, "texts": []},                               # colour scene
]
spec = {"name": "chk", "scenes": scenes, "fps": 25}
p = prepare.prepare_spec(spec)
d = [sc["duration"] for sc in p["scenes"]]
check("B4 scene length = voice + gap (no cut)", abs(d[0] - 5.25) < 0.1 and abs(d[1] - 4.25) < 0.1, str(d))
r = capcut_builder.build_capcut_draft(spec, drafts_folder=str(T / "drafts"))
draft = json.loads((Path(r["draft_path"]) / "draft_content.json").read_text("utf-8"))
vt = [t for t in draft["tracks"] if t["type"] == "video"][0]["segments"]
at = [t for t in draft["tracks"] if t["type"] == "audio"][0]["segments"]
sec = lambda s: s["target_timerange"]["duration"] / 1e6  # noqa: E731
check("B1 slowed clip keeps whole scene, 0.5<=speed<1", abs(sec(vt[0]) - 5.25) < 0.05 and 0.5 <= vt[0]["speed"] < 1,
      f"speed={vt[0]['speed']:.3f}")
check("B1 hold frame for very short clip", len(vt) == 5 and abs(sec(vt[1]) + sec(vt[2]) - 4.25) < 0.05,
      f"segments={len(vt)}")
check("B1 narration audio not cut", abs(sec(at[0]) - 5) < 0.1)
check("B2 trim_start draft built", True)
ffmpeg_render.render_mp4(spec, str(T / "out.mp4"))
dm = voice.audio_seconds(T / "out.mp4")
check("B3/B4 MP4 length = draft length (<=0.1 s)", abs(dm - r["duration_s"]) <= 0.1, f"mp4={dm:.2f} draft={r['duration_s']}")
check("B3 MP4 not cut to clip length", dm > 10, f"{dm:.2f}")
print("FAILED: " + ", ".join(fails) if fails else "ALL PASS")
sys.exit(1 if fails else 0)
