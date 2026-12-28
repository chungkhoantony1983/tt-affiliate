"""Self-check of hook concepts (DR-0022): demo.suggest_concepts / clean_concept / _concept_block, concept in the
script prompt, extra product images, POST /api/studio/suggest-concepts and create with concept.
Fake Groq and fake subprocess: no network, no Gemini, no Drive, no Sheet. Usage: .venv/bin/python scripts/selfcheck_concepts.py
"""
import json
import os
import subprocess
import sys
import tempfile
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "backend"))
T = Path(tempfile.mkdtemp(prefix="concepts_check_")).resolve()
os.chdir(T)
for k in ("GEMINI_API_KEY", "DRIVE_FOLDER_ID", "BUFFER_API_KEY", "SPREADSHEET_ID", "CAPCUT_AUTO_EXPORT"):
    os.environ[k] = ""
os.environ.update(GEMINI_TTS_USAGE_FILE=str(T / "gemini-tts-usage.json"), GROQ_API_KEY="fake", TTS_PROVIDER="edge", STORAGE_PATH=str(T / "storage"))
import demo  # noqa: E402
import product_sources  # noqa: E402

# ---- suggest_concepts
good = {"hook_style": "shock", "hook": "H" * 200, "opening_line": "Câu mở", "visual": "V", "image_prompt": "p"}
replies = [json.dumps({"concepts": [{"hook": ""}, "x", {**good, "hook_style": "weird"}, good, good, good]})]
demo._groq_complete = lambda prompt: replies.pop(0)
out = demo.suggest_concepts({"name": "Máy A", "price": 100000})
assert len(out) == 3 and out[0]["hook_style"] == "question" and len(out[0]["hook"]) == 80 and out[1]["hook_style"] == "shock", out
calls = []


def bad(prompt):
    calls.append(1)
    return "not json"


demo._groq_complete = bad
try:
    demo.suggest_concepts({"name": "x"})
    raise AssertionError("expected RuntimeError")
except RuntimeError:
    assert len(calls) == 2
print("1 suggest_concepts OK")

# ---- clean_concept / _concept_block
assert demo.clean_concept(None) is None and demo.clean_concept({"hook": " "}) is None and demo.clean_concept("x") is None
c = demo.clean_concept({"hook": "Hi", "opening_line": "o" * 500, "evil": "x"})
assert set(c) == {"hook_style", "hook", "opening_line", "visual", "image_prompt"} and len(c["opening_line"]) == 140
assert demo._concept_block(None) == "" and demo._concept_block({"hook": ""}) == ""
blk = demo._concept_block(c)
assert "<<<Hi>>>" in blk and "bắt buộc" in blk
assert demo.clean_concept({"hook": "Hi", "visual": ["x"]}) is None and demo.clean_concept({"hook": ["Hi"]}) is None
assert demo.clean_concept({"hook": "Hi", "hook_style": "weird"})["hook_style"] == "question"
assert demo.clean_concept({"hook": "Hi", "hook_style": "shock"})["hook_style"] == "shock"
print("2 clean_concept / _concept_block OK")

# ---- generate_script prompt carries the concept
seen = []


class FakeGroq:
    def __init__(self, **kw):
        self.chat = types.SimpleNamespace(completions=types.SimpleNamespace(create=self.create))

    def create(self, **kw):
        seen.append(kw["messages"][0]["content"])
        segs = [{"kind": k, "line": f"Lời {i}", "text": ""} for i, k in enumerate(["story", "product", "product", "cta"])]
        msg = types.SimpleNamespace(content=json.dumps({"segments": segs, "hook": "h", "caption": "c", "hashtags": ["#a"]}))
        return types.SimpleNamespace(choices=[types.SimpleNamespace(message=msg)])


sys.modules["groq"] = types.SimpleNamespace(Groq=FakeGroq)
base = {"name": "Máy A", "price": 100000, "category": "x", "selling_points": ["a"], "images": []}
demo.generate_script({**base, "concept": c}, "simple")
demo.generate_script(base, "simple")
assert "Kịch bản mở đầu NGƯỜI DÙNG ĐÃ CHỌN" in seen[0] and "Kịch bản mở đầu NGƯỜI DÙNG ĐÃ CHỌN" not in seen[1]
segs = [{"sid": "s1", "kind": "story", "line": "a", "text": "", "brief": "b"}, {"sid": "s2", "kind": "cta", "line": "c", "text": "", "brief": "d"}]
pc = {**base, "concept": c}
assert "NGƯỜI DÙNG ĐÃ CHỌN" in demo._scenes_prompt(pc, segs, ["s1"], False)
assert "NGƯỜI DÙNG ĐÃ CHỌN" in demo._scenes_prompt(pc, segs, ["s2"], True)
assert "NGƯỜI DÙNG ĐÃ CHỌN" not in demo._scenes_prompt(pc, segs, ["s2"], False)
assert "NGƯỜI DÙNG ĐÃ CHỌN" in demo._scenes_prompt({**pc, "kind": "topic"}, segs, ["s1"], True)   # DR-0023 Q-3
assert "NGƯỜI DÙNG ĐÃ CHỌN" not in demo._scenes_prompt({**base, "kind": "topic"}, segs, ["s1"], True)   # D-5
# D-6: the picked concept overrides the hook_style Groq wrote; D-7: no concept keeps Groq's (fake Groq writes none)
assert demo.generate_script({**base, "concept": {**c, "hook_style": "shock"}}, "simple")["hook_style"] == "shock"
assert "hook_style" not in demo.generate_script(base, "simple")
assert "NGƯỜI DÙNG ĐÃ CHỌN" not in demo._scenes_prompt(base, segs, ["s1"], True)
print("3 generate_script / _scenes_prompt OK")

# ---- extra product images (fake page data, schema unverified)
info = {"images": [{"uri": "g1"}, {"uri": "g2"}],
        "skus": [{"sku_img": {"uri": "s1"}}, {"x": [{"uri": "g1"}]}, {"uri": 5}],
        "desc_blocks": [{"type": "text", "text": "t"}, {"type": "image", "image": {"uri": "d1"}},
                        {"type": "image", "uri": "http://x/y.jpg"}]}
imgs = product_sources._product_images(info)
tail = "~tplv-aphluv4xwc-origin-jpeg.jpeg"
assert imgs == [product_sources.IMAGE_HOST + u + tail for u in ("g1", "g2", "s1", "d1")] + ["http://x/y.jpg"], imgs
many = {"images": [{"uri": f"u{i}"} for i in range(30)]}
assert len(product_sources._product_images(many)) == 10
assert product_sources._product_images({}) == [] and product_sources._product_images({"skus": "oops", "desc_blocks": [1]}) == []
og = "https://x/?og_info=" + json.dumps({"title": "T", "image": "http://i"})
assert product_sources._og_info_fallback(og)["images"] == ["http://i"]
print("4 extra images OK")

# ---- API
from fastapi.testclient import TestClient  # noqa: E402
from app.api import studio  # noqa: E402
from app.creator_main import app  # noqa: E402

client = TestClient(app, base_url="http://127.0.0.1:8000")
H = {"X-Studio": "1"}
assert client.post("/api/studio/suggest-concepts", json={"name": "A"}).status_code == 403
assert client.post("/api/studio/suggest-concepts", json={"name": " "}, headers=H).status_code == 400
assert client.post("/api/studio/suggest-concepts", json={"name": "A", "price": 5}, headers=H).status_code == 400
ran = []
rc = [0]


def fake_run(cmd, **kw):
    ran.append((cmd, kw))
    inp = json.loads(Path(cmd[-1]).read_text(encoding="utf-8"))
    assert inp["name"] == "Máy A" and inp["selling_points"] == ["x", "y"]
    return subprocess.CompletedProcess(cmd, rc[0], json.dumps({"concepts": out}, ensure_ascii=False) + "\n", "")


studio.subprocess.run = fake_run
r = client.post("/api/studio/suggest-concepts", json={"name": "Máy A", "selling_points": "x\ny"}, headers=H)
assert r.status_code == 200 and len(r.json()["concepts"]) == 3, r.text
assert "--suggest-json" in ran[0][0] and ran[0][1]["timeout"] == 90
rc[0] = 1
r = client.post("/api/studio/suggest-concepts", json={"name": "Máy A", "selling_points": "x\ny"}, headers=H)
assert r.status_code == 502 and "gợi ý" in r.json()["detail"], r.text
# bad reply shapes must give 502, never a crash; temp file removed
for bad_out in ('{"concepts": 5}', '{"concepts": ["x", {"hook": "h"}, {"hook": "h", "opening_line": 3}]}', '{"concepts": null}', '[1]'):
    studio.subprocess.run = lambda cmd, bo=bad_out, **kw: subprocess.CompletedProcess(cmd, 0, bo + "\n", "")
    r = client.post("/api/studio/suggest-concepts", json={"name": "Máy A"}, headers=H)
    assert r.status_code == 502, (bad_out, r.status_code, r.text)
assert not list((T / "storage" / "studio-logs").glob("suggest-*.json"))
studio.subprocess.run = fake_run
rc[0] = 0
specs = []
studio._start_create_job = lambda spec, args=None: specs.append(spec) or {"state": "running"}
body = {"name": "Máy A", "images": ["http://i/1.jpg"], "concept": {**good, "evil": "x"}}
assert client.post("/api/studio/create", json=body, headers=H).status_code == 200
assert specs[0]["concept"]["hook_style"] == "shock" and "evil" not in specs[0]["concept"] and len(specs[0]["concept"]["hook"]) == 80
client.post("/api/studio/create", json={"name": "Máy A", "images": ["http://i/1.jpg"]}, headers=H)
assert specs[1]["concept"] is None
client.post("/api/studio/create", json={**body, "concept": {"hook": ["x"]}}, headers=H)
assert specs[2]["concept"] is None
client.post("/api/studio/create", json={**body, "concept": {"hook": "h", "hook_style": "zzz"}}, headers=H)
assert specs[3]["concept"]["hook_style"] == "question"
print("5 API OK")

# ---- DR-0023: topic videos
topic_in = {"kind": "topic", "name": "Giãn lưng", "audience": "dân văn phòng", "outline": ["Mở đầu", "Hai tay nâng trời", "Kết"],
            "notes": "Không nói quá"}
tp = []
demo._groq_complete = lambda prompt: tp.append(prompt) or json.dumps({"concepts": [{**good, "image_prompt": "must go"}] * 3})
tout = demo.suggest_concepts(topic_in)
assert len(tout) == 3 and all(x["image_prompt"] == "" for x in tout), tout          # D-1
for need in ("Hai tay nâng trời", "KHÔNG hứa chữa bệnh", "KHÔNG nhắc giỏ hàng", "Không nói quá"):
    assert need in tp[0], need
assert "Điểm nổi bật" not in tp[0] and "TikTok Shop" not in tp[0]
tc = demo.clean_concept({**good, "hook": "Mỏi vai gáy?", "hook_style": "relatable"})
scene_reply = lambda sids: json.dumps({"scenes": {x: {"line": f"Lời {x}", "text": ""} for x in sids}, "hook": "Hook", "caption": "c", "hashtags": ["#a"]})
for concept, want_style in ((tc, "relatable"), (None, "")):
    prompts = []
    demo._groq_complete = lambda prompt, p=prompts: p.append(prompt) or scene_reply(["s1", "s2", "s3"])
    r = demo.run_topic({**topic_in, "outline": "a\nb\nc", "concept": concept}, T / "vids")        # D-4 / D-5
    d = Path(r["dir"])
    sj, pj = json.loads((d / "script.json").read_text("utf-8")), json.loads((d / "product.json").read_text("utf-8"))
    assert sj["hook_style"] == want_style and (pj.get("concept") == concept if concept else "concept" not in pj), (sj, pj)
    assert ("NGƯỜI DÙNG ĐÃ CHỌN" in prompts[0]) == bool(concept) and "giỏ hàng vàng" not in prompts[0]
(d / "video.mp4").write_bytes(b"x")
demo.publish_to_tiktok(str(d / "video.mp4"), {**sj, "hook_style": "relatable"}, pj)   # D-15 (topic)
assert "Kiểu mở đầu (hook_style): relatable" in (d / "post.txt").read_text("utf-8")
print("6 topic concepts OK")

# API: topic validation happens before any subprocess (D-2); no X-Studio -> 403 (D-3)
ran.clear()
tb = {"kind": "topic", "name": "Giãn lưng", "outline": "a\nb\nc", "audience": "x"}
assert client.post("/api/studio/suggest-concepts", json=tb).status_code == 403
for bad_body in ({**tb, "outline": "chỉ một dòng"}, {**tb, "name": " "}, {**tb, "outline": "\n".join("x" * 5 for _ in range(13))},
                 {**tb, "kind": "weird"}):
    assert client.post("/api/studio/suggest-concepts", json=bad_body, headers=H).status_code == 400, bad_body
assert not ran and not list((T / "storage" / "studio-logs").glob("suggest-*.json"))
seen_in = []


def topic_run(cmd, **kw):
    seen_in.append(json.loads(Path(cmd[-1]).read_text("utf-8")))
    return subprocess.CompletedProcess(cmd, 0, json.dumps({"concepts": out}) + "\n", "")


studio.subprocess.run = topic_run
assert client.post("/api/studio/suggest-concepts", json=tb, headers=H).status_code == 200
assert seen_in[0]["kind"] == "topic" and seen_in[0]["outline"] == ["a", "b", "c"] and "price" not in seen_in[0], seen_in
specs.clear()
client.post("/api/studio/create", json={"kind": "topic", "name": "Giãn lưng", "outline": "a\nb\nc", "concept": {**good, "evil": 1}}, headers=H)
assert specs[0]["concept"]["hook_style"] == "shock" and "evil" not in specs[0]["concept"], specs
client.post("/api/studio/create", json={"kind": "topic", "name": "Giãn lưng", "outline": "a\nb\nc"}, headers=H)
assert specs[1]["concept"] is None
print("7 topic API OK")
print("OK")
