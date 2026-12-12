"""Self-check of Studio list labels (issue #59): "Tải Drive lỗi" marker and "Chỉ xem lại" for old travel folders.
Fake folders in a temp dir, no Groq/Gemini/Drive/Sheet. Usage: .venv/bin/python scripts/selfcheck_studio_labels.py"""
import json
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))
T = Path(tempfile.mkdtemp(prefix="labels_check_")).resolve()
os.environ.update(VIDEO_ROOT=str(T / "vr"), STORAGE_PATH=str(T / "storage"))
from app.api import studio  # noqa: E402


def mk(name, travel, subject, post=False, marker=False):
    d = T / name
    d.mkdir()
    seg = {"line": "x", "kind": "answer"}
    if subject:
        seg["subject"] = ["a"]
    (d / "script.json").write_text(json.dumps({"segments": [seg]}), encoding="utf-8")
    (d / ("topic.json" if travel else "product.json")).write_text("{}", encoding="utf-8")
    if post:
        (d / "post.txt").write_text("p", encoding="utf-8")
    if marker:
        (d / "_drive_failed").write_text("err", encoding="utf-8")
    return d


assert studio._label(mk("old_travel", True, False)) == "legacy"
assert studio._label(mk("old_travel_done", True, False, post=True)) == "approved"
assert studio._label(mk("new_travel", True, True)) != "legacy"
assert studio._label(mk("prod", False, False, post=True, marker=True)) == "drive_failed"
assert studio._label(mk("prod_ok", False, False, post=True)) == "approved"
assert studio._label(mk("travel_fail", True, True, post=True, marker=True)) == "drive_failed"
print("OK studio labels")
