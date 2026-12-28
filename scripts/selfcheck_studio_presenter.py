"""Self-check of the Studio API for the AI presenter (DR-0025 task 8): GET /presenters, PUT presenter,
estimate (own lock, 30 s), paid job route, ai_label_ack, claims, X-Studio, path traversal, no secret in answers.
demo.py is replaced by a fake script: no Hedra / Gemini / Groq / Drive / Sheet.
Usage: .venv/bin/python scripts/selfcheck_studio_presenter.py"""
import hashlib
import json
import os
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))
T = Path(tempfile.mkdtemp(prefix="presenter_studio_")).resolve()
SECRET = "SECRET-HEDRA-KEY-123"
ARGS = T / "fake_args.log"
ARGS.write_text("")
os.environ.update(VIDEO_ROOT=str(T / "vr"), STORAGE_PATH=str(T / "storage"), PRESENTER_DIR=str(T / "nd"),
                  PRESENTER_CONTENT_DIR=str(T / "content"), PRESENTER_LIPSYNC="none", HEDRA_API_KEY=SECRET, FAKE_ARGS=str(ARGS),
                  SCRIPT_REVIEW_AGENT="", GEMINI_API_KEY="", GROQ_API_KEY="", DRIVE_FOLDER_ID="", BUFFER_API_KEY="", SPREADSHEET_ID="")

from fastapi import FastAPI  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from PIL import Image  # noqa: E402
from app.api import studio  # noqa: E402

FAKE = T / "fake_demo.py"
FAKE.write_text('''
import json, os, sys, time
a = sys.argv[1:]
mode = os.environ.get("FAKE_MODE", "ok")
if os.environ.get("FAKE_ARGS"):
    open(os.environ["FAKE_ARGS"], "a").write(json.dumps(a) + "\\n")
if "--estimate" in a:
    print("HEDRA SECRET ON STDERR", os.environ.get("HEDRA_API_KEY"), file=sys.stderr)   # Studio drops estimate stderr
    if mode == "slow":
        time.sleep(60)
    if mode == "e13":
        sys.exit(13)
    if mode == "off":
        print(json.dumps({"status": "off"})); sys.exit(0)
    if mode == "budget":
        print(json.dumps({"status": "budget", "estimate_usd": 3.5, "remaining_usd": 1.25, "need": 3})); sys.exit(0)
    print("some log line")
    if mode == "needs_render":
        print(json.dumps({"status": "needs_render"})); sys.exit(0)
    print(json.dumps({"status": "estimate", "estimate_usd": 0.5, "remaining_usd": 8.2, "need": 2, "resume": 0, "seconds": 7.5,
                      "record": {"keys": ["k1", "k2"], "usd": 0.5, "at": "2026-01-01T00:00:00Z"}}))
elif "--presenter-lipsync" in a:
    if mode == "e13":
        sys.exit(13)
    for k in (1, 2, 3):
        print(f"[LIPSYNC_PROGRESS] {k}/3", flush=True)
        time.sleep(1.0)
    if mode in ("e14", "e15"):
        sys.exit(int(mode[1:]))
    if mode != "norebuild":
        print("[LIPSYNC_REBUILT] video.mp4 da dung lai")
elif "--approve" in a:
    print("approved")
''', encoding="utf-8")
studio.DEMO = FAKE
app = FastAPI()
app.include_router(studio.router)
c = TestClient(app, base_url="http://127.0.0.1")
H = {"X-Studio": "1"}
fails = []


def check(name, cond, extra=""):
    print(("ok   " if cond else "FAIL ") + name + (f"  {extra}" if not cond and extra else ""))
    if not cond:
        fails.append(name)


# ---- fake character + image
(T / "nd" / "p-test").mkdir(parents=True)
(T / "content").mkdir()
img_path = T / "nd" / "p-test" / "a.png"
Image.new("RGB", (400, 700), (200, 120, 90)).save(img_path)
sha = hashlib.sha256(img_path.read_bytes()).hexdigest()
(T / "content" / "p-test.json").write_text(json.dumps({
    "id": "p-test", "name": "Nguoi dan thu", "role": "Dan chuyen", "gender": "male", "age_group": "young",
    "applies_to": ["product", "travel"],
    "images": [{"file": "a.png", "sha256": sha, "crop": [50, 50, 250, 250], "portrait": [0, 0, 252, 448], "mouth": [100, 100, 150, 130]}],
    "default_image": 0}), encoding="utf-8")
(T / "content" / "broken.json").write_text("{not json", encoding="utf-8")


def mk(name, kind="product", **script_extra):
    d = T / "vr" / kind / name
    d.mkdir(parents=True)
    (d / "video.mp4").write_bytes(b"x")
    (d / ("topic.json" if kind == "travel" else "product.json")).write_text(json.dumps({"price": 100000, "kind": "travel" if kind == "travel" else "product"}), encoding="utf-8")
    script = {"segments": [{"kind": "hook", "line": "Xin chao", "audio_line": "Xin chao"},
                           {"kind": "cta", "line": "Mua ngay", "audio_line": "Mua ngay"}],
              "voice_persona": "nam_bac", "hook": "h", "caption": "c", "hashtags": ["#a"]}
    script.update(script_extra)
    (d / "script.json").write_text(json.dumps(script), encoding="utf-8")
    return d


def script_of(d):
    return json.loads((d / "script.json").read_text(encoding="utf-8"))


def wait_job(limit=15):
    end = time.time() + limit
    while time.time() < end:
        j = c.get("/api/studio/job").json()
        if j.get("state") != "running":
            return j
        time.sleep(0.2)
    return {"state": "timeout"}


# ---- GET /presenters
r = c.get("/api/studio/presenters?kind=product")
d = r.json()
check("GET /presenters 200, one valid character (broken JSON skipped)", r.status_code == 200 and [p["id"] for p in d["presenters"]] == ["p-test"], r.text)
check("GET /presenters: image ok + preview url", d["presenters"][0]["images"][0]["ok"] is True and d["presenters"][0]["images"][0]["preview_url"].endswith("/p-test/image/0"))
check("GET /presenters: lipsync off by default", d["lipsync_available"] is False)
check("GET /presenters kind=topic filters out", c.get("/api/studio/presenters?kind=topic").json()["presenters"] == [])
check("GET /presenters bad kind 400", c.get("/api/studio/presenters?kind=zzz").status_code == 400)
check("GET /presenters does not return file names / hashes", sha not in r.text and "a.png" not in r.text)
r = c.get("/api/studio/presenters/p-test/image/0")
im = Image.open(__import__("io").BytesIO(r.content)) if r.status_code == 200 else None
check("preview is a small JPEG", r.status_code == 200 and r.headers["content-type"] == "image/jpeg" and im.size == (160, 160))
for bad in ("/api/studio/presenters/p-test/image/1", "/api/studio/presenters/p-test/image/-1", "/api/studio/presenters/nope/image/0",
            "/api/studio/presenters/..%2f..%2fetc/image/0", "/api/studio/presenters/p-test%2f..%2fp-test/image/0",
            "/api/studio/presenters/P-TEST/image/0"):
    check(f"preview 404/422 for {bad}", c.get(bad).status_code in (404, 422))
img_path.write_bytes(img_path.read_bytes() + b"tamper")
check("preview 404 when the image hash no longer matches", c.get("/api/studio/presenters/p-test/image/0").status_code == 404)
check("list marks tampered image not ok", c.get("/api/studio/presenters?kind=product").json()["presenters"][0]["images"][0]["ok"] is False)
img_path.write_bytes(img_path.read_bytes()[:-6])
check("preview works again after restore", c.get("/api/studio/presenters/p-test/image/0").status_code == 200)
os.symlink("/etc/hostname", T / "nd" / "p-test" / "link.png") if Path("/etc/hostname").exists() else None

# ---- PUT presenter
v1 = mk("20260101_000001_a")
URL = "/api/studio/videos/20260101_000001_a"
body = {"presenter": {"id": "p-test", "image": 0, "layout": "xen_ke", "position": "auto", "on": True}}
check("PUT without X-Studio -> 403", c.put(URL, json=body).status_code == 403)
check("POST estimate without X-Studio -> 403", c.post(URL + "/presenter/estimate").status_code == 403)
check("POST lipsync without X-Studio -> 403", c.post(URL + "/presenter/lipsync", json={"confirm": True}).status_code == 403)
for name, p in {"unknown id": {**body["presenter"], "id": "nope"}, "id with ..": {**body["presenter"], "id": "../x"},
                "image out of range": {**body["presenter"], "image": 5}, "negative image": {**body["presenter"], "image": -1},
                "bad layout": {**body["presenter"], "layout": "full"}, "bad position": {**body["presenter"], "position": "bottom"},
                "no id": {**body["presenter"], "id": None}}.items():
    r = c.put(URL, json={"presenter": p}, headers=H)
    check(f"PUT presenter {name} -> 400", r.status_code == 400, r.text)
check("rejected PUT wrote nothing", "presenter" not in script_of(v1))
r = c.put(URL, json=body, headers=H)
check("PUT presenter ok -> needs_render + setting", r.status_code == 200 and script_of(v1)["presenter"]["id"] == "p-test" and script_of(v1)["needs_render"] is True, r.text)
check("detail.presenter.setting returned", r.json()["presenter"]["on"] is True and r.json()["presenter"]["name"] == "Nguoi dan thu")
check("voice male + presenter male = no mismatch", r.json()["presenter"]["voice_mismatch"] is False)
s = script_of(v1); s["needs_render"] = False; (v1 / "script.json").write_text(json.dumps(s), encoding="utf-8")
c.put(URL, json=body, headers=H)
check("same presenter again does not ask for a rebuild", script_of(v1).get("needs_render") is False)
r = c.put(URL, json={"presenter": {"on": False}}, headers=H)
check("on=false turns it off (needs rebuild)", script_of(v1)["presenter"]["on"] is False and script_of(v1)["needs_render"] is True and r.json()["presenter"]["on"] is False)
r = c.put("/api/studio/videos/..%2f..", json=body, headers=H)
check("PUT folder with ../ -> 404", r.status_code == 404)
tv = mk("20260101_000002_t", "travel")
r = c.put("/api/studio/videos/20260101_000002_t", json={"presenter": {**body["presenter"], "layout": "goc"}}, headers=H)
check("travel video accepts presenter (applies_to travel)", r.status_code == 200 and script_of(tv)["presenter"]["layout"] == "goc", r.text)
topic_ok = mk("20260101_000003_p")
(topic_ok / "product.json").write_text(json.dumps({"kind": "topic", "price": 0}), encoding="utf-8")
r = c.put("/api/studio/videos/20260101_000003_p", json=body, headers=H)
check("topic video + character not for topic -> 400", r.status_code == 400, r.text)
old = mk("20260101_000004_old")
check("old folder without presenter fields: detail has presenter.on False", c.get("/api/studio/videos/20260101_000004_old").json()["presenter"]["on"] is False)
# travel: script.json keeps the voice NAME; the gender comes from the folder's profile snapshot (reviewer 5)
trv = mk("20260101_000006_tv", "travel", voice="en-US-GuyNeural", presenter={**body["presenter"]})
(trv / "topic.json").write_text(json.dumps({"price": 0, "kind": "travel", "profile_snapshot": {"audience": {"voices": {"edge": {
    "male": {"voice": "en-US-GuyNeural"}, "female": {"voice": "en-US-JennyNeural"}}}}}}), encoding="utf-8")
dt = c.get("/api/studio/videos/20260101_000006_tv").json()["presenter"]
check("travel male voice + male presenter: no mismatch, voice known", dt["voice_mismatch"] is False and dt["voice_unknown"] is False, str(dt))
s = script_of(trv); s["voice"] = "en-US-JennyNeural"; (trv / "script.json").write_text(json.dumps(s), encoding="utf-8")
dt = c.get("/api/studio/videos/20260101_000006_tv").json()["presenter"]
check("travel female voice + male presenter -> voice_mismatch", dt["voice_mismatch"] is True, str(dt))
s["voice"] = "xx-XX-Other"; (trv / "script.json").write_text(json.dumps(s), encoding="utf-8")
dt = c.get("/api/studio/videos/20260101_000006_tv").json()["presenter"]
check("travel unknown voice -> voice_unknown, no corner-circle label / button", dt["voice_unknown"] is True and dt["fallback_goc"] is False and dt["missing"] == 0, str(dt))
mis = mk("20260101_000005_f", voice_persona="nu_nam", presenter={**body["presenter"]})
check("female voice + male presenter -> voice_mismatch", c.get("/api/studio/videos/20260101_000005_f").json()["presenter"]["voice_mismatch"] is True)

# ---- estimate
v7 = mk("20260101_000040_o", presenter={"id": "p-test", "image": 0, "layout": "xen_ke", "position": "auto", "on": True})
v2 = mk("20260101_000010_e", presenter={**body["presenter"]})
URL2 = "/api/studio/videos/20260101_000010_e"
r = c.post(URL2 + "/presenter/estimate", headers=H)
check("estimate refused when lip-sync is off (no key / none)", r.status_code == 409 and "ô góc" in r.json()["detail"], r.text)
os.environ["PRESENTER_LIPSYNC"] = "hedra"
check("lipsync_available true with hedra + key", c.get("/api/studio/presenters").json()["lipsync_available"] is True)
r = c.post(URL2 + "/presenter/estimate", headers=H)
j = r.json()
check("estimate ok", r.status_code == 200 and j["state"] == "ready" and j["usd"] == 0.5 and j["remaining_usd"] == 8.2 and j["need"] == 2, r.text)
check("estimate saved in script.json as the record {keys} of demo.py", script_of(v2)["presenter_estimate"]["usd"] == 0.5 and script_of(v2)["presenter_estimate"]["keys"] == ["k1", "k2"])
check("estimate did not take the job slot", c.get("/api/studio/job").json().get("state") in ("idle", "done", "error"))
s = script_of(v2)
s["presenter_pieces"] = [{"scene": 0, "mode": "full", "seconds": 3.0, "key": "k1"}, {"scene": 1, "mode": "split", "seconds": 1.5, "key": "k2"}]
(v2 / "script.json").write_text(json.dumps(s), encoding="utf-8")
est = c.get(URL2).json()["presenter"]["estimate"]
check("detail shows the fresh estimate (missing keys = the record's keys)", est and est["usd"] == 0.5 and est["remaining_usd"] == 8.2, str(est))
s["presenter_pieces"][1]["key"] = "k9"   # the audio of that piece changed: other key, the old price no longer applies
(v2 / "script.json").write_text(json.dumps(s), encoding="utf-8")
check("a different missing key set makes the stored estimate stale", c.get(URL2).json()["presenter"]["estimate"] is None)
s["presenter_pieces"][1]["key"] = "k2"; (v2 / "script.json").write_text(json.dumps(s), encoding="utf-8")
os.environ["FAKE_MODE"] = "needs_render"
r = c.post(URL2 + "/presenter/estimate", headers=H)
check("estimate answers needs_render (Gemini audio not clean) -> 409 'Dựng lại video trước'", r.status_code == 409 and "Dựng lại video" in r.json()["detail"], r.text)
os.environ["FAKE_MODE"] = "ok"
os.environ["FAKE_MODE"] = "budget"
j = c.post(URL2 + "/presenter/estimate", headers=H).json()
check("budget state with Vietnamese message", j["state"] == "budget" and "ngân sách" in j["message"] and "1.25" in j["message"], str(j))
os.environ["FAKE_MODE"] = "off"
j = c.post(URL2 + "/presenter/estimate", headers=H).json()
check("off state", j["state"] == "off" and "ô góc" in j["message"], str(j))
os.environ["FAKE_MODE"] = "e13"
r = c.post(URL2 + "/presenter/estimate", headers=H)
check("exit 13 -> 409 'bấm Dựng lại video trước'", r.status_code == 409 and "Dựng lại video" in r.json()["detail"], r.text)
studio.ESTIMATE_TIMEOUT_S = 1
os.environ["FAKE_MODE"] = "slow"
t0 = time.time()
r = c.post(URL2 + "/presenter/estimate", headers=H)
check("slow estimate is cut at the timeout (504)", r.status_code == 504 and time.time() - t0 < 10, r.text)
check("estimate lock released after timeout", not studio._estimate_lock.locked())
studio.ESTIMATE_TIMEOUT_S = 30
os.environ["FAKE_MODE"] = "ok"
s = script_of(v2); s["needs_render"] = True; (v2 / "script.json").write_text(json.dumps(s), encoding="utf-8")
check("estimate refused while needs_render", c.post(URL2 + "/presenter/estimate", headers=H).status_code == 409)
s["needs_render"] = False; s["stage"] = "script_review"; (v2 / "script.json").write_text(json.dumps(s), encoding="utf-8")
check("estimate refused while staged (409)", c.post(URL2 + "/presenter/estimate", headers=H).status_code == 409)
s.pop("stage"); (v2 / "script.json").write_text(json.dumps(s), encoding="utf-8")
studio._estimate_lock.acquire()
r = c.post(URL2 + "/presenter/estimate", headers=H)
studio._estimate_lock.release()
check("second estimate at the same time -> 409 busy", r.status_code == 409 and "Đang ước giá" in r.json()["detail"], r.text)
nopres = mk("20260101_000011_n")
check("estimate refused when no presenter is chosen", c.post("/api/studio/videos/20260101_000011_n/presenter/estimate", headers=H).status_code == 409)

# ---- lipsync job
check("lipsync without confirm -> 400", c.post(URL2 + "/presenter/lipsync", json={}, headers=H).status_code == 400)
check("lipsync with confirm but no price seen -> 400 (confirm is tied to the shown amount)", c.post(URL2 + "/presenter/lipsync", json={"confirm": True}, headers=H).status_code == 400)
check("lipsync with a negative price -> 422/400", c.post(URL2 + "/presenter/lipsync", json={"confirm": True, "usd": -1}, headers=H).status_code in (400, 422))
check("lipsync with no presenter -> 409", c.post("/api/studio/videos/20260101_000011_n/presenter/lipsync", json={"confirm": True, "usd": 0.5}, headers=H).status_code == 409)
r = c.post(URL2 + "/presenter/lipsync", json={"confirm": True, "usd": 0.5}, headers=H)
check("lipsync starts a job", r.status_code == 200 and r.json()["action"] == "presenter_lipsync", r.text)
time.sleep(1.0)   # the fake child writes its argv when it starts
args_seen = [json.loads(l) for l in ARGS.read_text().splitlines()]
check("demo.py got --max-usd with the confirmed price before --presenter-lipsync",
      any(a[:2] == ["--max-usd", "0.5000"] and a[2] == "--presenter-lipsync" for a in args_seen), str(args_seen))
check("second job at once -> 409", c.post(URL2 + "/presenter/lipsync", json={"confirm": True, "usd": 0.5}, headers=H).status_code == 409)
check("PUT during the job -> 409", c.put(URL2, json={"hook": "x"}, headers=H).status_code == 409)
time.sleep(0.9)
j = c.get("/api/studio/job").json()
check("progress k/n shown while running", j["state"] == "running" and j["progress"] and j["progress"]["total"] == 3 and j["progress"]["done"] >= 1, str(j))
os.environ["FAKE_MODE"] = "ok"
r = c.post(URL2 + "/presenter/estimate", headers=H)
check("estimate of the SAME folder refused while its job runs (nobody else writes audio/script.json)", r.status_code == 409, r.text)
r = c.post("/api/studio/videos/20260101_000040_o/presenter/estimate", headers=H)
check("estimate of ANOTHER folder allowed while a job runs (own slot)", r.status_code == 200, r.text)
j = wait_job()
check("job done, progress 3/3, rebuilt (video.mp4 is the new one)", j["state"] == "done" and j["progress"] == {"done": 3, "total": 3} and j["rebuilt"] is True, str(j))
os.environ["FAKE_MODE"] = "norebuild"
c.post(URL2 + "/presenter/lipsync", json={"confirm": True, "usd": 0.5}, headers=H)
j = wait_job()
check("done without [LIPSYNC_REBUILT] -> rebuilt False (Studio must not say 'xong')", j["state"] == "done" and j["rebuilt"] is False, str(j))
for mode, kind in (("e14", "lipsync_rebuild"), ("e15", "price_changed")):
    os.environ["FAKE_MODE"] = mode
    c.post(URL2 + "/presenter/lipsync", json={"confirm": True, "usd": 0.5}, headers=H)
    j = wait_job()
    check(f"exit {mode[1:]} -> error_kind {kind}", j["state"] == "error" and j["error_kind"] == kind, str(j))
os.environ["FAKE_MODE"] = "e13"
c.post(URL2 + "/presenter/lipsync", json={"confirm": True, "usd": 0.5}, headers=H)
j = wait_job()
check("exit 13 -> error_kind unvoiced", j["state"] == "error" and j["error_kind"] == "unvoiced", str(j))
os.environ["FAKE_MODE"] = "ok"

# ---- approve: ai_label_ack + claims
v3 = mk("20260101_000020_a", presenter={**body["presenter"]})
URL3 = "/api/studio/videos/20260101_000020_a"
r = c.post(URL3 + "/approve", headers=H)
check("approve without ai_label_ack -> 409", r.status_code == 409 and "Nội dung do AI tạo" in r.json()["detail"], r.text)
r = c.post(URL3 + "/approve", json={"ai_label_ack": False}, headers=H)
check("approve ai_label_ack=false -> 409", r.status_code == 409)
check("approve needs X-Studio", c.post(URL3 + "/approve", json={"ai_label_ack": True}).status_code == 403)
s = script_of(v3); s["presenter_claims"] = [{"scene": 0, "sid": "s1", "match": "mình đã dùng", "sentence": "Mình đã dùng rồi"}]
(v3 / "script.json").write_text(json.dumps(s), encoding="utf-8")
d3 = c.get(URL3).json()["presenter"]
check("claims shown (scene is 1-based)", d3["claims"] == [{"scene": 1, "sentence": "Mình đã dùng rồi"}], str(d3))
r = c.post(URL3 + "/approve", json={"ai_label_ack": True}, headers=H)
check("approve with claims -> 409 even with the tick", r.status_code == 409 and "trải nghiệm" in r.json()["detail"], r.text)
s.pop("presenter_claims"); (v3 / "script.json").write_text(json.dumps(s), encoding="utf-8")
r = c.post(URL3 + "/approve", json={"ai_label_ack": True}, headers=H)
check("approve with ack and no claims -> job starts", r.status_code == 200 and r.json()["action"] == "approve", r.text)
wait_job()
v4 = mk("20260101_000021_b")
r = c.post("/api/studio/videos/20260101_000021_b/approve", headers=H)
check("approve without presenter needs no tick (old behaviour)", r.status_code == 200, r.text)
wait_job()
v5 = mk("20260101_000022_c", presenter={**body["presenter"], "on": False})
r = c.post("/api/studio/videos/20260101_000022_c/approve", headers=H)
check("presenter.on=false needs no tick", r.status_code == 200, r.text)
wait_job()

# ---- fallback label: xen_ke without clips
v6 = mk("20260101_000030_g", presenter={**body["presenter"]}, presenter_pieces=[{"scene": 0, "mode": "full", "seconds": 3.0, "key": "k" * 16},
                                                                          {"scene": 1, "mode": "split", "seconds": 1.5, "key": "j" * 16}])
d6 = c.get("/api/studio/videos/20260101_000030_g").json()["presenter"]
check("no cache files -> fallback_goc + missing 2/2", d6["fallback_goc"] is True and d6["missing"] == 2 and d6["total"] == 2, str(d6))
cache = T / "nd" / "_cache"
cache.mkdir(parents=True)
(cache / ("j" * 16 + ".mp4")).write_bytes(b"clip")
d6 = c.get("/api/studio/videos/20260101_000030_g").json()["presenter"]
check("hook missing but other piece cached -> still goc, missing 1", d6["fallback_goc"] is True and d6["missing"] == 1, str(d6))
(cache / ("k" * 16 + ".mp4")).write_bytes(b"clip")
d6 = c.get("/api/studio/videos/20260101_000030_g").json()["presenter"]
check("all cached -> no fallback, 0 missing", d6["fallback_goc"] is False and d6["missing"] == 0, str(d6))
s = script_of(v6); s["presenter"]["layout"] = "goc"; (v6 / "script.json").write_text(json.dumps(s), encoding="utf-8")
check("layout goc -> never 'fallback' label", c.get("/api/studio/videos/20260101_000030_g").json()["presenter"]["fallback_goc"] is False)

# ---- C-0025-9: nothing from the environment / demo stderr in any answer
dump = json.dumps([c.get(URL2).json(), c.get("/api/studio/job").json(), c.get("/api/studio/presenters").json()])
check("no HEDRA key in any answer", SECRET not in dump)
check("studio.py never imports presenter_lipsync (no paid call from the API process)", "import presenter_lipsync" not in (ROOT / "backend/app/api/studio.py").read_text(encoding="utf-8"))

print("\n" + ("ALL OK" if not fails else f"{len(fails)} FAIL: {fails}"))
sys.exit(1 if fails else 0)
