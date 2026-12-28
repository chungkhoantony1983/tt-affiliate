"""Self-check of the Buffer queue (DR-0037) with a fake Buffer (httpx.MockTransport). No network, nothing is posted.
Usage: .venv/bin/python scripts/selfcheck_buffer.py"""
import json
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "backend")]
T = Path(tempfile.mkdtemp(prefix="buffer_check_")).resolve()
os.environ.update(VIDEO_ROOT=str(T / "vr"), STORAGE_PATH=str(T / "storage"), BUFFER_API_KEY="test-key",
                  BUFFER_AUTO_POST="1", BUFFER_CHANNEL_ID="", DRIVE_FOLDER_ID="", SPREADSHEET_ID="")
import httpx  # noqa: E402

import buffer_publish as bp  # noqa: E402
import video_paths  # noqa: E402

bp.NOT_READY_WAIT_S = 0
CHANNELS = [{"id": "ig1", "name": "x", "service": "instagram"}, {"id": "tt1", "name": "Kênh", "service": "tiktok"}]
calls, mode = [], {"create": "ok", "channels": CHANNELS, "upload": 201}


def fake(request: httpx.Request) -> httpx.Response:
    assert request.headers["authorization"] == "Bearer test-key"
    if request.url.host == "uploads.buffer.com":
        calls.append("upload")
        assert request.headers["upload-length"] == str(len(request.content))
        return httpx.Response(mode["upload"], json={"id": "as1", "status": "ready"})
    body = json.loads(request.content)
    if "organizations" in body["query"]:
        return httpx.Response(200, json={"data": {"account": {"organizations": [{"id": "o1", "name": "n"}]}}})
    if "channels(" in body["query"]:
        return httpx.Response(200, json={"data": {"channels": mode["channels"]}})
    calls.append(body["variables"]["input"])
    if mode["create"] == "timeout":
        raise httpx.ReadTimeout("no answer")
    if mode["create"] == "limit":
        return httpx.Response(200, json={"data": {"createPost": {"__typename": "LimitReachedError", "message": "limit"}}})
    return httpx.Response(200, json={"data": {"createPost": {"__typename": "PostActionSuccess",
                                                           "post": {"id": "p1", "dueAt": "2026-12-29T12:00:00.000Z"}}}})


real_client = httpx.Client
client = real_client(transport=httpx.MockTransport(fake))
bp.httpx.Client = lambda **kw: real_client(transport=httpx.MockTransport(fake))


def mk(kind, name, files, script=None, approved=True):
    d = video_paths.base_dir(kind) / name
    d.mkdir(parents=True)
    (d / "video.mp4").write_bytes(b"0" * 1000)
    (d / "script.json").write_text(json.dumps(script or {"caption": "Lời", "hashtags": ["#a"]}), encoding="utf-8")
    for f, data in files.items():
        (d / f).write_text(data if isinstance(data, str) else json.dumps(data), encoding="utf-8")
    if approved and "post.txt" not in files:
        (d / "post.txt").write_text("=== CAPTION (copy) ===\nLời\n", encoding="utf-8")
    return d


def fails(exc, folder, **kw):
    try:
        bp.send(folder, client=client, **kw)
    except exc as e:
        assert type(e) is exc, type(e)
        return str(e)
    raise AssertionError("expected " + exc.__name__)


creates = lambda: [c for c in calls if isinstance(c, dict)]  # noqa: E731

# C-0037-1: product videos and unknown folders are never sent, by button or automatically
prod = mk("product", "p", {"product.json": {"name": "x", "price": 1}})
odd = mk("product", "odd", {})
fails(bp.BufferError, prod)
fails(bp.BufferError, odd)
assert bp.auto_send(prod) is True and calls == []

# not approved yet
fails(bp.BufferError, mk("sport", "draft", {"product.json": {"kind": "topic"}}, approved=False))
assert calls == []

# topic: queued once, AI label on, 5 hashtags at most, no second post
topic = mk("sport", "t", {"product.json": {"kind": "topic"}},
           {"caption": "Mẹo hay", "hashtags": [f"#h{i}" for i in range(7)]})
assert bp.auto_send(topic) is True
sent = creates()[-1]
assert sent["channelId"] == "tt1" and sent["metadata"]["tiktok"]["isAiGenerated"] is True
assert sent["mode"] == "addToQueue" and sent["schedulingType"] == "automatic" and sent["needsApproval"] is False
assert sent["text"] == "Mẹo hay #h0 #h1 #h2 #h3 #h4", sent["text"]
assert sent["assets"] == [{"video": {"id": "as1"}}]
assert bp.state(topic)["state"] == "queued" and (topic / "post.txt").read_text(encoding="utf-8").startswith(bp.QUEUED_MARK)
bp.send(topic, client=client, force=True)
assert len(creates()) == 1

# travel: CC credits and the own-photo line end up in the caption
post = ("=== CAPTION (copy) ===\nHello\n\nSource: X\n#vn\n\n=== BÌNH LUẬN GHIM (credits ảnh CC) ===\n- Ann, CC BY 4.0: http://a\n"
        "\n=== GHI CÔNG ẢNH (dán) ===\nSome photos taken by the creator.\n\n=== CHECKLIST ĐĂNG ===\n[ ] x\n")
tr = mk("travel", "tr", {"topic.json": {}, "post.txt": post})
text = bp.caption_of(tr)
assert text == ("Hello\n\nSource: X\n#vn\n\nSome photos taken by the creator.\n\nCredits:\n- Ann, CC BY 4.0: http://a"), text
long = mk("travel", "long", {"topic.json": {}, "post.txt": "=== CAPTION (copy) ===\n" + "x" * 2300})
assert "2200" in fails(bp.BufferError, long) and len(creates()) == 1

# exercise and poetry are recognised from script.json
assert bp.content_kind(mk("sport", "ex", {}, {"series_id": "b", "caption": "Bài", "hashtags": []})) == "exercise"
poem = mk("sport", "poem", {}, {"kind": "poetry", "caption": "Thơ", "hashtags": []})
assert bp.content_kind(poem) == "poetry"

# Buffer says no: nothing posted, folder kept, another try is allowed
mode["create"] = "limit"
assert bp.auto_send(poem) is False and bp.state(poem)["state"] == "failed"
mode["create"] = "ok"
assert bp.send(poem, client=client)["state"] == "queued"

# C-0037-3: no answer on create = unknown, not repeated without --buffer-force
mode["create"] = "timeout"
fails(bp.BufferUnknown, tr)
n = len(creates())
mode["create"] = "ok"
fails(bp.BufferUnknown, tr)
assert len(creates()) == n and bp.state(tr)["state"] == "submitting"
assert bp.send(tr, client=client, force=True)["state"] == "queued" and len(creates()) == n + 1

# upload error, several channels, no channel
ex = video_paths.base_dir("sport") / "ex"
mode["upload"] = 500
fails(bp.BufferError, ex)
mode["upload"] = 201
mode["channels"] = CHANNELS + [{"id": "tt2", "name": "Khác", "service": "tiktok"}]
assert "BUFFER_CHANNEL_ID" in fails(bp.BufferError, ex)
os.environ["BUFFER_CHANNEL_ID"] = "tt2"
assert bp.find_channel(client)["id"] == "tt2"
mode["channels"] = []
fails(bp.BufferError, ex)
os.environ["BUFFER_CHANNEL_ID"], mode["channels"] = "", CHANNELS

# C-0037-5: a copy outside the video root is never sent automatically; switches off
copy = T / "sandbox"
copy.mkdir()
for f in ("video.mp4", "script.json", "post.txt"):
    (copy / f).write_bytes((ex / f).read_bytes())
n = len(calls)
assert bp.auto_send(copy) is True and len(calls) == n
os.environ["BUFFER_AUTO_POST"] = ""
assert bp.auto_send(ex) is True and len(calls) == n
os.environ["BUFFER_AUTO_POST"] = "1"

# approve in demo.py: a failed send keeps the folder although Drive deletes local copies
import demo  # noqa: E402
import drive_upload  # noqa: E402

os.environ["DRIVE_FOLDER_ID"] = "d"
drive_upload.upload_video_folder = lambda *a, **k: "https://drive.google.com/x"
for name, answer, kept in (("a1", "ok", False), ("a2", "limit", True)):
    d = mk("sport", name, {"product.json": {"kind": "topic", "name": "T", "price": 0}},
           {"caption": "c", "hashtags": [], "segments": [{"kind": "product", "line": "x"}]}, approved=False)
    mode["create"] = answer
    demo.approve(d)
    assert d.exists() is kept, name
    assert (video_paths.find_archived(name) / "_buffer.json").is_file()
mode["create"] = "ok"
n = len(creates())
d = mk("sport", "skip", {"product.json": {"kind": "topic", "name": "T", "price": 0}},
       {"caption": "c", "hashtags": [], "segments": []}, approved=False)
demo.publish(d, bp._read(d / "script.json"), bp._read(d / "product.json"))   # --skip-approval path
assert len(creates()) == n

# travel.approve / exercise.finish: same rule, with their own checks stubbed (no fonts, no render)
import exercise  # noqa: E402
import travel  # noqa: E402

topic_data = {"question": "q", "destination": "vn", "profile_snapshot": {}}
travel._load_dir = lambda d: (topic_data, bp._read(d / "script.json"), [])
travel.missing_scenes = travel.unconfirmed_scenes = travel.pending_claims = lambda *a: []
travel.uses_subjects = lambda *a: True
travel.check_script = travel.stale_facts = lambda *a, **k: []
travel._set_sheet_status = lambda *a, **k: None
travel.write_post_kit = lambda d, *a: (d / "post.txt").write_text("=== CAPTION (copy) ===\nHi\n", encoding="utf-8")
exercise.render = lambda script, d: str(d / "video.mp4")
exercise.mark_done = lambda *a: None
exercise.write_post_kit = lambda d, script: (d / "post.txt").write_text("x", encoding="utf-8")
demo.approval_step = lambda *a: True
ex_script = {"series_id": "b", "series_title": "B", "item": 1, "caption": "c", "hashtags": [], "segments": []}
for answer, kept in (("ok", False), ("limit", True)):
    mode["create"] = answer
    d = mk("travel", "tv_" + answer, {"topic.json": {}}, {"segments": []}, approved=False)
    assert travel.approve(d) == 0 and d.exists() is kept, answer
    d = mk("sport", "ex_" + answer, {}, ex_script, approved=False)
    exercise.finish(d, dict(ex_script), skip_approval=False)
    assert d.exists() is kept, answer
mode["create"] = "ok"
n = len(creates())
exercise.finish(mk("sport", "ex_skip", {}, ex_script, approved=False), dict(ex_script), skip_approval=True)
assert len(creates()) == n

# Studio API
httpx.Client = real_client
from fastapi.testclient import TestClient  # noqa: E402

from app.api import studio  # noqa: E402
from app.creator_main import app  # noqa: E402

web = TestClient(app, base_url="http://127.0.0.1:8000")
H = {"X-Studio": "1"}
started = []
studio._start_job = lambda action, folder, args, before=None: started.append((action, folder.name, args)) or {"state": "running"}
url = "/api/studio/videos/%s/buffer"
assert web.post(url % "ex").status_code == 403
assert web.post(url % "p", headers=H).status_code == 409        # product
assert web.post(url % "draft", headers=H).status_code == 409    # not approved
assert web.post(url % "t", headers=H).status_code == 409        # already queued
assert started == [] and web.post(url % "ex", headers=H).status_code == 200
bp._save_state(ex, state="submitting")
assert web.post(url % "ex", headers=H).status_code == 409
assert web.post(url % "ex", headers=H, json={"force": True}).status_code == 200
assert started == [("buffer", "ex", ["--buffer"]), ("buffer", "ex", ["--buffer-force", "--buffer"])]
assert web.get("/api/studio/videos/t").json()["buffer"]["state"] == "queued"
assert web.get("/api/studio/videos/a1").json()["buffer"]["state"] == "queued"   # archived record
assert web.get("/api/studio/videos/p").json()["buffer"]["eligible"] is False
os.environ["BUFFER_API_KEY"] = ""
assert web.post(url % "ex", headers=H).status_code == 409
print("OK buffer")
