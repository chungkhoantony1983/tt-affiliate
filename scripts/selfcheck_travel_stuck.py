#!/usr/bin/env python3
"""Self-check of issue #107: a travel row that fails (bad destination, exception...) gets status=error, so the
daily run does not pick it again. No network, no AI. Run: .venv/bin/python scripts/selfcheck_travel_stuck.py"""
import os
import sys
from argparse import Namespace
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import product_sources  # noqa: E402
import travel  # noqa: E402

os.environ["GROQ_API_KEY"] = "x"
travel.log = lambda *_: None
marked = []
travel._set_sheet_status = lambda topic, status, *a, **k: marked.append((topic["question"], topic["destination"], status))


class FakeSheet:
    def __init__(self, *a):
        pass

    def pending(self):
        return [{"question": " Q1 ", "destination": "zz", "audience": "", "status": ""}]


product_sources.TravelSheet = FakeSheet
args = Namespace(sheet="ref", csv=None, tab="Travel", output_dir="/nonexistent-never-created", sheet_row=None,
                 destination="", audience="", refresh_facts=None, render_only=None, approve=None)

rc = travel.main_new(args)   # destination "zz" -> ProfileError (no such profile), returned as status=error
assert rc == 1 and marked == [("Q1", "zz", "error")], (rc, marked)
marked.clear()
travel.run_row = lambda *a, **k: (_ for _ in ()).throw(RuntimeError("boom"))   # unexpected exception path
assert travel.main_new(args) == 1 and marked == [("Q1", "zz", "error")], marked
print("PASS selfcheck_travel_stuck")
