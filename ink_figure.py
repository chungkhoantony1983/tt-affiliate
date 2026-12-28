"""
Ink line-art figure for the exercise videos (DR-0036): no real person, no AI clip, $0.

A small 3D body (depth buffer in numpy) is posed by inverse kinematics from the keyframes in STEPS and
drawn as black ink lines on white. exercise.py multiplies these clips onto the paper scroll of `backdrop`.

The keyframes follow the approved 'steps' texts in content/exercise_curriculum.json one to one: change a
step there → change its keyframes here. A new series needs its own entry in STEPS.

  python ink_figure.py bdc 02_2 [front|side|back] out.png   # contact sheet of one step, to check a pose

Axes, in metres: x = HIS left (right of the picture in the front view), y = up, z = towards the viewer.
"""
import hashlib
import math
import os
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

FPS = 24
FIG_W, FIG_H = 900, 920      # figure clip, pasted 1:1 on the scroll
SCALE, GROUND = 385, 872     # pixels per metre, y of the floor
TILT = math.radians(9)       # camera looks down a little, so feet and forward punches read
VIEWS = {"front": 0.0, "side": 90.0, "back": 180.0}   # camera yaw: "side" stands at his left
UPPER_ARM, FOREARM, THIGH, SHIN = .29, .26, .44, .43
HEAD = 1.12                  # a little larger than life: the face has to read on a phone
SKIN, CLOTH, HAIR, SHOE, SASH = 1, 2, 3, 4, 5
WASH = np.array([0, 0, 44, 16, 90, 120], dtype=np.float32)   # flat ink wash per material


# ---------------------------------------------------------------------------
# Poses
# ---------------------------------------------------------------------------
# p pelvis · t torso (forward, to his left, twist left) in degrees · h head (yaw left, pitch up) ·
# per side (l/r): w wrist · d finger direction · n palm normal · c curl of three fingers, i of the index ·
# e elbow hint · k hand resting on the thigh (0–1) · f foot (x, lift, z) · y toes turned out · u heel lift, degrees

READY = {
    "p": (0, .935, 0), "t": (0, 0, 0), "h": (0, 0), "eyes": (0,),
    "lw": (.27, .85, .04), "ld": (0, -1, .15), "ln": (-1, 0, 0), "lc": (.25,), "li": (.2,), "le": (.5, 0, -1),
    "lk": (0,), "lf": (.17, 0, 0), "ly": (12,), "lu": (0,),
}


def _mirror_side(pose: dict) -> dict:
    """Left and right swapped."""
    out = {}
    for k, v in pose.items():
        v = v if isinstance(v, tuple) else (v,)
        if k == "p":
            out[k] = (-v[0], v[1], v[2])
        elif k == "t":
            out[k] = (v[0], -v[1], -v[2])
        elif k == "h":
            out[k] = (-v[0], v[1])
        elif k == "eyes":
            out[k] = v
        else:
            side = "r" if k[0] == "l" else "l"
            out[side + k[1]] = (-v[0], v[1], v[2]) if k[1] in "wdnef" else v
    return out


READY.update({k: v for k, v in _mirror_side(READY).items() if k[0] == "r"})


def pose(base: dict = None, both: dict = None, **kw) -> dict:
    """base with changes; `both` holds left-side keys without the side letter, mirrored to the right."""
    out = dict(base or READY)
    if both:
        left = {"l" + k: v for k, v in both.items()}
        out.update(left)
        out.update(_mirror_side(left))
    out.update(kw)
    return {k: tuple(v) if isinstance(v, (tuple, list)) else (v,) for k, v in out.items()}


def _shift(p: dict, dx: float) -> dict:
    """The whole man moved sideways."""
    out = dict(p)
    for k in ("p", "lw", "rw", "lf", "rf"):
        out[k] = (p[k][0] + dx,) + tuple(p[k][1:])
    return out


def _bdc() -> dict:
    m = _mirror_side
    s = {}
    up, down, fwd, inward = (0, 1, 0), (0, -1, 0), (0, 0, 1), (-1, 0, .1)
    s["00"] = [(0, READY), (4, pose(p=(0, .925, 0)))]

    # 1. Two hands hold up the sky
    belly = pose(both=dict(w=(.125, .95, .25), d=inward, n=up, c=0, i=0, e=(1, -.4, -.3)))
    scoop = pose(both=dict(w=(.36, .90, .16), d=(-.2, -1, .5), n=(-.5, .4, .6), c=.1, i=.1, e=(1, 0, -.6)))
    chest = pose(belly, both=dict(w=(.125, 1.21, .25)))
    turn = pose(belly, both=dict(w=(.125, 1.36, .27), n=(0, -.2, 1), e=(1, -.1, -.2)), h=(0, 4))
    brow = pose(belly, both=dict(w=(.125, 1.60, .20), n=(0, 1, .25), e=(1, 0, 0)), h=(0, 12))
    top = pose(belly, both=dict(w=(.115, 1.97, .05), n=up, e=(1, 0, .1)), h=(0, 28), p=(0, .955, 0))
    vee = pose(both=dict(w=(.50, 1.75, .06), d=(.7, .7, 0), n=(.5, -.4, .6), c=.05, i=0, e=(0, -1, -.6)), h=(0, 14))
    wide = pose(both=dict(w=(.70, 1.33, .08), d=(1, 0, .1), n=down, c=.05, i=0, e=(0, -.6, -1)))
    low = pose(both=dict(w=(.46, .97, .16), d=(.4, -1, .3), n=(-.8, 0, .6), c=.1, i=.1, e=(.6, 0, -1)))
    s["01_1"] = [(0, READY), (1.1, scoop), (2.5, belly), (6, belly)]
    s["01_2"] = [(0, belly), (1.7, chest), (2.7, turn), (3.9, brow), (7, brow)]
    s["01_3"] = [(0, brow), (1.8, top), (7, top)]
    s["01_4"] = [(0, top), (1.1, vee), (2.2, wide), (3.2, low), (4.4, belly), (7, belly)]

    # 2. Draw the bow
    horse = dict(f=(.42, 0, 0), y=22)
    stand_r = _shift(READY, -.25)
    step_l = pose(stand_r, p=(-.20, .86, 0), lf=(.20, .07, .02),
                  lw=(.02, 1.02, .24), rw=(-.36, 1.02, .24), ld=(-.6, .5, .4), rd=(.6, .5, .4),
                  ln=(0, 0, -1), rn=(0, 0, -1), lc=0, li=0, rc=0, ri=0, le=(1, -.5, 0), re=(-1, -.5, 0))
    cross = pose(both=dict(horse, w=(-.02, 1.13, .27), d=(-.65, .75, .1), n=(0, .1, -1), c=0, i=0, e=(1, -.6, 0)),
                 p=(0, .72, 0), rw=(.02, 1.11, .21))
    half = pose(cross, lw=(.40, 1.17, .30), ld=(.2, 1, .2), ln=(.9, 0, .4), lc=.85, le=(.3, -1, 0),
                rw=(-.12, 1.15, .24), rd=(1, .1, .1), rn=(0, -.3, -1), rc=.8, ri=.8, re=(-1, 0, .1), h=(35, 0))
    bow = pose(cross, lw=(.715, 1.20, .06), ld=(.12, 1, 0), ln=(1, 0, .1), lc=.9, li=0, le=(0, -1, -.3),
               rw=(-.25, 1.18, .15), rd=(1, .05, .1), rn=(0, -.3, -1), rc=.9, ri=.9, re=(-1, .05, -.1), h=(52, 0))
    look = pose(bow, h=(76, 0), lw=(.725, 1.205, .05), rw=(-.27, 1.18, .14))
    opened = pose(cross, lw=(.62, .98, .15), rw=(-.40, 1.0, .20), ld=(.6, -.6, .3), rd=(.3, -.8, .4),
                  ln=(0, -.3, 1), rn=(0, -.3, 1), le=(0, 0, -1), re=(0, 0, -1), p=(.12, .78, 0))
    gather = pose(_shift(READY, .25), rf=(-.02, .06, .02), p=(.27, .90, 0), lw=(.45, .93, .2), rw=(.05, .93, .2),
                  ld=(-.8, 0, .4), rd=(.8, 0, .4), ln=up, rn=up)
    s["02_1"] = [(0, stand_r), (1.0, step_l), (2.4, cross), (6, cross)]
    s["02_2"] = [(0, cross), (1.5, half), (3.2, bow), (7, bow)]
    s["02_3"] = [(0, bow), (1.3, look), (6, look)]
    s["02_4"] = [(0, look), (1.1, opened), (2.2, gather), (2.9, m(stand_r)), (3.7, m(step_l)), (4.7, m(cross)),
                 (6.0, m(half)), (7.2, m(look)), (9.5, m(look))]

    # 3. One hand holds up the sky, one presses the earth
    bowl = pose(both=dict(w=(.16, .96, .23), d=(-1, 0, .25), n=up, c=.05, i=.05, e=(1, -.3, -.4)))
    part = pose(bowl, lw=(.10, 1.36, .25), ln=(0, -.1, -1), ld=(-1, .25, 0),
                rw=(-.20, .95, .20), rn=(.7, -.1, -.7), rd=(.7, 0, .7))
    lift = pose(bowl, lw=(.20, 1.90, .04), ld=(-1, .05, .1), ln=up, le=(1, 0, .1),
                rw=(-.33, .89, .07), rd=(-.25, .05, 1), rn=down, re=(-1, 0, -.6))
    stretch = pose(lift, lw=(.18, 1.96, .02), rw=(-.32, .85, .05), p=(0, .955, 0))
    s["03_1"] = [(0, READY), (1.1, scoop), (2.4, bowl), (6, bowl)]
    s["03_2"] = [(0, bowl), (1.5, part), (3.3, lift), (7, lift)]
    s["03_3"] = [(0, lift), (1.5, stretch), (4, stretch), (5, lift), (6, stretch)]
    s["03_4"] = [(0, stretch), (1.6, part), (2.7, bowl), (4.0, m(part)), (5.6, m(stretch)), (8.5, m(stretch))]

    # 4. Look back
    turned = pose(both=dict(w=(.37, .89, -.02), d=(.25, -1, 0), n=(.5, 0, 1), c=.05, i=.05, e=(.3, 0, -1)))
    back_l = pose(turned, h=(82, 0))
    s["04_1"] = [(0, READY), (2.4, turned), (6, turned)]
    s["04_2"] = [(0, turned), (2.8, back_l), (7, back_l)]
    s["04_3"] = [(0, back_l), (2.4, turned), (3.4, READY), (6, READY)]
    s["04_4"] = [(0, READY), (1.2, turned), (3.8, m(back_l)), (7, m(back_l))]

    # 5. Sway the head, swing the tail (hips go the other way from the head)
    seat = pose(both=dict(f=(.48, 0, 0), y=28, k=1, d=(-.45, -.5, .7), n=(-.2, -1, -.1), c=.15, i=.1, e=(1, .3, -.3),
                          w=(.36, .76, .2)), p=(0, .66, -.05), t=(8, 0, 0))
    lean_r = pose(seat, p=(.09, .65, -.05), t=(22, -36, 0), h=(0, 0))
    low_mid = pose(seat, p=(0, .64, -.10), t=(58, 0, 0), h=(0, 8))
    lean_l = m(lean_r)
    small_r, small_l = pose(seat, p=(.07, .66, -.05), t=(16, -20, 0)), pose(seat, p=(-.07, .66, -.05), t=(16, 20, 0))
    sit_in = pose(both=dict(f=(.48, 0, 0), y=28), p=(0, .86, 0))
    s["05_1"] = [(0, sit_in), (2.4, seat), (6, seat)]
    s["05_2"] = [(0, seat), (1.5, lean_r), (3.0, low_mid), (4.5, lean_l), (7, lean_l)]
    s["05_3"] = [(0, lean_l), (1.5, small_r), (3.0, small_l), (4.5, small_r), (6, small_l)]
    s["05_4"] = [(0, small_l), (1.2, seat), (2.4, lean_l), (3.9, low_mid), (5.4, lean_r), (6.8, seat), (8.5, seat)]

    # 6. Two hands hold the feet
    front = pose(both=dict(w=(.19, 1.38, .52), d=(0, .1, 1), n=down, c=0, i=0, e=(.5, -1, 0)))
    high = pose(both=dict(w=(.19, 1.93, .02), d=up, n=fwd, c=0, i=0, e=(1, 0, .2)), p=(0, .955, 0))
    press = pose(both=dict(w=(.15, 1.22, .22), d=(-1, 0, .2), n=down, c=0, i=0, e=(1, .1, -.2)))
    behind = pose(both=dict(w=(.22, 1.07, -.15), d=(-.6, -.7, -.1), n=(0, 0, 1), c=0, i=0, e=(.8, .2, -.8)))
    waist = pose(both=dict(w=(.16, .92, -.19), d=(-.1, -1, .05), n=fwd, c=0, i=0, e=(.8, .1, -.8)), t=(8, 0, 0))
    thigh = pose(both=dict(w=(.17, .80, -.10), d=(0, -1, .05), n=fwd, c=0, i=0, e=(.8, .2, -.6)),
                 t=(62, 0, 0), p=(0, .94, -.07))
    calf = pose(both=dict(w=(.24, .55, .09), d=(0, -1, .2), n=(-1, 0, .1), c=0, i=0, e=(.8, .2, -.2)),
                t=(108, 0, 0), p=(0, .94, -.12))
    feet = pose(both=dict(w=(.17, .34, .21), d=(0, -1, .25), n=(0, -.3, -1), c=.05, i=.05, e=(.9, 0, .2)),
                t=(146, 0, 0), p=(0, .94, -.15))
    rise = pose(both=dict(w=(.19, .92, .62), d=(0, .1, 1), n=down, c=0, i=0, e=(.6, -1, 0)), t=(52, 0, 0),
                p=(0, .94, -.08))
    s["06_1"] = [(0, READY), (1.4, front), (2.8, high), (6, high)]
    s["06_2"] = [(0, high), (1.4, press), (2.4, behind), (3.2, waist), (4.6, thigh), (7, thigh)]
    s["06_3"] = [(0, thigh), (1.2, calf), (2.6, feet), (7, feet)]
    s["06_4"] = [(0, feet), (1.8, rise), (3.2, front), (4.5, high), (7, high)]

    # 7. Clench the fists, glare
    fists = pose(both=dict(horse, w=(.235, .89, .06), d=(0, 0, 1), n=up, c=1, i=1, e=(.35, 0, -1)), p=(0, .73, 0))
    punch = pose(fists, lw=(.13, 1.15, .53), ln=down, ld=(0, 0, 1), le=(.6, -1, 0), eyes=1)
    half7 = pose(fists, lw=(.20, 1.02, .30), ln=(-1, 0, 0), eyes=.4)   # the fist turns over on the way out
    spread = pose(punch, lc=0, li=0, ld=(0, .5, 1), ln=(0, -1, .5))
    roll_out = pose(punch, lc=.1, li=.1, ld=(.8, .1, .6), ln=(.2, -.5, .9))
    roll_dn = pose(punch, lc=.3, li=.3, ld=(.1, -.7, .7), ln=(-.6, .5, .5))
    grab = pose(punch, ln=up)
    sit7 = pose(both=dict(horse, c=.6, i=.6), p=(0, .88, 0))
    s["07_1"] = [(0, sit7), (2.4, fists), (6, fists)]
    s["07_2"] = [(0, fists), (1.4, half7), (2.8, punch), (7, punch)]
    s["07_3"] = [(0, punch), (.9, spread), (1.6, roll_out), (2.3, roll_dn), (3.0, grab), (4.6, fists), (7, fists)]
    s["07_4"] = [(0, fists), (1.4, m(half7)), (2.8, m(punch)), (4.6, m(punch)), (5.3, m(spread)), (5.9, m(roll_out)),
                 (6.5, m(roll_dn)), (7.1, m(grab)), (8.4, fists), (9, fists)]

    # 8. Rise on the toes
    close = pose(both=dict(f=(.065, 0, 0), y=6, w=(.235, .87, .03)), p=(0, .95, 0))
    toes = pose(close, both=dict(f=(.065, 0, 0), y=6, u=38, w=(.235, .93, .08)), p=(0, 1.008, .055))
    s["08_1"] = [(0, close), (5, pose(close, p=(0, .943, 0)))]
    s["08_2"] = [(0, close), (1.6, toes), (4.2, toes), (5.2, close), (6, close)]
    s["08_3"] = [(0, toes), (1.8, close), (6, close)]

    def chain(*names, speed=1.0, hold=.8):
        """Several steps in one clip; each step is cut `hold` seconds after its movement ends."""
        out, t = [], 0.0
        for n in names:
            keys = s[n]
            for kt, p in keys[(1 if out else 0):-1] + [(keys[-2][0] + hold, keys[-1][1])]:
                out.append((t + kt / speed, p))
            t = out[-1][0]
        return out

    # NN_flow: the whole move in one go, for the opening and closing scenes
    for nn in sorted({k[:2] for k in s if "_" in k}):
        keys = chain(*sorted(k for k in s if k.startswith(nn + "_")), hold=.6)
        s[f"{nn}_flow"] = [keys[0]] + [(t + 1, p) for t, p in keys]

    s["intro_1"] = chain("01_1", "01_2", "01_3", "01_4", speed=1.5, hold=.3)
    s["intro_2"] = chain("03_1", "03_2", "03_3")
    s["intro_3"] = chain("08_2", "08_2")
    s["intro_4"] = chain("06_1", "06_2", "06_3", "06_4", speed=1.4, hold=.3)
    s["intro_5"] = chain("04_1", "04_2", "04_3", "04_4", speed=1.3)
    s["intro_6"] = chain("02_1", "02_2", "02_3")
    return s


STEPS = {"bdc": _bdc()}


def pose_at(keys: list, t: float) -> dict:
    """Keyframes joined by monotone cubics: no overshoot, no stop at the in-between poses."""
    times = [k[0] for k in keys]
    t = min(max(t, times[0]), times[-1])
    i = min(max(sum(x <= t for x in times) - 1, 0), len(keys) - 2)
    h = times[i + 1] - times[i]
    u = (t - times[i]) / h
    out = {}
    for name in keys[0][1]:
        v = [np.asarray(k[1][name], dtype=float) for k in keys]

        def slope(j):
            if j == 0 or j == len(keys) - 1:
                return np.zeros_like(v[0])
            a = (v[j] - v[j - 1]) / (times[j] - times[j - 1])
            b = (v[j + 1] - v[j]) / (times[j + 1] - times[j])
            with np.errstate(divide="ignore", invalid="ignore"):
                return np.where(a * b > 0, 2 * a * b / (a + b), 0.0)

        m0, m1 = slope(i) * h, slope(i + 1) * h
        out[name] = ((2 * u ** 3 - 3 * u ** 2 + 1) * v[i] + (u ** 3 - 2 * u ** 2 + u) * m0
                     + (3 * u ** 2 - 2 * u ** 3) * v[i + 1] + (u ** 3 - u ** 2) * m1)
    out["p"] = out["p"] + np.array([0, .004 * math.sin(t * 2 * math.pi / 4), 0])   # breathing
    return out


# ---------------------------------------------------------------------------
# Body
# ---------------------------------------------------------------------------

def _unit(v):
    v = np.asarray(v, dtype=float)
    return v / max(np.linalg.norm(v), 1e-9)


def _rot(fwd: float, side: float, yaw: float):
    a, b, c = (math.radians(x) for x in (fwd, side, yaw))
    rx = np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])
    rz = np.array([[math.cos(b), math.sin(b), 0], [-math.sin(b), math.cos(b), 0], [0, 0, 1]])
    ry = np.array([[math.cos(c), 0, math.sin(c)], [0, 1, 0], [-math.sin(c), 0, math.cos(c)]])
    return ry @ rz @ rx


def _ik(a, target, l1: float, l2: float, hint) -> tuple:
    """(middle joint, end) of a two-bone limb from a towards target, bending towards hint."""
    d = np.asarray(target, dtype=float) - a
    dist = min(max(np.linalg.norm(d), abs(l1 - l2) + .02), l1 + l2 - .004)
    d = _unit(d)
    x = (l1 ** 2 - l2 ** 2 + dist ** 2) / (2 * dist)
    side = np.asarray(hint, dtype=float)
    side = side - d * (side @ d)
    if np.linalg.norm(side) < 1e-3:
        side = np.cross(d, (1, 0, 0))
    return a + d * x + _unit(side) * math.sqrt(max(l1 ** 2 - x ** 2, 0)), a + d * dist


def skeleton(p: dict) -> dict:
    """World positions of every joint, plus spine frames."""
    pelvis = p["p"]
    fwd, side, twist = p["t"]
    pts, frames, pos = [], [], np.array(pelvis, dtype=float)
    n = 14
    for j in range(n + 1):
        s = j / n
        f = .30 + .70 * min(s / .7, 1)     # the pelvis tips a little, the spine does the rest
        r = _rot(fwd * f, side * f, twist * f)
        pts.append(pos.copy())
        frames.append(r)
        pos = pos + r @ np.array([0, .52 / n, 0])
    chest = frames[-1]
    neck = pts[-1]
    yaw, pitch = p["h"]
    head_r = _rot(fwd * .55, side * .7, twist) @ _rot(0, 0, yaw) @ _rot(-pitch, 0, 0)
    head = neck + chest @ np.array([0, .055, .005]) + head_r @ np.array([0, .115, .018])
    j = {"spine": pts, "frames": frames, "chest": chest, "neck": neck, "head": head, "head_r": head_r}
    for c, sx in (("l", 1), ("r", -1)):
        hip = pelvis + frames[0] @ np.array([.095 * sx, -.01, 0])
        fx, lift, fz = p[c + "f"]
        yaw_f, up = math.radians(p[c + "y"][0]) * sx, math.radians(p[c + "u"][0])
        toe_dir = np.array([math.sin(yaw_f), 0, math.cos(yaw_f)])
        ball = np.array([fx, .028 + lift, fz]) + toe_dir * .115
        back, rise = -.115, .055       # ankle seen from the ball of the foot, then turned by the heel lift
        ankle = (ball + toe_dir * (back * math.cos(up) + rise * math.sin(up))
                 + np.array([0, rise * math.cos(up) - back * math.sin(up), 0]))
        heel = (ball + toe_dir * (-.155 * math.cos(up)) + np.array([0, .155 * math.sin(up) + .005, 0]))
        knee, ankle = _ik(hip, ankle, THIGH, SHIN, toe_dir * 1.0 + np.array([.15 * sx, 0, 0]))
        rest = hip + (knee - hip) * .72 + np.array([0, .085, .015])
        k = float(p[c + "k"][0])
        want = p[c + "w"] * (1 - k) + rest * k
        lifted = max(_unit(want - neck)[1], 0)     # raising the arm lifts the shoulder
        shoulder = neck + chest @ np.array([(.185 - .03 * lifted) * sx, -.075 + .05 * lifted, 0])
        elbow, wrist = _ik(shoulder, want, UPPER_ARM, FOREARM, p[c + "e"])
        j.update({c + "hip": hip, c + "knee": knee, c + "ankle": ankle, c + "ball": ball, c + "heel": heel,
                  c + "toe": ball + toe_dir * .055, c + "sho": shoulder, c + "elb": elbow, c + "wri": wrist})
    return j


class Canvas:
    """Depth buffer the body parts are pressed into (orthographic camera)."""

    def __init__(self, view: str):
        self.w, self.h = FIG_W, FIG_H
        self.z = np.full((FIG_H, FIG_W), -1e4, dtype=np.float32)
        self.mat = np.zeros((FIG_H, FIG_W), dtype=np.uint8)
        yaw = math.radians(VIEWS[view])
        turn = np.array([[math.cos(yaw), 0, -math.sin(yaw)], [0, 1, 0], [math.sin(yaw), 0, math.cos(yaw)]])
        tilt = np.array([[1, 0, 0], [0, math.cos(TILT), -math.sin(TILT)], [0, math.sin(TILT), math.cos(TILT)]])
        self.cam = np.diag([1.0, -1.0, 1.0]) @ tilt @ turn * SCALE

    def point(self, p):
        return self.cam @ np.asarray(p, dtype=float) + np.array([FIG_W / 2, GROUND, 0])

    def ellipsoid(self, c, radii, axes, mat: int):
        c = self.point(c)
        a = (self.cam / SCALE) @ axes                      # orthonormal, in picture axes
        m = a @ np.diag(1 / (np.asarray(radii, dtype=float) * SCALE) ** 2) @ a.T
        ext = np.sqrt(((a * np.asarray(radii) * SCALE) ** 2).sum(axis=1))
        x0, x1 = max(int(c[0] - ext[0]), 0), min(int(c[0] + ext[0]) + 2, self.w)
        y0, y1 = max(int(c[1] - ext[1]), 0), min(int(c[1] + ext[1]) + 2, self.h)
        if x0 >= x1 or y0 >= y1:
            return
        dx = np.arange(x0, x1, dtype=np.float32)[None, :] - c[0]
        dy = np.arange(y0, y1, dtype=np.float32)[:, None] - c[1]
        b = m[0, 2] * dx + m[1, 2] * dy
        q = m[0, 0] * dx * dx + 2 * m[0, 1] * dx * dy + m[1, 1] * dy * dy - 1
        disc = b * b - m[2, 2] * q
        z = np.where(disc > 0, c[2] + (np.sqrt(np.maximum(disc, 0)) - b) / m[2, 2], -1e4)
        near = z > self.z[y0:y1, x0:x1]
        self.z[y0:y1, x0:x1][near] = z[near]
        self.mat[y0:y1, x0:x1][near] = mat

    def limb(self, a, b, radii: list, mat: int = SKIN, bulge=None):
        """Row of balls from a to b; radii are spread evenly; bulge = (direction, metres) pushed out mid-way."""
        a, b = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
        n = max(int(np.linalg.norm(b - a) * SCALE / 3), 3)
        for k in range(n + 1):
            s = k / n
            r = float(np.interp(s, np.linspace(0, 1, len(radii)), radii))
            c = a + (b - a) * s
            if bulge:
                c = c + np.asarray(bulge[0]) * bulge[1] * math.sin(math.pi * min(s * 1.4, 1))
            self.ellipsoid(c, (r, r, r), np.eye(3), mat)


def _hand(cv: Canvas, wrist, f, n, curl: float, index: float, sx: int):
    f = _unit(f)
    n = _unit(np.asarray(n, dtype=float) - f * (np.asarray(n) @ f))
    thumb = np.cross(n, f) * sx            # left hand: palm forward, fingers up → thumb to his right
    axes = np.column_stack([thumb, f, n])
    cv.ellipsoid(wrist + f * .048, (.043, .056, .021), axes, SKIN)
    for k, off in enumerate((.031, .0105, -.0105, -.031)):
        c = index if k == 0 else curl
        root = wrist + f * .084 + thumb * off
        a1, a2 = math.radians(100 * c), math.radians(205 * c)
        length = (.036, .040, .037, .029)[k]
        mid = root + (f * math.cos(a1) + n * math.sin(a1)) * length
        cv.limb(root, mid, [.0115, .0105])
        cv.limb(mid, mid + (f * math.cos(a2) + n * math.sin(a2)) * length, [.0105, .009])
    root = wrist + f * .03 + thumb * .035
    tip = root + _unit(f * .8 + thumb * (.7 - .7 * curl) + n * .8 * curl) * .052
    cv.limb(root, tip, [.014, .0105])


def draw_body(cv: Canvas, p: dict) -> dict:
    j = skeleton(p)
    # torso: ellipses along the spine (height on the spine 0–1, half width, half depth)
    prof = np.array([(0, .135, .100), (.18, .128, .094), (.36, .126, .090), (.55, .146, .103), (.72, .168, .112),
                     (.86, .166, .098), (.95, .128, .078), (1, .075, .058)])
    n = len(j["spine"]) - 1
    for k in range(3 * n + 1):
        s = k / (3 * n)
        i = min(int(s * n), n - 1)
        c = j["spine"][i] + (j["spine"][i + 1] - j["spine"][i]) * (s * n - i)
        cv.ellipsoid(c, (np.interp(s, prof[:, 0], prof[:, 1]), .045, np.interp(s, prof[:, 0], prof[:, 2])),
                     j["frames"][i], SKIN)

    def on_spine(s, x, z):
        i = min(int(s * n), n)
        return j["spine"][i] + j["frames"][i] @ np.array([x, 0, z]), j["frames"][i]

    for sx in (1, -1):
        c, r = on_spine(.36, .040 * sx, -.050)
        cv.ellipsoid(c, (.036, .130, .046), r, SKIN)                 # lower back
        cv.limb(j["neck"] + j["chest"] @ np.array([.02 * sx, .030, -.02]),
                j["neck"] + j["chest"] @ np.array([.16 * sx, -.050, -.02]), [.044, .044])
    cv.limb(j["neck"] - j["chest"] @ np.array([0, .03, 0]), j["head"] - j["head_r"] @ np.array([0, .05, .02]),
            [.056, .052])

    # shorts and sash
    r0 = j["frames"][0]
    for y in np.arange(-.06, .062, .006):
        w, d = np.interp(y, (-.06, -.02, .06), (.150, .154, .137)), np.interp(y, (-.06, -.02, .06), (.108, .114, .106))
        cv.ellipsoid(j["spine"][0] + r0 @ np.array([0, y, 0]), (w, .045, d), r0, CLOTH)
    cv.ellipsoid(j["spine"][0] + r0 @ np.array([0, .085, 0]), (.142, .021, .110), r0, SASH)

    for c, sx in (("l", 1), ("r", -1)):
        hip, knee, ankle = j[c + "hip"], j[c + "knee"], j[c + "ankle"]
        cv.limb(hip, knee, [.090, .088, .074, .058])
        cv.limb(hip, hip + (knee - hip) * .62, [.098, .102, .099], CLOTH)
        fwd = _unit(j[c + "toe"] - j[c + "heel"])
        cv.ellipsoid(knee + fwd * .012, (.046, .046, .046), np.eye(3), SKIN)
        cv.limb(knee, ankle, [.055, .058, .050, .038, .035], bulge=(-fwd, .022))
        cv.limb(ankle, j[c + "heel"], [.036, .032], SHOE)
        cv.limb(j[c + "heel"], j[c + "ball"], [.034, .040], SHOE)
        cv.limb(j[c + "ball"], j[c + "toe"], [.040, .028], SHOE)
        sho, elb, wri = j[c + "sho"], j[c + "elb"], j[c + "wri"]
        cv.ellipsoid(sho, (.061, .062, .060), np.eye(3), SKIN)
        cv.limb(sho, elb, [.054, .056, .053, .041])
        cv.limb(elb, wri, [.042, .047, .038, .028])
        _hand(cv, wri, p[c + "d"], p[c + "n"], float(p[c + "c"][0]), float(p[c + "i"][0]), sx)

    h, r = j["head"], j["head_r"]

    def at(x, y, z):
        return h + r @ np.array([x, y, z]) * HEAD

    cv.ellipsoid(at(0, .012, -.004), (.076 * HEAD, .100 * HEAD, .092 * HEAD), r, SKIN)
    cv.ellipsoid(at(0, -.045, .018), (.058 * HEAD, .062 * HEAD, .068 * HEAD), r, SKIN)
    cv.ellipsoid(at(0, .040, -.020), (.081 * HEAD, .085 * HEAD, .090 * HEAD), r, HAIR)
    cv.ellipsoid(at(0, .138, -.022), (.034 * HEAD, .032 * HEAD, .034 * HEAD), r, HAIR)     # top-knot
    for sx in (1, -1):
        cv.ellipsoid(at(.077 * sx, -.002, -.004), (.012 * HEAD, .024 * HEAD, .016 * HEAD), r, SKIN)
        cv.limb(at(.010 * sx, -.043, .087), at(.040 * sx, -.062, .068), [.011, .007], HAIR)   # moustache
    cv.limb(at(0, -.008, .088), at(0, -.022, .098), [.009, .014])     # nose
    cv.limb(at(0, -.085, .060), at(0, -.185, .070), [.040, .030, .008], HAIR)    # beard
    return j


# ---------------------------------------------------------------------------
# Ink
# ---------------------------------------------------------------------------

def draw_frame(p: dict, view: str = "front") -> Image.Image:
    """One frame: black ink lines, a light wash and a floor shadow on white (mode L)."""
    cv = Canvas(view)
    j = draw_body(cv, p)
    z, mat = cv.z, cv.mat
    body = mat > 0

    def step(a, d, axis):
        return np.roll(a, d, axis=axis)

    # depth jumps and material borders, marked on the nearer side
    jump, soft = np.zeros_like(body), np.zeros_like(body)
    for ax in (0, 1):
        for d in (1, -1):
            other = step(z, d, ax)
            jump |= body & (z - other > 9)
            soft |= body & (step(mat, d, ax) != mat)
        # valleys between muscles: the surface bends towards the viewer on both sides
        a, b = step(z, 4, ax), step(z, -4, ax)
        flat = (abs(a - z) < 14) & (abs(b - z) < 14)
        soft |= (mat == SKIN) & flat & (a + b - 2 * z > 3.4)
    outline = np.zeros_like(body)
    for ax in (0, 1):
        for d in (1, -1):
            outline |= body & ~step(body, d, ax)

    def ink(mask, size, blur):
        im = Image.fromarray((mask * 255).astype(np.uint8))
        im = im.filter(ImageFilter.MaxFilter(size)).filter(ImageFilter.GaussianBlur(blur))
        return im.point([min(max(int((v - 70) * 2.4), 0), 255) for v in range(256)])   # blur + contrast: no jaggies

    lines = ImageChops.lighter(ink(outline | jump, 5, 1.7), ink(soft, 3, 1.3))

    # shade: darker where the surface turns away from a light at the upper left
    zz = np.where(body, z, 0)
    gy, gx = np.gradient(zz)
    nz = 1 / np.sqrt(gx * gx + gy * gy + 1)
    light = np.clip((gx * .45 + gy * .55 + .7) * nz, 0, 1)
    wash = np.where(body, WASH[mat] + 30 * (1 - light) ** 1.5, 0)
    shade = Image.fromarray(np.clip(wash, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.5))

    im = Image.new("L", (FIG_W, FIG_H), 255)
    floor = Image.new("L", im.size, 0)
    draw = ImageDraw.Draw(floor)
    for c in "lr":
        x, y, _ = cv.point((j[c + "ankle"][0], 0, j[c + "ankle"][2] + .05))
        draw.ellipse((x - 85, y - 13, x + 85, y + 13), fill=70)
    im = ImageChops.subtract(im, floor.filter(ImageFilter.GaussianBlur(9)))
    im.paste(Image.new("L", im.size, 255), mask=Image.fromarray((body * 255).astype(np.uint8)))
    im = ImageChops.subtract(im, shade)
    im.paste(18, mask=lines)
    _muscles(im, cv, j)
    _face(im, cv, j, float(p["eyes"][0]))
    return im


# strokes on the trunk: (height on the spine 0–1, sideways) for his left half, on the front or the back
CHEST_STROKES = [[(.80, .004), (.66, .006)], [(.655, .012), (.625, .045), (.635, .085), (.70, .118)],
                 [(.925, .022), (.915, .065), (.90, .110)], [(.60, 0), (.24, 0)],
                 [(.50, .012), (.49, .045)], [(.39, .012), (.38, .044)], [(.58, .068), (.44, .070), (.30, .062)]]
BACK_STROKES = [[(.92, 0), (.60, 0), (.22, 0)], [(.84, .050), (.72, .058), (.62, .085), (.64, .112)],
                [(.42, .030), (.26, .038)]]


def _muscles(im, cv: Canvas, j: dict):
    draw = ImageDraw.Draw(im)
    n = len(j["spine"]) - 1
    for strokes, front in ((CHEST_STROKES, 1), (BACK_STROKES, -1)):
        for stroke in strokes:
            s, x = zip(*stroke)
            k = np.linspace(0, 1, 13)
            at = np.linspace(0, 1, len(s))
            for sx in (1, -1):
                prev = None
                for h, off in zip(np.interp(k, at, s), np.interp(k, at, x)):
                    i = min(int(round(h * n)), n)
                    r = j["frames"][i]
                    c = j["spine"][0] if i == 0 else j["spine"][i - 1] + (j["spine"][i] - j["spine"][i - 1]) * (h * n - i + 1)
                    q = cv.point(c + r @ np.array([off * sx, 0, .100 * front * math.sqrt(1 - (off / .165) ** 2)]))
                    xi, yi = int(q[0]), int(q[1])
                    ok = (cv.cam @ r[:, 2])[2] * front > SCALE * .1 and cv.mat[yi, xi] == SKIN and abs(q[2] - cv.z[yi, xi]) < 16
                    if ok and prev:
                        draw.line((prev, (q[0], q[1])), fill=70, width=3)
                    prev = (q[0], q[1]) if ok else None


def _face(im, cv: Canvas, j: dict, wide: float):
    draw = ImageDraw.Draw(im)
    h, r = j["head"], j["head_r"]

    def seen(x, y, z):
        q = cv.point(h + r @ np.array([x, y, z]) * HEAD)
        xi, yi = int(q[0]), int(q[1])
        facing = (cv.cam @ r @ _unit((x, 0, z)))[2] > .22 * SCALE     # not on the far side of the head
        ok = facing and 0 <= xi < cv.w and 0 <= yi < cv.h and q[2] >= cv.z[yi, xi] - 4
        return (q[0], q[1]) if ok else None

    for sx in (1, -1):
        brow = [seen(x * sx, y + .005 * wide, z) for x, y, z in ((.012, .026, .088), (.030, .033, .083), (.052, .024, .068))]
        if all(brow):
            draw.line(brow, fill=18, width=4, joint="curve")
        eye = seen(.031 * sx, .008, .084)
        if eye:
            rx, ry = 4.5, 2.2 + 2.6 * wide
            if wide > .4:
                draw.ellipse((eye[0] - 6, eye[1] - ry - 1, eye[0] + 6, eye[1] + ry + 1), fill=250, outline=18, width=2)
                rx = ry = 2.4
            draw.ellipse((eye[0] - rx, eye[1] - ry, eye[0] + rx, eye[1] + ry), fill=18)


# ---------------------------------------------------------------------------
# Paper scroll behind the figure
# ---------------------------------------------------------------------------

W, H = 1080, 1920
SHEET = (90, 100, 990, 1600)       # x0, y0, x1, y1 of the scroll between its two rods
HEADER_BOTTOM = 338                # the title band ends here, the old paper starts
BACKDROP_SECONDS = 12


def _noise(rng, w: int, h: int, cell: int):
    im = Image.fromarray(rng.integers(0, 256, (h // cell + 2, w // cell + 2), dtype=np.uint8))
    return np.asarray(im.resize((w, h), Image.BICUBIC), dtype=np.float32) / 255 - .5


def _paper(rng, w: int, h: int, color: tuple, blotch: float, burn: float) -> Image.Image:
    n = sum(_noise(rng, w, h, c) * k for c, k in ((180, 1), (60, .6), (14, .3), (3, .25))) * blotch
    yy, xx = np.mgrid[0:h, 0:w]
    edge = np.minimum(np.minimum(xx, w - xx) / w, np.minimum(yy, h - yy) / h)
    n -= burn * np.clip(1 - edge / .16, 0, 1) ** 2 * (1 + 2 * _noise(rng, w, h, 40))
    rgb = np.stack([c + n * k for c, k in zip(color, (.6, .92, 1.4))], axis=-1)
    return Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8))


def _still_backdrop() -> Image.Image:
    rng = np.random.default_rng(8)
    im = _paper(rng, W, H, (203, 192, 166), 26, 14)
    draw = ImageDraw.Draw(im, "RGBA")
    # far hills, in very light ink
    hills = Image.new("L", (W, H), 0)
    hd = ImageDraw.Draw(hills)
    for base, amp, ink, phase in ((1700, 70, 34, .4), (1770, 50, 46, 2.1)):
        top = [(x, base - amp * (math.sin(x / 170 + phase) + .5 * math.sin(x / 67 + phase * 2))) for x in range(0, W + 9, 9)]
        hd.polygon(top + [(W, base + 120), (0, base + 120)], fill=ink)
    im.paste((92, 96, 86), mask=hills.filter(ImageFilter.GaussianBlur(9)))
    sun = Image.new("L", (W, H), 0)
    ImageDraw.Draw(sun).ellipse((790, 2, 930, 142), fill=205)
    im.paste((196, 74, 52), mask=sun.filter(ImageFilter.GaussianBlur(3)))

    # plum branch, top left
    def branch(x, y, ang, length, width):
        if width < 1.5:
            return
        for _ in range(int(length / 12)):
            ang += rng.normal(0, .16)
            nx, ny = x + 12 * math.cos(ang), y + 12 * math.sin(ang)
            draw.line((x, y, nx, ny), fill=(74, 56, 48, 235), width=int(width))
            x, y, width = nx, ny, width * .985
            if rng.random() < .30:
                blossom(x + rng.normal(0, 9), y + rng.normal(0, 9), rng.uniform(7, 14))
            if rng.random() < .17:
                branch(x, y, ang + rng.choice((-.8, .8)), length * .5, width * .6)

    def blossom(x, y, r):
        shade = [(190, 44, 62), (206, 78, 92), (222, 120, 126)][rng.integers(3)]
        turn = rng.uniform(0, 6)
        for k in range(5):
            a = turn + k * 2 * math.pi / 5
            px, py = x + r * .6 * math.cos(a), y + r * .6 * math.sin(a)
            draw.ellipse((px - r * .5, py - r * .5, px + r * .5, py + r * .5), fill=shade + (225,))
        draw.ellipse((x - 2, y - 2, x + 2, y + 2), fill=(245, 214, 130, 255))

    branch(-10, 40, .25, 330, 11)
    branch(-10, 180, -.15, 200, 8)

    # the scroll: soft shadow, title band, old paper, two rods
    x0, y0, x1, y1 = SHEET
    shadow = Image.new("L", (W, H), 0)
    ImageDraw.Draw(shadow).rectangle((x0 - 4, y0, x1 + 12, y1 + 14), fill=120)
    im.paste((50, 44, 34), mask=shadow.filter(ImageFilter.GaussianBlur(12)))
    im.paste(_paper(rng, x1 - x0, HEADER_BOTTOM - y0, (221, 219, 203), 8, 0), (x0, y0))
    im.paste(_paper(rng, x1 - x0, y1 - HEADER_BOTTOM, (240, 219, 166), 38, 52), (x0, HEADER_BOTTOM))
    for y in (y0 - 24, y1 - 24):
        for k in range(48):
            t = k / 47
            v = .55 + .75 * math.sin(math.pi * min(t * 1.1 + .08, .88)) - .35 * t
            draw.line((x0 - 50, y + k, x1 + 50, y + k), fill=tuple(int(min(c * v, 255)) for c in (104, 138, 138)) + (255,))
    return im


def _backdrop_frame(still: Image.Image, t: float) -> Image.Image:
    """Falling petals and a drifting boat; everything repeats after BACKDROP_SECONDS."""
    im = still.copy()
    draw = ImageDraw.Draw(im, "RGBA")
    u = t / BACKDROP_SECONDS
    bx, by = 190 + 60 * math.sin(2 * math.pi * u), 1790
    ink = (44, 42, 38, 235)
    draw.polygon([(bx - 110, by - 12), (bx - 70, by + 14), (bx + 70, by + 14), (bx + 115, by - 16), (bx + 60, by - 2),
                  (bx - 60, by - 2)], fill=ink)
    draw.pieslice((bx - 48, by - 42, bx + 48, by + 36), 180, 360, fill=(84, 78, 68, 235))
    draw.line((bx + 74, by, bx + 74, by - 92), fill=ink, width=3)
    draw.ellipse((bx - 88, by - 50, bx - 76, by - 38), fill=ink)
    draw.polygon([(bx - 94, by - 8), (bx - 82, by - 40), (bx - 70, by - 8)], fill=ink)
    draw.line((bx - 90, by + 24, bx + 95, by + 24), fill=(60, 58, 50, 70), width=4)
    rng = np.random.default_rng(3)
    for _ in range(16):
        x, y, sway, size, turns = rng.uniform(0, W), rng.uniform(0, 1), rng.uniform(20, 70), rng.uniform(7, 12), rng.integers(1, 4)
        v = (y + u) % 1
        px = (x + 160 * v + sway * math.sin(2 * math.pi * (v * 2 + y))) % W
        py = -20 + v * (H + 40)
        a = 2 * math.pi * turns * u + x
        c, s = math.cos(a) * size, math.sin(a) * size
        draw.polygon([(px + c, py + s), (px - s * .5, py + c * .5), (px - c, py - s), (px + s * .5, py - c * .5)],
                     fill=(222, 120, 130, 150))
    return im


# ---------------------------------------------------------------------------
# Clips
# ---------------------------------------------------------------------------

def _write_clip(path: Path, frames, size: tuple, mode: str) -> None:
    import imageio_ffmpeg
    tmp = path.with_name(f"_tmp_{path.name}")
    cmd = [imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt",
           "gray" if mode == "L" else "rgb24", "-s", f"{size[0]}x{size[1]}", "-r", str(FPS), "-i", "-",
           "-c:v", "libx264", "-crf", "16", "-preset", "fast", "-pix_fmt", "yuv420p", str(tmp)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for f in frames:
        proc.stdin.write(f.tobytes())
    proc.stdin.close()
    if proc.wait() != 0:
        raise RuntimeError(f"FFmpeg could not write {path}")
    os.replace(tmp, path)


def _make(job: tuple) -> None:
    series_id, name, path = job
    if name == "backdrop":
        still = _still_backdrop()
        frames = (_backdrop_frame(still, k / FPS) for k in range(BACKDROP_SECONDS * FPS))
        return _write_clip(path, frames, (W, H), "RGB")
    step, _, view = name.partition("@")
    keys = STEPS[series_id][step]
    frames = (draw_frame(pose_at(keys, k / FPS), view or "front") for k in range(int(keys[-1][0] * FPS)))
    _write_clip(path, frames, (FIG_W, FIG_H), "L")


def ensure_clips(series_id: str, names: list, folder: Path) -> None:
    """Draw the clips that are missing or were drawn by an older version of this file.
    names: files exercise.py asks for: NN_K.mp4, NN_flow.mp4, NN_K_side.mp4, 00.mp4, intro_K.mp4, backdrop.mp4."""
    folder.mkdir(parents=True, exist_ok=True)
    version = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()[:12]
    jobs = []
    for name in dict.fromkeys(names):
        path, stamp = folder / name, folder / f"{name}.version"
        if path.exists() and stamp.exists() and stamp.read_text() == version:
            continue
        stem = Path(name).stem
        view = next((v for v in VIEWS if stem.endswith(f"_{v}")), "")
        jobs.append((series_id, f"{stem[:-len(view) - 1]}@{view}" if view else stem, path))
    if not jobs:
        return
    print(f"🖌️  Vẽ {len(jobs)} clip nhân vật nét mực...")
    with ProcessPoolExecutor(max_workers=min(len(jobs), max((os.cpu_count() or 4) - 2, 1))) as pool:
        for job, _ in zip(jobs, pool.map(_make, jobs)):
            (folder / f"{job[2].name}.version").write_text(version)


def contact_sheet(series_id: str, step: str, view: str = "front", n: int = 6) -> Image.Image:
    keys = STEPS[series_id][step]
    sheet = Image.new("L", (n * FIG_W // 3, FIG_H // 3), 255)
    for k in range(n):
        f = draw_frame(pose_at(keys, keys[-1][0] * k / (n - 1)), view)
        sheet.paste(f.resize((FIG_W // 3, FIG_H // 3), Image.LANCZOS), (k * FIG_W // 3, 0))
    return sheet


if __name__ == "__main__":
    contact_sheet(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 4 else "front").save(sys.argv[-1])
