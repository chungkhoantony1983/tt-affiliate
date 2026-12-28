"""Self-check of the Studio "new travel question" form (DR-0028, issue #136): GET /travel-options and
POST /create-travel without a row. A fake demo.py records its arguments: no Groq, Gemini, Drive or Sheet.
Usage: .venv/bin/python scripts/selfcheck_studio_travel_create.py   (prints OK lines or the failed assert)
"""
import json
import os
import shutil
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "backend"))

T = Path(tempfile.mkdtemp(prefix="travel_create_check_")).resolve()
os.environ.update(VIDEO_ROOT=str(T / "vr"), STORAGE_PATH=str(T / "storage"))
for k in ("GEMINI_API_KEY", "DRIVE_FOLDER_ID", "BUFFER_API_KEY", "SPREADSHEET_ID", "GROQ_API_KEY", "SCRIPT_REVIEW_AGENT",
          "TRAVEL_DESTINATION", "TRAVEL_AUDIENCE", "TRAVEL_PROFILE_DIR"):
    os.environ[k] = ""

FAKE = T / "fake" / "demo.py"
FAKE.parent.mkdir()
FAKE.write_text('''import json, os, sys, time
open(os.environ["FAKE_ARGS"], "a").write(json.dumps(sys.argv[1:]) + "\\n")
time.sleep(float(os.environ.get("FAKE_SECS", "0")))
''', encoding="utf-8")
ARGS = T / "args.jsonl"
os.environ["FAKE_ARGS"] = str(ARGS)

from fastapi.testclient import TestClient  # noqa: E402
from app.api import studio  # noqa: E402
from app.creator_main import app  # noqa: E402
import travel  # noqa: E402  (only its CSV reader: what demo.py will actually read)

studio.DEMO = FAKE
client = TestClient(app, base_url="http://127.0.0.1:8000")
HDR = {"X-Studio": "1"}
LOGS = studio._logs_root()
GOOD = {"question": "Do Canadians need a visa for Vietnam?", "pillar": "prep",
        "source_urls": "https://travel.gc.ca/destinations/vietnam"}
BLOCKED = "https://travel.state.gov/vietnam"
MANUAL = f'US citizens need a visa | U.S. citizens "need" a visa, always. | {BLOCKED}'


def post(body, headers=HDR):
    return client.post("/api/studio/create-travel", json=body, headers=headers)


def csvs() -> list:
    return sorted(LOGS.glob("travel-input-*.csv"))


def calls() -> list:
    return [json.loads(x) for x in ARGS.read_text().splitlines()] if ARGS.is_file() else []


def wait_idle():
    for _ in range(100):
        if client.get("/api/studio/job").json()["state"] != "running":
            return
        time.sleep(0.1)
    raise AssertionError("job did not finish")


def rejected(body, needle=""):
    r = post(body)
    assert r.status_code == 400 and needle in r.json()["detail"], (body, r.status_code, r.text)


try:
    o = client.get("/api/studio/travel-options").json()
    assert not o["warnings"], o["warnings"]
    assert {"code": "vn", "name": "Việt Nam"} in o["destinations"] and o["defaults"] == {"destination": "vn", "audience": "en-us"}
    assert len(o["pillars"]) == 5 and all(p["name"] for p in o["pillars"]) and o["sources"]["vn"]
    print("OK options")

    rejected({**GOOD, "row": 5}, "Chỉ chọn một cách")
    for q in ("", "too short", "x" * 201, "Do I need a visa\nfor Vietnam?"):
        rejected({**GOOD, "question": q}, "Câu hỏi")
    for url in ("http://vietnam.travel/x", "https://evilvietnam.travel/x", "https://vietnam.travel@evil.com/x",
                "https://vietnam.travel:8443/x", "javascript:alert(1)"):
        rejected({**GOOD, "source_urls": url}, "danh sách nguồn")
    rejected({**GOOD, "source_urls": BLOCKED}, "chặn máy tải")
    rejected({**GOOD, "source_urls": ""}, "Cần ít nhất một")
    rejected({**GOOD, "facts_manual": f"ok line | a long enough quote | {BLOCKED}\nonly | two"}, "dòng 2")
    for key, value in (("destination", "../x"), ("audience", "EN US"), ("pillar", "budget"),
                       ("series", "khong-co"), ("hook_style", "bold")):
        rejected({**GOOD, key: value})
    assert post(GOOD, headers={}).status_code == 403
    assert not csvs() and not calls()
    print("OK rejected input writes nothing and starts nothing")

    LOGS.mkdir(parents=True, exist_ok=True)
    old, recent = LOGS / "travel-input-old.csv", LOGS / "travel-input-recent.csv"
    for f, days in ((old, 8), (recent, 1)):
        f.write_text("x")
        os.utime(f, (time.time() - days * 86400,) * 2)
    r = post({**GOOD, "notes": "line 1\r\nline 2, with \"quotes\"", "facts_manual": MANUAL})
    assert r.status_code == 200 and r.json()["action"] == "create", r.text
    wait_idle()
    assert not old.exists() and recent.exists()
    recent.unlink()
    [path] = csvs()
    assert calls()[-1] == ["--travel", "--csv", str(path)], calls()
    [row] = travel._csv_rows(str(path))
    assert row["question"] == GOOD["question"] and row["status"] == "" and row["destination"] == "vn"
    assert row["audience"] == "en-us" and row["facts_manual"] == MANUAL and row["notes"] == 'line 1\nline 2, with "quotes"'
    print("OK form → one-row CSV → demo.py --travel --csv; old CSVs removed")

    assert post({**GOOD, "source_urls": "", "facts_manual": MANUAL}).status_code == 200
    wait_idle()
    print("OK facts_manual alone is enough, also for a blocked domain")

    studio._travel_pending = lambda: [{"_row": 5, "question": "Row question?"}]   # #63 row mode, no real Sheet
    for f in csvs():
        f.unlink()
    assert post({"row": 5}).status_code == 200
    wait_idle()
    assert calls()[-1] == ["--travel", "--sheet", "--sheet-row", "5"] and not csvs(), calls()
    print("OK row mode unchanged")

    os.environ["FAKE_SECS"] = "2"
    before = len(calls())
    with ThreadPoolExecutor(2) as pool:
        codes = sorted(x.status_code for x in pool.map(post, [GOOD, GOOD]))
    assert codes == [200, 409], codes
    kept = {f: f.read_bytes() for f in csvs()}
    assert len(kept) == 1, kept   # the request that got 409 left no file behind
    assert post(GOOD).status_code == 409 and {f: f.read_bytes() for f in csvs()} == kept
    wait_idle()
    assert len(calls()) == before + 1
    print("OK one job at a time")
finally:
    shutil.rmtree(T, ignore_errors=True)
