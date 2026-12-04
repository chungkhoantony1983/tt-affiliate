#!/usr/bin/env python3
"""Daily travel video job: make 1 video from the Travel tab up to status=review.

Never approves, uploads to Drive or sends to TikTok. Skips when the review queue
is already full, so unapproved videos do not pile up.

    .venv/bin/python scripts/travel_daily.py              # run once now
    .venv/bin/python scripts/travel_daily.py --dry-run    # only report what would run
    .venv/bin/python scripts/travel_daily.py --install    # launchd job, every day 07:00
    .venv/bin/python scripts/travel_daily.py --uninstall
"""
import argparse
import os
import plistlib
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LABEL = "com.tiktok-affiliate.travel-daily"
PLIST = Path.home() / "Library/LaunchAgents" / f"{LABEL}.plist"
LOG_DIR = ROOT / "storage" / "studio-logs"
SCHEDULE_TAB = "Lich dang"
MAX_REVIEW = int(os.environ.get("TRAVEL_DAILY_MAX_REVIEW", "2"))


def notify(text: str) -> None:
    subprocess.run(["osascript", "-e", f'display notification "{text}" with title "Video du lịch"'],
                   check=False)


def install(hour: int) -> None:
    PLIST.parent.mkdir(parents=True, exist_ok=True)
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    with PLIST.open("wb") as f:
        plistlib.dump({
            "Label": LABEL,
            "ProgramArguments": [str(ROOT / ".venv/bin/python"), str(ROOT / "scripts/travel_daily.py")],
            "WorkingDirectory": str(ROOT),
            "StartCalendarInterval": {"Hour": hour, "Minute": 0},  # missed while asleep -> runs on wake
            "StandardOutPath": str(LOG_DIR / "travel-daily-launchd.log"),
            "StandardErrorPath": str(LOG_DIR / "travel-daily-launchd.log"),
        }, f)
    subprocess.run(["launchctl", "unload", str(PLIST)], capture_output=True)
    subprocess.run(["launchctl", "load", str(PLIST)], check=True)
    print(f"Installed {PLIST} (every day {hour:02d}:00)")


def uninstall() -> None:
    subprocess.run(["launchctl", "unload", str(PLIST)], capture_output=True)
    PLIST.unlink(missing_ok=True)
    print(f"Removed {PLIST}")


def mark_schedule(book, question: str, folder: str) -> bool:
    """Set video_folder + status=made on the first planned 'Lich dang' row for this question."""
    try:
        ws = book.worksheet(SCHEDULE_TAB)
    except Exception:
        return False
    values = ws.get_all_values()
    head = values[0]
    q, vf, st = head.index("question"), head.index("video_folder"), head.index("status")
    for i, row in enumerate(values[1:], start=2):
        row += [""] * (len(head) - len(row))
        if row[q].strip() == question.strip() and row[st].strip() in ("", "planned"):
            ws.update_cell(i, vf + 1, folder)
            ws.update_cell(i, st + 1, "made")
            return True
    return False


def todays_posts(book) -> list:
    """'Lich dang' rows planned for today (post_date is a Sheets date serial)."""
    try:
        values = book.worksheet(SCHEDULE_TAB).get_all_values(value_render_option="UNFORMATTED_VALUE")
    except Exception:
        return []
    head = values[0]
    d, t, q, st = (head.index(c) for c in ("post_date", "post_time_vn", "question", "status"))
    today = (datetime.now().date() - datetime(1899, 12, 30).date()).days
    out = []
    for row in values[1:]:
        if len(row) > st and row[d] == today and row[st] != "posted":
            hhmm = row[t] if isinstance(row[t], str) else f"{int(row[t] * 24):02d}:{round(row[t] * 1440) % 60:02d}"
            out.append(f"{hhmm} {row[q]} ({row[st]})")
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--install", action="store_true")
    ap.add_argument("--uninstall", action="store_true")
    ap.add_argument("--hour", type=int, default=7)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    if a.install:
        install(a.hour)
        return 0
    if a.uninstall:
        uninstall()
        return 0

    os.chdir(ROOT)
    sys.path.insert(0, str(ROOT))
    from dotenv import load_dotenv
    load_dotenv(ROOT / ".env")
    from product_sources import TravelSheet

    ref = os.environ.get("SPREADSHEET_ID", "")
    tab = os.environ.get("TRAVEL_TAB", "Travel")
    sheet = TravelSheet(ref, tab)
    in_review = [r for r in sheet.rows if r.get("status", "").strip() == "review"]
    pending = sheet.pending()
    print(f"{datetime.now():%Y-%m-%d %H:%M} review={len(in_review)} pending={len(pending)}")
    for post in todays_posts(sheet.ws.spreadsheet):
        print(f"post today: {post}")
        if not a.dry_run:
            notify(f"Hôm nay đăng: {post[:80]}")
    if len(in_review) >= MAX_REVIEW:
        notify(f"Còn {len(in_review)} video chờ duyệt, hôm nay không làm thêm.")
        print("skip: review queue full")
        return 0
    if not pending:
        notify("Tab Travel hết câu hỏi chưa làm.")
        return 0
    question = pending[0]["question"]
    if a.dry_run:
        print(f"would make: {question}")
        return 0

    LOG_DIR.mkdir(parents=True, exist_ok=True)
    log_path = LOG_DIR / f"travel-daily-{datetime.now():%Y%m%d-%H%M}.log"
    with log_path.open("w") as log:
        rc = subprocess.run([str(ROOT / ".venv/bin/python"), "demo.py", "--travel", "--sheet"],
                            stdout=log, stderr=subprocess.STDOUT).returncode
    out = log_path.read_text(errors="replace")
    m = re.search(r"Studio folder: (\S+)", out)
    if rc != 0 or not m:
        notify(f"Làm video du lịch lỗi, xem {log_path.name}")
        print(f"failed rc={rc}, log {log_path}")
        return 1
    folder = m.group(1)
    marked = mark_schedule(sheet.ws.spreadsheet, question, folder)
    notify(f"Có video chờ duyệt: {question[:60]}")
    print(f"made {folder} (schedule updated: {marked})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
