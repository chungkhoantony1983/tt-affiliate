"""Self-check of the ink figure (DR-0036): every curriculum step has a movement the body can really do. $0, no network."""
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import exercise      # noqa: E402
import ink_figure as ink   # noqa: E402

bad = []


def check(ok: bool, what: str) -> None:
    if not ok:
        bad.append(what)


series_by_id = {s["id"]: s for s in json.loads((ROOT / "content/exercise_curriculum.json").read_text(encoding="utf-8"))["series"]}
for sid, steps in ink.STEPS.items():
    series = series_by_id[sid]
    for name in exercise.ink_names(series):
        stem = Path(name).stem
        view = next((v for v in ink.VIEWS if stem.endswith(f"_{v}")), None)
        check(stem == "backdrop" or (stem[:-len(view) - 1] if view else stem) in steps, f"{sid}: no movement for {name}")

    for step, keys in steps.items():
        check(all(b[0] > a[0] for a, b in zip(keys, keys[1:])), f"{step}: key times must increase")
        for t in np.arange(0, keys[-1][0], .1):
            p, at = ink.pose_at(keys, t), f"{step} at {t:.1f}s"
            j = ink.skeleton(p)
            for c in "lr":
                d, n = p[c + "d"], p[c + "n"]
                check(min(np.linalg.norm(d), np.linalg.norm(n)) > .25, f"{at}: hand {c} flips through nothing, add a key")
                check(np.linalg.norm(np.cross(ink._unit(d), ink._unit(n))) > .3, f"{at}: hand {c} palm along the fingers")
                if p[c + "k"][0] < .01:
                    miss = np.linalg.norm(j[c + "wri"] - p[c + "w"])
                    check(miss < .06, f"{at}: arm {c} is {miss:.2f} m short of its target")
                check(j[c + "ankle"][1] > .05, f"{at}: foot {c} under the floor")
                stretch = np.linalg.norm(j[c + "ankle"] - j[c + "heel"])
                check(stretch < .15, f"{at}: leg {c} does not reach its foot")

frame = np.asarray(ink.draw_frame(ink.pose_at(ink.STEPS["bdc"]["01_3"], 5)))
check(frame.shape == (ink.FIG_H, ink.FIG_W) and frame.min() < 40 and (frame > 250).mean() > .6, "frame is not ink on white")
check((frame[:4] < 200).sum() == 0, "raised hands leave the picture")

for b in list(dict.fromkeys(bad))[:40]:
    print("FAIL", b)
print("OK" if not bad else f"{len(bad)} problem(s)")
sys.exit(bool(bad))
