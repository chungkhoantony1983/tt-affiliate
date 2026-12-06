#!/usr/bin/env python3
"""Self-check of DR-0023 for travel: hook_style column, answer_first shaping (C-0023-2), bad value stops before Groq
(C-0023-3), hook stays the verbatim question (C-0023-1), [HOOK_LONG], post.txt line, Studio row label.
No network, no AI. Run: .venv/bin/python scripts/selfcheck_travel_hook.py"""
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "backend"))
import product_sources  # noqa: E402
import travel  # noqa: E402

logs = []
travel.log = logs.append
SNAP = travel.load_profiles("vn", "en-us", "prep")
Q = "How much is the Vietnam e-visa?"


def seg(kind, beat, line="x", subject=("visa",)):
    return {"kind": kind, "beat": beat, "line": line, "subject": list(subject), "image_prompt": "p", "fact_ids": []}


def kinds(segs):
    return [s["kind"] for s in segs]


assert "hook_style" in product_sources.TRAVEL_SHEET_COLUMNS and "hook_style" in product_sources.TRAVEL_OPTIONAL_COLUMNS
assert (ROOT / "content/travel/seed-questions.csv").read_text("utf-8").splitlines()[0].endswith(",series,hook_style")

# D-9 / D-8: answer_first drops the bridge after the hook, question keeps it
base = [seg("hook", "hook"), seg("bridge", "hook"), seg("answer", "a"), seg("answer", "a")]
assert kinds(travel._shape_story([dict(s) for s in base], True)) == ["hook", "answer", "answer"]
assert kinds(travel._shape_story([dict(s) for s in base])) == ["hook", "bridge", "answer", "answer"]
# Groq mislabels the bridge as beat "a" right after the hook: still dropped
mis = [seg("hook", "hook"), seg("bridge", "a"), seg("answer", "a"), seg("answer", "a")]
assert kinds(travel._shape_story(mis, True)) == ["hook", "answer", "answer"]
# D-10: four answers, bridge before beat b stays
four = [seg("hook", "hook"), seg("bridge", "hook"), seg("answer", "a"), seg("answer", "a"),
        seg("bridge", "b"), seg("answer", "b"), seg("answer", "b")]
got = travel._shape_story(four, True)
assert kinds(got) == ["hook", "answer", "answer", "bridge", "answer", "answer"] and got[3]["beat"] == "b", kinds(got)

# no hook at all + answer_first: no IndexError, check_script reports it (retry path)
nohook = travel._shape_story([seg("bridge", "a"), seg("answer", "a"), seg("answer", "a")], True)
assert "hook" not in kinds(nohook)
bs = travel.build_script({"caption": "c", "segments": [{"kind": "answer", "beat": "a", "line": "x", "subs": {"vi": "c"}, "fact_ids": ["f1"]}]},
                         {"question": Q, "destination": "vn", "audience": "en-us", "pillar": "prep", "hook_style": "answer_first"}, SNAP, [])
assert travel.check_script(bs, [], SNAP, Q), "missing hook must be reported"

# build_script: hook is the question verbatim, hook_style recorded, default question
raw = {"caption": "c", "segments": [
    {"kind": "hook", "beat": "hook", "line": "reworded?", "text": "Anything", "subs": {"vi": "a"}, "subject": ["visa"]},
    {"kind": "bridge", "beat": "hook", "line": "Let's go.", "subs": {"vi": "b"}},
    {"kind": "answer", "beat": "a", "line": "It costs 25 USD.", "subs": {"vi": "c"}, "fact_ids": ["f1"], "subject": ["visa"]}]}
for style, want_kinds in (("answer_first", ["hook", "answer"]), ("question", ["hook", "bridge", "answer"]),
                          (None, ["hook", "bridge", "answer"])):
    topic = {"question": Q, "destination": "vn", "audience": "en-us", "pillar": "prep", **({"hook_style": style} if style else {})}
    out = travel.build_script(raw, topic, SNAP, [])
    assert kinds(out["segments"])[:len(want_kinds)] == want_kinds, (style, kinds(out["segments"]))
    assert out["segments"][0]["line"] == Q and out["hook_style"] == (style or "question")      # C-0023-1
    assert out["segments"][0]["fact_ids"] == []

# D-11: bad value stops before any Groq call and any folder
calls = []
travel._groq_json = lambda *a, **k: calls.append(1)
T = Path(tempfile.mkdtemp(prefix="travel_hook_check_"))
args = type("A", (), {"destination": "vn", "audience": "en-us", "keep_local": False, "skip_approval": False})()
r = travel.run_row({"question": Q, "pillar": "prep", "hook_style": "foo"}, args, T / "out", "Travel")
assert r["status"] == "error" and "answer_first" in r["error"] and not calls and not (T / "out").exists(), r
logs.clear()
# bad value is written as status "error" on the sheet row (so the row leaves the pending list)
written = []
travel._set_sheet_status = lambda topic, status, **kw: written.append((topic["question"], status))
travel.run_row({"question": Q, "pillar": "prep", "hook_style": "foo"}, args, T / "out", "Travel")
assert written == [(Q, "error")], written
rows_csv = T / "q.csv"
rows_csv.write_text("question,status\nA?,error\nB?,\n", encoding="utf-8")
assert [r["question"] for r in travel._csv_rows(str(rows_csv))] == ["B?"]   # "error" is skipped when picking rows

# D-14: [HOOK_LONG] when the hook audio is over 3 s (real mp3 made by ffmpeg, no TTS service)
import imageio_ffmpeg  # noqa: E402


def fake_tts(secs):
    async def tts(text, voice, rate, pitch, path):
        subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-loglevel", "error", "-f", "lavfi", "-i",
                        "anullsrc=r=24000:cl=mono", "-t", str(secs), path], check=True)
    return tts


for secs, want in ((3.4, True), (1.5, False)):
    d = T / f"v{secs}"
    d.mkdir()
    sc = {"segments": [{"kind": "hook", "line": Q}, {"kind": "answer", "line": "It costs 25 USD."}]}
    travel.voice_segments(sc, SNAP, d, [0, 1], tts=fake_tts(secs))
    assert any("[HOOK_LONG]" in m for m in logs) is want, (secs, logs)
    logs.clear()

# D-15: post.txt line
d = T / "post"
d.mkdir()
sc = {"hook_style": "answer_first", "caption": "c", "hashtags": [], "segments": [{"kind": "hook", "line": Q}], "media": []}
travel.write_post_kit(d, sc, [], SNAP)
assert "Kiểu mở đầu (hook_style): answer_first" in (d / "post.txt").read_text("utf-8")

# answer_first: "unchecked" soát lời blocks approval like "flag"; question keeps the old behaviour
facts = [{"id": "f1", "claim": "c", "quote": "It costs 25 USD."}]
def checked(style, status):
    sc = {"hook_style": style, "caption": "c", "segments": [
        {"kind": "answer", "line": "It costs 25 USD.", "subs": {"vi": "x"}, "text": "t", "card_text": "t", "fact_ids": ["f1"]}]}
    items = travel._claim_items(sc, facts)
    for holder, key, iid, fields, quotes in items:
        holder[key] = {"hash": travel._claim_hash(fields, quotes), "status": status}
    return sc
for status, af_blocks in (("unchecked", True), ("flag", True), ("kept", False), ("ok", False)):
    assert bool(travel.pending_claims(checked("answer_first", status), facts)) is af_blocks, status
    assert bool(travel.pending_claims(checked("question", status), facts)) is (status == "flag"), status
from app.api import studio_travel  # noqa: E402
assert studio_travel.claim_flags(checked("answer_first", "unchecked")) and not studio_travel.claim_flags(checked("question", "unchecked"))
assert not studio_travel.claim_flags(checked("answer_first", "kept"))

# D-16: Studio row list returns hook_style
from fastapi.testclient import TestClient  # noqa: E402
from app.api import studio  # noqa: E402
from app.creator_main import app  # noqa: E402

studio._travel_pending = lambda: [{"_row": 2, "question": Q, "series": "", "hook_style": " Answer_First "},
                                  {"_row": 3, "question": "q2"}]
rows = TestClient(app, base_url="http://127.0.0.1:8000").get("/api/studio/travel-rows").json()["rows"]
assert [r["hook_style"] for r in rows] == ["answer_first", ""], rows
print("selfcheck_travel_hook: OK")
