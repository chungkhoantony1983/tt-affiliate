"""Self-check of edge-tts timeout / retry and all-or-nothing --revoice-all edge (issue #57).
Fake edge_tts, no network, no Gemini. Usage: .venv/bin/python scripts/selfcheck_tts.py   (prints PASS lines, ALL OK)
"""
import asyncio
import os
import sys
import tempfile
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
T = Path(tempfile.mkdtemp(prefix="tts_check_"))
os.chdir(T)
for k in ("GEMINI_API_KEY", "DRIVE_FOLDER_ID", "BUFFER_API_KEY", "SPREADSHEET_ID", "GROQ_API_KEY"):
    os.environ[k] = ""
os.environ["TTS_PROVIDER"] = "edge"
import demo  # noqa: E402

behaviour = []   # per call: "ok" | "empty" | "hang" | "raise"
calls = []


class FakeComm:
    def __init__(self, *a, **k):
        pass

    async def save(self, path):
        mode = behaviour.pop(0) if behaviour else "ok"
        calls.append(mode)
        if mode == "hang":
            await asyncio.sleep(30)
        if mode == "raise":
            raise RuntimeError("No audio was received")
        Path(path).write_bytes(b"" if mode == "empty" else b"ID3fake")


sys.modules["edge_tts"] = types.SimpleNamespace(Communicate=FakeComm)
demo.EDGE_TTS_TIMEOUT_S, demo.EDGE_TTS_RETRY_S = 0.2, 0.01


def run(modes):
    behaviour[:] = modes
    calls.clear()
    out = T / "a.mp3"
    out.unlink(missing_ok=True)
    try:
        asyncio.run(demo.edge_save("x", "v", "+0%", "+0Hz", str(out)))
        return True, out
    except Exception:
        return False, out


def check(cond, name):
    print(("PASS " if cond else "FAIL ") + name)
    assert cond, name


ok, out = run(["raise", "hang", "ok"])
check(ok and out.read_bytes() == b"ID3fake" and len(calls) == 3, "retry after raise + timeout, third try ok")
ok, out = run(["empty", "ok"])
check(ok and out.stat().st_size > 0, "empty file is retried")
n = demo.EDGE_TTS_ATTEMPTS
ok, out = run((["hang", "raise", "empty"] * n)[:n])
check(not ok and len(calls) == n and not out.exists() and not list(T.glob("*.part")),
      f"gives up after {n}, no 0-byte/.part left")

# --revoice-all edge: failing midway must leave every old audio untouched
segs = [{"line": f"line {i}", "speaker": "narrator"} for i in range(3)]
for i in range(3):
    (T / f"audio_{i}.mp3").write_bytes(b"OLD%d" % i)
tmp = {i: T / f"_new_audio_{i}.mp3" for i in range(3)}
behaviour[:] = ["ok"] + ["raise"] * n + ["ok"]   # line 2 fails every attempt
try:
    demo._voice_to_temp(segs, tmp, "edge", "nu_nam", None)
    failed = False
except demo.RevoiceError:
    failed = True
check(failed and all((T / f"audio_{i}.mp3").read_bytes() == b"OLD%d" % i for i in range(3))
      and not list(T.glob("_new_audio_*")), "revoice-all edge mid-failure: old audio kept, temp removed")
print("ALL OK")
