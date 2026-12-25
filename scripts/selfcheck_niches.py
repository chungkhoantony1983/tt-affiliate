"""Self-check of niche script templates (DR-0032): fake Groq, no network, no Gemini, no TTS, no Drive.
Covers D-1..D-6, D-9, D-10, D-13, D-14 and C-0032-1 (prompt of a no-niche create is byte-identical to the base commit).
Usage: .venv/bin/python scripts/selfcheck_niches.py   (prints OK or the failed assert)
"""
import hashlib
import importlib.util
import json
import os
import re
import subprocess
import sys
import tempfile
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
T = Path(tempfile.mkdtemp(prefix="niche_check_"))
os.chdir(T)
for k in ("GEMINI_API_KEY", "DRIVE_FOLDER_ID", "SPREADSHEET_ID", "CAPCUT_AUTO_EXPORT", "GEMINI_TTS_PERSONA"):
    os.environ[k] = ""
os.environ.update(GROQ_API_KEY="fake", TTS_PROVIDER="edge", APPROVAL_MODE="web", IMAGE_PROVIDER="manual")

prompts, mode = [], {"bad": False}


def fake_reply(prompt):
    if mode["bad"]:
        return '{"scenes": {}}'   # valid JSON, missing sids = unusable reply
    sids = re.findall(r"^(s\d+) \[\w+\] \(CẦN VIẾT\)", prompt, re.M)
    if sids:
        return json.dumps({"scenes": {s: {"line": f"Lời {s}", "text": "Chữ"} for s in sids}, "hook": "Hook",
                           "caption": "Caption", "hashtags": ["#a"]}, ensure_ascii=False)
    segs = [{"kind": "product", "speaker": "narrator", "line": f"Câu {i}", "text": "t"} for i in range(3)]
    segs.append({"kind": "cta", "speaker": "narrator", "line": "Mua đi", "text": "t"})
    return json.dumps({"hook": "h", "caption": "c", "hashtags": ["#x"], "segments": segs}, ensure_ascii=False)


class _Msg:
    def __init__(self, c): self.message = types.SimpleNamespace(content=c)


class FakeGroq:
    def __init__(self, **kw):
        def create(model, messages, **kw2):
            prompts.append(messages[0]["content"])
            return types.SimpleNamespace(choices=[_Msg(fake_reply(messages[0]["content"]))])
        self.chat = types.SimpleNamespace(completions=types.SimpleNamespace(create=create))


sys.modules["groq"] = types.SimpleNamespace(Groq=FakeGroq)
import demo  # noqa: E402
import niches  # noqa: E402

niches._selftest()

# the base commit's demo.py, loaded beside the other root modules (C-0032-1 reference)
base_sha = subprocess.run(["git", "-C", str(ROOT), "merge-base", "HEAD", "origin/main"], capture_output=True, text=True, check=True).stdout.strip()
src = subprocess.run(["git", "-C", str(ROOT), "show", f"{base_sha}:demo.py"], capture_output=True, text=True, check=True).stdout
(T / "demo_main.py").write_text(src, encoding="utf-8")
spec_ = importlib.util.spec_from_file_location("demo_main", T / "demo_main.py")
demo_main = importlib.util.module_from_spec(spec_)
spec_.loader.exec_module(demo_main)

SPEC = {"name": "Cây lau nhà xoay 360", "price": 150000, "category": "Nhà cửa", "selling_points": ["Xoay 360", "Vắt khô dễ"],
        "notes": "", "style": "simple"}
SEL = {"id": "gia_dung", "script_type": "don_nha_tet", "season": "tet_duong"}
sha = lambda s: hashlib.sha256(s.encode()).hexdigest()
n_out = [0]


def create(module, **extra):
    n_out[0] += 1
    base = T / f"out{n_out[0]}"
    base.mkdir()
    del prompts[:]
    res = module.run_create(dict(SPEC, **extra), base, "simple", True, gate=True)
    d = Path(res["dir"])
    return d, json.loads((d / "script.json").read_text(encoding="utf-8")), json.loads((d / "product.json").read_text(encoding="utf-8"))


loaded = niches.load()
# D-2 / D-3 for every niche and every script type
for nid, n in loaded["niches"].items():
    for t in n["script_types"]:
        d, script, product = create(demo, niche={"id": nid, "script_type": t["id"], "season": "tet_duong"})
        segs = script["segments"]
        assert [s["kind"] for s in segs] == [c["kind"] for c in t["scenes"]], (nid, t["id"])
        assert [s["brief"] for s in segs] == [c["brief"] for c in t["scenes"]]
        assert all(s.get("shot") and s.get("shot_tag") for s in segs) and all(s["line"] for s in segs)
        assert script["stage"] == "script_review" and script["niche_id"] == nid and len(prompts) == 1, (nid, len(prompts))
        assert not list(d.glob("audio_*")) and product["niche"]["claim_rules"] == n["claim_rules"]
        for rule in n["claim_rules"] + product["niche"]["season_rules"]:
            assert rule in prompts[0], rule
        assert product["niche"]["season_angle"]["hook"] in prompts[0] and "Không hứa giao kịp Tết" in prompts[0]
assert "Thực phẩm chức năng" in json.dumps(loaded["niches"]["do_an_uong"]["claim_rules"], ensure_ascii=False)

# D-4: no niche / niche null -> same prompt as the base commit, no "niche" key
_, _, pm = create(demo_main)
base_prompt = prompts[0]
for extra in ({}, {"niche": None}):
    d, script, product = create(demo, **extra)
    assert len(prompts) == 1 and sha(prompts[0]) == sha(base_prompt), "prompt differs from base"
    assert "niche" not in product and "niche_id" not in script and "niche" not in pm

# D-5: _scenes_prompt without niche identical to base (product + topic)
segs = [{"sid": "s1", "kind": "product", "brief": "b", "line": "l", "text": "t"}, {"sid": "s2", "kind": "cta", "brief": "c", "line": "", "text": ""}]
prod = {"name": "X", "selling_points": ["a"], "notes": "n", "concept": None}
assert demo._scenes_prompt(prod, segs, ["s1", "s2"], True) == demo_main._scenes_prompt(prod, segs, ["s1", "s2"], True)
assert demo._scenes_prompt(prod, segs, ["s2"], False, "ask") == demo_main._scenes_prompt(prod, segs, ["s2"], False, "ask")

# D-6: rewrite keeps the rules after the niche file disappears
d, script, product = create(demo, niche=SEL)
script["rewrite_request"] = {"scenes": "all"}
(d / "script.json").write_text(json.dumps(script, ensure_ascii=False), encoding="utf-8")
real_content = niches.CONTENT
niches.CONTENT = T / "empty_content"
del prompts[:]
demo.rewrite_layout(d)
niches.CONTENT = real_content
assert niches.load(T / "empty_content")["niches"] == {} and product["niche"]["claim_rules"][0] in prompts[0]

# D-9: niche gone between the API check and the run -> old path, no crash
niches.CONTENT = T / "empty_content"
d, script, product = create(demo, niche=SEL)
niches.CONTENT = real_content
assert "niche_id" not in script and "niche" not in product and "Cấu trúc" in prompts[0]

# D-14: story style ignores the niche
d, script, product = create(demo, niche=SEL, style="story")
assert "niche" not in product and "niche_id" not in script

# D-10: Groq answers garbage 3 times -> briefs kept, lines empty, still the layout step
mode["bad"] = True
d, script, product = create(demo, niche=SEL)
mode["bad"] = False
assert script["stage"] == "script_review" and all(not s["line"] and s["brief"] for s in script["segments"]) and len(prompts) == 3

# D-13: niche persona, env wins
d, script, _ = create(demo, niche={"id": "cong_nghe", "script_type": "thu_that", "season": "thuong_ngay"})
assert script["voice_persona"] == "nam_bac"
os.environ["GEMINI_TTS_PERSONA"] = "nu_nam"
d, script, _ = create(demo, niche={"id": "cong_nghe", "script_type": "thu_that", "season": "thuong_ngay"})
os.environ["GEMINI_TTS_PERSONA"] = ""
assert script["voice_persona"] == "nu_nam"
print("selfcheck_niches OK")
