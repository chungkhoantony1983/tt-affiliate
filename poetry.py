"""
Tang / Song poetry explainer videos (topic "Bài tập, chia sẻ" – not a sales video).

One poem from content/poetry/poems.json → whiteboard-style 1080×1920 video: a hand writes and draws each
scene (title, author, context, original + Hán Việt, translation, meaning, outro) while a northern male
edge-tts voice reads the narration. Music, fonts and the hand picture live in content/poetry/assets.

  .venv/bin/python poetry.py --list                      # poems and whether they already have a video
  .venv/bin/python poetry.py --poem tuong-tien-tuu       # one poem
  .venv/bin/python poetry.py --next                      # first poem without a video
  .venv/bin/python poetry.py --all                       # every poem without a video
  .venv/bin/python poetry.py --poem ID --force           # make it again
  .venv/bin/python poetry.py --poem ID --still 3         # only a preview frame of scene 3 (no voice)
  --voice none     render without narration (timing estimated from the text)
  --output-dir D   parent folder (default VIDEO_ROOT/sport)

Output: <parent>/<YYYYmmdd_HHMMSS>_tho-<id>/ video.mp4, post.txt, narration.json, poem.json.
Progress is kept in content/poetry/state.json. Only Pillow + imageio-ffmpeg + edge-tts (Python 3.9).
"""
import argparse
import asyncio
import json
import math
import os
import random
import re
import shutil
import subprocess
import sys
import wave
from datetime import datetime
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent
CONTENT = ROOT / "content" / "poetry"
ASSETS = CONTENT / "assets"
POEMS = CONTENT / "poems.json"
STATE = CONTENT / "state.json"

W, H, FPS = 1080, 1920, 30
VOICE = os.environ.get("POETRY_VOICE", "vi-VN-NamMinhNeural")
VOICE_RATE = os.environ.get("POETRY_VOICE_RATE", "+8%")
VOICE_PITCH = os.environ.get("POETRY_VOICE_PITCH", "+2Hz")

INK = (34, 31, 29)
RED = (178, 40, 33)
GOLD = (196, 122, 38)
BLUE = (38, 72, 128)
GRAY = (104, 98, 92)
COL = dict(ink=INK, red=RED, gold=GOLD, blue=BLUE, gray=GRAY)

# ---------------------------------------------------------------------------- tools

def ffmpeg_bin():
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return shutil.which("ffmpeg") or "ffmpeg"


FFMPEG = ffmpeg_bin()


def run(cmd):
    r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=600)
    if r.returncode != 0:
        raise RuntimeError("ffmpeg failed: " + r.stderr.decode("utf-8", "ignore")[-800:])
    return r


def wav_seconds(path):
    with wave.open(str(path), "rb") as w:
        return w.getnframes() / float(w.getframerate())


_fonts = {}


def font(kind, size):
    """kind: Regular | Medium | SemiBold | Italic (Fira Sans), cjk | cjk-black (Noto Serif SC)."""
    key = (kind, size)
    if key not in _fonts:
        if kind == "cjk":
            path = ASSETS / "NotoSerifSC-SemiBold-subset.otf"
        elif kind == "cjk-black":
            path = ASSETS / "NotoSerifSC-Black-subset.otf"
        else:
            path = ASSETS / ("FiraSans-%s.ttf" % kind)
        _fonts[key] = ImageFont.truetype(str(path), size)
    return _fonts[key]


def ease(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def wrap(text, f, maxw):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if f.getlength(t) <= maxw:
            cur = t
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def wrap_cjk(text, f, maxw):
    """Break Chinese at punctuation when possible, else per character."""
    parts = re.findall(r"[^，。？！；：]*[，。？！；：]?", text)
    parts = [p for p in parts if p]
    lines, cur = [], ""
    for p in parts:
        if f.getlength(cur + p) <= maxw:
            cur += p
            continue
        if cur:
            lines.append(cur)
            cur = ""
        while f.getlength(p) > maxw:
            k = len(p)
            while k > 1 and f.getlength(p[:k]) > maxw:
                k -= 1
            lines.append(p[:k])
            p = p[k:]
        cur = p
    if cur:
        lines.append(cur)
    return lines


# ---------------------------------------------------------------------------- background

_bg_cache = {}


def paper():
    if "p" in _bg_cache:
        return _bg_cache["p"]
    rnd = random.Random(7)
    base = Image.new("RGB", (W, H), (247, 241, 229))
    # vignette
    g = Image.radial_gradient("L").resize((W, int(H * 1.0)))
    g = g.point(lambda v: int(min(255, v * 1.15)))
    dark = Image.new("RGB", (W, H), (222, 210, 188))
    base = Image.composite(dark, base, g.point(lambda v: int(v * 0.55)))
    # grain + fibres
    noise = Image.effect_noise((W // 2, H // 2), 22).resize((W, H)).filter(ImageFilter.GaussianBlur(0.6))
    base = ImageChops.blend(base, Image.merge("RGB", (noise, noise, noise)), 0.045)
    d = ImageDraw.Draw(base, "RGBA")
    for _ in range(900):
        x, y = rnd.uniform(0, W), rnd.uniform(0, H)
        a = rnd.uniform(0, math.pi)
        l = rnd.uniform(8, 38)
        c = rnd.choice([(150, 130, 100, 22), (255, 255, 250, 40)])
        d.line([(x, y), (x + l * math.cos(a), y + l * math.sin(a))], fill=c, width=1)
    # double frame
    fc = (150, 60, 45, 150)
    d.rectangle([34, 34, W - 34, H - 34], outline=fc, width=3)
    d.rectangle([46, 46, W - 46, H - 46], outline=(150, 60, 45, 70), width=1)
    for cx, cy, sx, sy in ((46, 46, 1, 1), (W - 46, 46, -1, 1), (46, H - 46, 1, -1), (W - 46, H - 46, -1, -1)):
        d.line([(cx + sx * 12, cy + sy * 60), (cx + sx * 12, cy + sy * 12), (cx + sx * 60, cy + sy * 12)], fill=fc, width=3)
    img = base.convert("RGBA")
    _bg_cache["p"] = img
    return img


def wash_mountains(w, h, seed=3, tone=(70, 86, 98)):
    """Ink-wash mountain ranges as a soft RGBA layer."""
    rnd = random.Random(seed)
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    for k, (alpha, top, blur) in enumerate(((70, 0.15, 10), (105, 0.38, 6), (150, 0.58, 3))):
        m = Image.new("L", (w, h), 0)
        dm = ImageDraw.Draw(m)
        pts = [(0, h)]
        x = 0
        peaks = rnd.randint(2, 4)
        while x <= w:
            ph = top + (1 - top) * 0.5 * (1 + math.sin(x / w * math.pi * peaks + k * 1.7 + rnd.uniform(-.3, .3)))
            pts.append((x, h * ph * 0.85 + rnd.uniform(-6, 6)))
            x += 18
        pts.append((w, h))
        dm.polygon(pts, fill=alpha)
        # fade towards the bottom (mist)
        fade = Image.linear_gradient("L").resize((w, h)).point(lambda v: 255 - int(v * 0.75))
        m = ImageChops.multiply(m, fade).filter(ImageFilter.GaussianBlur(blur))
        col = Image.new("RGBA", (w, h), tone + (255,))
        col.putalpha(m)
        layer.alpha_composite(col)
    return layer


def seal_img(text, size=300):
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([4, 4, size - 4, size - 4], radius=int(size * .07), fill=RED + (238,))
    d.rounded_rectangle([int(size * .06)] * 2 + [size - int(size * .06)] * 2, radius=int(size * .05), outline=(250, 238, 230, 255), width=max(3, size // 70))
    ch = list(text)
    fg = (250, 238, 230, 255)
    if len(ch) == 2:
        f = font("cjk-black", int(size * .40))
        for i, c in enumerate(ch):
            d.text((size / 2, size / 2 + (i - .5) * size * .42), c, font=f, fill=fg, anchor="mm")
    elif len(ch) == 3:
        f = font("cjk-black", int(size * .37))
        for cx, cs in ((size * .70, ch[:2]), (size * .30, ch[2:])):
            for i, c in enumerate(cs):
                d.text((cx, size / 2 + (i - (len(cs) - 1) / 2) * size * .40), c, font=f, fill=fg, anchor="mm")
    else:
        f = font("cjk-black", int(size * .30))
        grid = [ch[i:i + 2] for i in range(0, len(ch), 2)]
        for r, row in enumerate(grid):
            for i, c in enumerate(row):
                d.text((size * (.68 - .36 * r), size / 2 + (i - .5) * size * .36), c, font=f, fill=fg, anchor="mm")
    # worn edges
    rnd = random.Random(len(text))
    for _ in range(160):
        x, y = rnd.uniform(0, size), rnd.uniform(0, size)
        r = rnd.uniform(1, 3.5)
        d.ellipse([x - r, y - r, x + r, y + r], fill=(0, 0, 0, 0))
    return img


HAND = None
TIP = (2, 86)


def hand():
    global HAND
    if HAND is None:
        HAND = Image.open(str(ASSETS / "hand.png")).convert("RGBA")
    return HAND


# ---------------------------------------------------------------------------- elements

class TextEl:
    def __init__(self, text, x, y, kind="Regular", size=40, color="ink", speed=900, anchor="l"):
        f = font(kind, size)
        bb = f.getbbox(text)
        w, h = bb[2] + 10, int(size * 1.5)
        img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        ImageDraw.Draw(img).text((0, int(size * .14)), text, font=f, fill=COL[color] + (255,))
        if anchor == "c":
            x = x - w // 2
        self.img, self.x, self.y, self.w, self.h = img, int(x), int(y), w, h
        self.dur = max(0.3, w / float(speed))

    def start(self):
        return (self.x, self.y + self.h * .72)

    def end(self):
        return (self.x + self.w, self.y + self.h * .72)

    def draw(self, c, p):
        if p >= 1:
            c.alpha_composite(self.img, (self.x, self.y))
            return self.end()
        cw = int(self.w * p)
        if cw > 0:
            c.alpha_composite(self.img.crop((0, 0, cw, self.h)), (self.x, self.y))
        return (self.x + cw, self.y + self.h * .72 + 6 * math.sin(p * self.w / 8.0))


class PathEl:
    def __init__(self, strokes, color="ink", width=5, speed=1100):
        self.strokes = [[(float(a), float(b)) for a, b in s] for s in strokes if len(s) > 1]
        self.color, self.width = COL[color], width
        self.lens = [[math.hypot(s[i + 1][0] - s[i][0], s[i + 1][1] - s[i][1]) for i in range(len(s) - 1)] for s in self.strokes]
        self.total = sum(sum(l) for l in self.lens) or 1.0
        self.dur = max(0.3, self.total / float(speed))

    def start(self):
        return self.strokes[0][0]

    def end(self):
        return self.strokes[-1][-1]

    def draw(self, c, p):
        d = ImageDraw.Draw(c)
        left = self.total * min(p, 1.0)
        pos = self.strokes[0][0]
        r = self.width / 2.0
        for s, ls in zip(self.strokes, self.lens):
            if left <= 0:
                break
            pts = [s[0]]
            for i, l in enumerate(ls):
                if left >= l:
                    pts.append(s[i + 1])
                    left -= l
                else:
                    a, b = s[i], s[i + 1]
                    k = left / l if l else 1
                    pts.append((a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k))
                    left = 0
                    break
            if len(pts) > 1:
                d.line(pts, fill=self.color + (255,), width=self.width, joint="curve")
                for q in (pts[0], pts[-1]):
                    d.ellipse([q[0] - r, q[1] - r, q[0] + r, q[1] + r], fill=self.color + (255,))
            pos = pts[-1]
        return pos


class ImgEl:
    """picture revealed by the hand sweeping left→right"""
    def __init__(self, img, x, y, speed=500):
        self.img, self.x, self.y = img, int(x), int(y)
        self.w, self.h = img.size
        self.dur = max(0.6, self.w / float(speed) * 2)

    def start(self):
        return (self.x, self.y + self.h * .5)

    def end(self):
        return (self.x + self.w, self.y + self.h * .5)

    def draw(self, c, p):
        if p >= 1:
            c.alpha_composite(self.img, (self.x, self.y))
            return self.end()
        cw = int(self.w * p)
        if cw > 0:
            c.alpha_composite(self.img.crop((0, 0, cw, self.h)), (self.x, self.y))
        return (self.x + cw, self.y + self.h * (.5 + .38 * math.sin(p * 16)))


class WashEl:
    """ink wash that soaks in without the hand"""
    hand_free = True

    def __init__(self, img, x, y, dur=1.4):
        self.img, self.x, self.y, self.dur = img, int(x), int(y), dur
        self.w, self.h = img.size

    def start(self):
        return None

    def end(self):
        return None

    def draw(self, c, p):
        if p >= 1:
            c.alpha_composite(self.img, (self.x, self.y))
            return None
        m = Image.linear_gradient("L").rotate(90, expand=True).resize((self.w, self.h))
        shift = int((1 - ease(p)) * 255)
        m = m.point(lambda v: max(0, min(255, (v - shift) * 3)))
        im = self.img.copy()
        im.putalpha(ImageChops.multiply(im.getchannel("A"), m))
        c.alpha_composite(im, (self.x, self.y))
        return None


class Static:
    dur = 0

    def __init__(self, fn):
        self.fn = fn

    def draw(self, c, p):
        self.fn(c)


# ---------------------------------------------------------------------------- drawings

def circle(cx, cy, r, a0=-90, sweep=360, n=40):
    return [(cx + r * math.cos(math.radians(a0 + sweep * i / float(n))), cy + r * math.sin(math.radians(a0 + sweep * i / float(n)))) for i in range(n + 1)]


def figure(x, foot, s=1.0, cup_hand=False):
    hy = foot - 150 * s
    st = [circle(x, hy, 16 * s), [(x, hy + 16 * s), (x, foot - 60 * s)],
          [(x - 30 * s, hy + 62 * s), (x, hy + 40 * s), (x + 28 * s, hy + (20 if cup_hand else 70) * s)],
          [(x - 24 * s, foot), (x, foot - 60 * s), (x + 24 * s, foot)]]
    return st


def cup(cx, cy, s=1.0):
    bowl = [(cx - 90 * s + 180 * s * i / 30.0, cy + 70 * s * math.sin(math.pi * i / 30.0) ** .8) for i in range(31)]
    return [[(cx - 90 * s, cy), (cx + 90 * s, cy)], bowl, [(cx, cy + 70 * s), (cx, cy + 150 * s)],
            [(cx - 55 * s, cy + 160 * s), (cx, cy + 150 * s), (cx + 55 * s, cy + 160 * s)]]


def waves(x0, x1, y, n=3, amp=10, gap=30, per=110):
    return [[(x, y + k * gap + amp * math.sin((x - x0) / float(per) * 2 * math.pi + k)) for x in range(int(x0), int(x1) + 1, 10)] for k in range(n)]


def cloud(cx, cy, s=1.0):
    return [circle(cx - 40 * s, cy, 26 * s, 180, 200, 16), circle(cx, cy - 14 * s, 34 * s, 180, 180, 16), circle(cx + 44 * s, cy, 26 * s, 200, 180, 16),
            [(cx - 70 * s, cy + 8 * s), (cx + 74 * s, cy + 8 * s)]]


def drawing(kind, cx, cy, s=1.0):
    """Line art centred on (cx, cy) in an ~800×520 box scaled by s. Returns elements."""
    T = lambda x, y: (cx + x * s, cy + y * s)
    TS = lambda strokes: [[T(x, y) for x, y in st] for st in strokes]
    E = lambda strokes, color="ink", width=5, speed=1100: PathEl(TS(strokes), color, width, speed)
    if kind == "terrace":
        hill = [(-380 + i * 19, 230 - 130 * math.sin(math.pi * i / 40.0) ** 1.5) for i in range(41)]
        top = 100
        plat = [(-150, top), (-120, top - 90), (120, top - 90), (150, top)]
        steps = [[(-40, top - 30 * k), (40, top - 30 * k)] for k in (1, 2)]
        rail = [(-120, top - 90), (-120, top - 125), (120, top - 125), (120, top - 90)]
        posts = [[(k * 40, top - 90), (k * 40, top - 125)] for k in (-2, -1, 1, 2)]
        return [E([hill]), E([plat] + steps + [rail] + posts), E(figure(0, top - 90, .8)),
                E([circle(-300, -170, 46)], "gold"), E([[(260, -170), (280, -155), (300, -170)], [(320, -130), (336, -118), (352, -130)]], width=4)]
    if kind == "wine":
        river = [[(-380 + i * 20, -200 + i * 13 + 10 * math.sin(i / 2.2)) for i in range(20)],
                 [(-330 + i * 20, -170 + i * 12 + 10 * math.sin(i / 2.2 + 1)) for i in range(18)]]
        return [E([circle(-300, -220, 44)], "gold"), E(river, "blue", 5, 1400), E(waves(-380, 60, 120, 2), "blue", 4, 1600),
                E(cup(230, -60, 1.1))]
    if kind in ("friends", "two_friends"):
        xs = (-230, 0, 230) if kind == "friends" else (-160, 160)
        els = [E([[(-340, 200), (340, 200)]], width=4, speed=1400)]
        for i, dx in enumerate(xs):
            sc = .78 if (kind == "friends" and dx == 0) else .66
            els.append(E(figure(dx, 200, sc, cup_hand=True)))
            hy = 200 - 150 * sc
            els.append(E(cup(dx + 30 * sc, hy + 6 * sc, .22), "gold", 4, 700))
        els.append(E([circle(0, -190, 44)], "gold"))
        return els
    if kind == "cup":
        return [E([circle(-240, -150, 48)], "gold"), E(cup(0, -170, 1.0)), E(waves(-330, 330, 110, 2), "blue", 4, 1600)]
    if kind == "timeline":
        return [E([[(-360, 160), (360, 160)], [(-360, 160), (-330, 142)], [(-360, 160), (-330, 178)], [(360, 160), (330, 142)], [(360, 160), (330, 178)]], speed=1500),
                E(figure(0, 160, .75)), E([circle(0, -170, 46)], "gold")]
    if kind == "moon_window":
        win = circle(-110, -40, 190, n=60)
        bars = [[(-110, -230), (-110, 150)], [(-300, -40), (80, -40)]]
        bed = [[(-360, 170), (360, 170)], [(-360, 170), (-360, 220)], [(360, 170), (360, 220)], [(-360, 140), (-360, 170)]]
        frost = [[(x, 230 + (i % 3) * 8), (x + 26, 230 + (i % 3) * 8)] for i, x in enumerate(range(-300, 320, 70))]
        return [E([win] + bars), E([circle(-60, -110, 44)], "gold"), E(bed), E(frost, "blue", 3, 1400), E(figure(250, 170, .7))]
    if kind == "house_moon":
        roof = [(-290, -10), (-200, -40), (0, -150), (200, -40), (290, -10)]
        walls = [(-220, -40), (-220, 200), (220, 200), (220, -40)]
        door = [(-40, 200), (-40, 90), (40, 90), (40, 200)]
        win = [(110, 20), (180, 20), (180, 80), (110, 80), (110, 20)]
        road = [(220, 200), (300, 210), (380, 230)]
        return [E([roof, walls, door, win]), E([circle(270, -200, 50)], "gold"), E([road], width=4), E(figure(330, 228, .5))]
    if kind == "desert":
        dunes = [[(-380 + i * 20, 150 - 50 * math.sin(i / 6.0)) for i in range(39)], [(-380 + i * 20, 210 - 30 * math.sin(i / 4.0 + 1)) for i in range(39)]]
        flag = [[(300, 200), (300, -130)], [(300, -130), (380, -100), (300, -70)]]
        return [E([circle(180, -180, 60)], "gold"), E(dunes, "gold", 5, 1400), E(cup(-170, -120, .8)), E(flag, "red", 5, 900)]
    if kind == "peony":
        els = []
        pet = []
        for k in range(7):
            a = math.radians(k * 360 / 7.0)
            pet.append(circle(math.cos(a) * 70, -40 + math.sin(a) * 70, 62, n=24))
        els.append(E(pet, "red", 5, 1500))
        els.append(E([circle(0, -40, 32)], "gold"))
        els.append(E([[(0, 60), (-20, 160), (0, 230)], [(-10, 150), (-120, 110), (-60, 170), (-10, 150)], [(0, 200), (110, 150), (60, 210), (0, 200)]], "ink", 4))
        els.append(E(cloud(-270, -190, 1.0) + cloud(270, -150, .8), "blue", 4, 1300))
        return els
    if kind == "pavilion":
        roof = [(-280, -40), (-240, -60), (-150, -110), (0, -170), (150, -110), (240, -60), (280, -40)]
        pillars = [[(-170, -70), (-170, 200)], [(170, -70), (170, 200)], [(-300, 200), (300, 200)], [(-170, 60), (170, 60)]]
        return [E([roof] + pillars), E(figure(-60, 200, .6)), E(figure(60, 200, .55)),
                E([circle(320, 120 + 0, 30, n=20), circle(300, 100, 26, n=20)], "red", 4), E(cloud(-280, -210, .8), "blue", 4)]
    if kind == "sword":
        blade = [[(-260, 170), (180, -170)], [(-245, 185), (195, -155)], [(180, -170), (215, -190), (195, -155)]]
        guard = [[(-280, 120), (-190, 210)]]
        hilt = [[(-235, 165), (-300, 230)]]
        lamp = [[(220, 210), (320, 210)], [(240, 210), (255, 160), (285, 160), (300, 210)], [(270, 160), (270, 130)]]
        flame = [[(270, 130), (255, 100), (270, 60), (285, 100), (270, 130)]]
        flags = [[(-330, -40), (-330, -230)], [(-330, -230), (-250, -205), (-330, -180)], [(-270, -60), (-270, -220)], [(-270, -220), (-200, -198), (-270, -176)]]
        return [E(blade + guard + hilt), E(lamp), E(flame, "gold", 5, 600), E(flags, "red", 4, 1200)]
    if kind == "moon_big":
        return [E([circle(0, -60, 170, n=70)], "gold", 6, 1200), E(cloud(-120, 40, 1.2) + cloud(150, -10, .9), "blue", 4, 1400),
                E([[(160, 200), (220, 150), (300, 140), (380, 150)], [(230, 150), (230, 210)], [(330, 145), (330, 210)]]),
                E(figure(-300, 220, .6, cup_hand=True)), E(cup(-273, 125, .14), "gold", 3, 600)]
    if kind == "two_moon":
        mount = [(-180, 210), (-60, 40), (0, 110), (70, 20), (180, 210)]
        return [E([circle(0, -190, 66)], "gold"), E([mount], "blue", 4), E([[(-380, 210), (-200, 210)], [(200, 210), (380, 210)]], width=4),
                E(figure(-290, 210, .6)), E(figure(290, 210, .6)),
                E([[(-280, 50), (-60, -170)], [(280, 50), (60, -170)]], "gold", 2, 1400)]
    if kind == "boat":
        arch = circle(-220, 60, 150, -180, 180, 30)
        bridge = [[(-400, 60), (-370, 60)], arch, [(-70, 60), (-40, 60)], [(-400, 10), (-40, 10)]]
        hull = [(80, 120), (120, 170), (320, 170), (370, 120), (80, 120)]
        cabin = [(150, 120), (160, 70), (270, 70), (280, 120)]
        mast = [(310, 120), (310, -30)]
        temple = [(220, -190), (280, -230), (340, -190), (320, -190), (320, -150), (240, -150), (240, -190)]
        return [E(bridge), E(waves(-380, 380, 200, 2, 8, 26), "blue", 4, 1600), E([hull, cabin, mast]),
                E([circle(120, 95, 12, n=12)], "gold", 4), E([circle(-280, -190, 46, 120, 220, 24), circle(-262, -200, 40, 130, 200, 24)], "gold", 4),
                E([temple], "red", 4), E([[(0, -210), (14, -198), (28, -210)], [(50, -240), (62, -230), (74, -240)]], width=4)]
    return []


# ---------------------------------------------------------------------------- layout helpers

X0, XR, TEXTW = 96, 984, 860


def header(label, title, y=290):
    f = font("Medium", 58)
    size = 58
    while size > 38 and f.getlength(title) > TEXTW:
        size -= 2
        f = font("Medium", size)
    return [TextEl(label, X0, y, "SemiBold", 34, "red", 700),
            TextEl(title, X0, y + 48, "Medium", size, "ink", 650),
            PathEl([[(X0, y + 140), (540, y + 136), (XR, y + 132)]], "red", 5, 2000)], y + 175


def bullets(items, y, size=40, gap=26):
    els = []
    f = font("Regular", size)
    for it in items:
        lines = wrap(it, f, TEXTW - 40)
        els.append(PathEl([circle(X0 + 8, y + size * .8, 8, n=12)], "red", 8, 400))
        for i, ln in enumerate(lines):
            els.append(TextEl(ln, X0 + 36, y + i * size * 1.34, "Regular", size, "ink", 1000))
        y += len(lines) * size * 1.34 + gap
    return els, y


def chrome(poem, step, total):
    """static decoration: series pill, seal tag, progress dots"""
    tag = "唐诗" if poem.get("dynasty") == "duong" else "宋词"
    s = seal_img(tag, 96)

    def fn(c):
        d = ImageDraw.Draw(c)
        f = font("SemiBold", 30)
        txt = "THƠ ĐƯỜNG · TỐNG"
        w = f.getlength(txt)
        d.rounded_rectangle([X0, 104, X0 + w + 44, 158], radius=27, fill=RED + (235,))
        d.text((X0 + 22, 131), txt, font=f, fill=(252, 244, 236, 255), anchor="lm")
        c.alpha_composite(s, (W - 96 - 96, 84))
        if total:
            xs = [X0 + 20 + i * 64 for i in range(total)]
            y = 214
            d.line([(xs[0], y), (xs[-1], y)], fill=(170, 150, 130, 255), width=3)
            for i, x in enumerate(xs):
                on = i + 1 == step
                d.ellipse([x - 14, y - 14, x + 14, y + 14], fill=(RED + (255,)) if on else (250, 238, 224, 255),
                          outline=RED + (255,), width=3)
    return Static(fn)


# ---------------------------------------------------------------------------- scenes

def build_scenes(P):
    """Returns list of dict(els=[...], say=str). Narration text decides each scene's length."""
    lines = P["lines"]
    long = len(lines) > 4 or max(len(l[0]) for l in lines) > 9
    N = 4 if long else 5
    d = P.get("draw", {})
    scenes = []
    rnd = random.Random(P["id"])

    # 0 title
    els = [chrome(P, 0, 0), WashEl(wash_mountains(W - 100, 520, rnd.randint(1, 99)), 50, 1180, 1.2)]
    tf = font("SemiBold", 86)
    tl = wrap(P["title_vi"].upper(), tf, TEXTW)
    y = 300
    for ln in tl:
        els.append(TextEl(ln, W / 2, y, "SemiBold", 86, "ink", 700, anchor="c"))
        y += 110
    zs = 150 if len(P["title_zh"]) <= 4 else (120 if len(P["title_zh"]) <= 6 else 96)
    els.append(TextEl(P["title_zh"], W / 2, y + 10, "cjk-black", zs, "red", 420, anchor="c"))
    y += zs * 1.5 + 20
    els.append(PathEl([[(300, y), (540, y - 5), (780, y)]], "red", 5, 1500))
    for ln in wrap(P["title_meaning"], font("Italic", 40), TEXTW):
        els.append(TextEl(ln, W / 2, y + 18, "Italic", 40, "gray", 900, anchor="c"))
        y += 56
    els += drawing(d.get("title", "terrace"), W / 2, max(y + 330, 1180), .95)
    scenes.append(dict(els=els, say=P["hook"]))

    # 1 author
    a = P["author"]
    hd, y = header("TÁC GIẢ", a["name"])
    els = [chrome(P, 1, N)] + hd
    els.append(ImgEl(seal_img(a["zh"], 280), W / 2 - 140, y + 10))
    els.append(TextEl(a["era"], W / 2, y + 310, "Medium", 40, "gray", 700, anchor="c"))
    b, _ = bullets(a["bullets"], y + 420, size=44, gap=34)
    scenes.append(dict(els=els + b, say=a["say"]))

    # 2 context
    c = P["context"]
    hd, y = header("BỐI CẢNH RA ĐỜI", c["title"])
    els = [chrome(P, 2, N)] + hd
    els += drawing(d.get("context", "terrace"), W / 2, y + 290, .8)
    els += [PathEl([circle(X0 + 70, y + 40, 66)], "red", 6, 1000),
            TextEl(c["year"], X0 + 70, y + 12, "SemiBold", 40 if len(c["year"]) <= 4 else 34, "red", 400, anchor="c")]
    pl = wrap(c["place"], font("Medium", 36), TEXTW)
    yy = y + 540
    for ln in pl:
        els.append(TextEl(ln, W / 2, yy, "Medium", 36, "gray", 800, anchor="c"))
        yy += 50
    b, _ = bullets(c["bullets"], yy + 40, size=38, gap=22)
    scenes.append(dict(els=els + b, say=c["say"]))

    if not long:
        # 3 original + Hán Việt
        hd, y = header("NGUYÊN VĂN", "Chữ Hán & phiên âm Hán Việt")
        els = [chrome(P, 3, N)] + hd
        y += 50
        step = min(262, (1540 - y) / float(len(lines)))
        for zh, hv, _ in lines:
            els.append(TextEl(zh, X0 + 40, y, "cjk", 86, "ink", 520))
            els.append(TextEl(hv, X0 + 44, y + 132, "Italic", 48, "blue", 900))
            y += step
        els.append(PathEl([[(X0 + 6, hd[-1].strokes[0][0][1] + 70), (X0 + 4, y - 40)]], "red", 4, 2400))
        scenes.append(dict(els=els, say=" ".join(l[1] for l in lines)))
        # 4 translation
        hd, y = header("DỊCH NGHĨA", "Lời thơ nói gì?")
        els = [chrome(P, 4, N)] + hd
        y += 50
        for i, (_, hv, tr) in enumerate(lines):
            els.append(PathEl([circle(X0 + 30, y + 38, 30)], "red", 4, 900))
            els.append(TextEl(str(i + 1), X0 + 30, y + 10, "SemiBold", 36, "red", 300, anchor="c"))
            els.append(TextEl(hv, X0 + 86, y - 4, "Italic", 38, "gray", 1100))
            yy = y + 56
            for ln in wrap(tr, font("Medium", 54), TEXTW - 86):
                els.append(TextEl(ln, X0 + 86, yy, "Medium", 54, "ink", 850))
                yy += 72
            y = yy + 80
        scenes.append(dict(els=els, say=" ".join(l[2] for l in lines)))
    else:
        fz, fh, ft = font("cjk", 48), font("Italic", 34), font("Medium", 38)
        rows = []
        for i, (zh, hv, tr) in enumerate(lines):
            tiers = [(l, "cjk", 48, "ink", 650, 68) for l in wrap_cjk(zh, fz, TEXTW - 76)]
            tiers += [(l, "Italic", 34, "blue", 1300, 46) for l in wrap(hv, fh, TEXTW - 76)]
            tiers += [(l, "Medium", 38, "ink", 1200, 52) for l in wrap(tr, ft, TEXTW - 76)]
            rows.append((i, tiers, sum(t[5] for t in tiers) + 40, hv + " " + tr))
        YTOP, YBOT = 490, 1640
        pages, cur, used = [], [], 0
        for r in rows:
            if cur and used + r[2] > YBOT - YTOP:
                pages.append(cur)
                cur, used = [], 0
            cur.append(r)
            used += r[2]
        pages.append(cur)
        for pi, pg in enumerate(pages):
            hd, y = header("NGUYÊN VĂN · DỊCH NGHĨA  %d/%d" % (pi + 1, len(pages)), "Đọc từng câu thơ")
            els = [chrome(P, 3, N)] + hd
            y = YTOP
            for i, tiers, hgt, _ in pg:
                els.append(PathEl([circle(X0 + 26, y + 36, 26)], "red", 4, 900))
                els.append(TextEl(str(i + 1), X0 + 26, y + 12, "SemiBold", 30, "red", 300, anchor="c"))
                yy = y
                for (txt, kind, size, col, sp, lh) in tiers:
                    els.append(TextEl(txt, X0 + 76, yy, kind, size, col, sp))
                    yy += lh
                y += hgt
            scenes.append(dict(els=els, say=" ".join(r[3] for r in pg)))

    # meaning
    m = P["meaning"]
    hd, y = header("Ý NGHĨA", m["title"])
    els = [chrome(P, N, N)] + hd
    ms = int(m.get("motif_size", 72) * 1.25)
    els.append(TextEl(m["motif"], W / 2, y + 10, "cjk-black", ms, "red", 420, anchor="c"))
    els += drawing(d.get("meaning", "timeline"), W / 2, y + 430, .78)
    if d.get("meaning", "timeline") == "timeline" and m.get("left"):
        els += [TextEl(m["left"], X0 + 20, y + 570, "Medium", 32, "gray", 700),
                TextEl(m["right"], XR - 20 - font("Medium", 32).getlength(m["right"]), y + 570, "Medium", 32, "gray", 700)]
    els.append(TextEl(m["caption"], W / 2, y + 640, "Italic", 38, "blue", 850, anchor="c"))
    b, _ = bullets(m["bullets"], y + 730, size=38, gap=22)
    scenes.append(dict(els=els + b, say=m["say"]))

    # outro
    els = [chrome(P, 0, 0), WashEl(wash_mountains(W - 100, 520, rnd.randint(100, 199)), 50, 1180, 1.2)]
    zs = 170 if len(P["title_zh"]) <= 4 else (130 if len(P["title_zh"]) <= 6 else 100)
    els.append(TextEl(P["title_zh"], W / 2, 330, "cjk-black", zs, "ink", 450, anchor="c"))
    y = 330 + zs * 1.5 + 20
    for ln in wrap(P["title_vi"], font("SemiBold", 70), TEXTW):
        els.append(TextEl(ln, W / 2, y, "SemiBold", 70, "red", 700, anchor="c"))
        y += 92
    els.append(PathEl([[(300, y + 20), (540, y + 15), (780, y + 20)]], "red", 5, 1500))
    els.append(TextEl(P["outro"], W / 2, y + 44, "Regular", 38, "gray", 900, anchor="c"))
    cta = "Theo dõi để nghe thêm thơ Đường – Tống"
    els.append(TextEl(cta, W / 2, y + 150, "SemiBold", 40, "ink", 900, anchor="c"))
    els.append(PathEl([[(W / 2 - 400, y + 222), (W / 2 + 400, y + 218)]], "gold", 6, 1800))
    els += drawing(d.get("title", "terrace"), W / 2, max(y + 560, 1230), .8)
    scenes.append(dict(els=els, say=P["outro_say"]))
    return scenes



# ---------------------------------------------------------------------------- series intro

def star(cx, cy, r=22):
    return [[(cx - r, cy), (cx + r, cy)], [(cx, cy - r), (cx, cy + r)],
            [(cx - r * .55, cy - r * .55), (cx + r * .55, cy + r * .55)], [(cx - r * .55, cy + r * .55), (cx + r * .55, cy - r * .55)]]


def phone_scene(cx, cy):
    """a phone playing a costume drama: hero in a robe raises a cup and recites"""
    ph = [(cx - 190, cy - 330), (cx + 190, cy - 330), (cx + 190, cy + 330), (cx - 190, cy + 330), (cx - 190, cy - 330)]
    notch = [[(cx - 40, cy - 305), (cx + 40, cy - 305)]]
    hx, foot = cx - 40, cy + 230
    robe = [(hx, foot - 210), (hx - 70, foot), (hx + 70, foot), (hx, foot - 210)]
    head = circle(hx, foot - 238, 28)
    bun = circle(hx, foot - 278, 12, n=12)
    arm = [(hx + 10, foot - 170), (hx + 70, foot - 220)]
    bubble = [(cx + 20, cy - 250), (cx + 170, cy - 250), (cx + 170, cy - 120), (cx + 70, cy - 120), (cx + 40, cy - 90),
              (cx + 45, cy - 120), (cx + 20, cy - 120), (cx + 20, cy - 250)]
    play = [(cx - 150, cy + 290), (cx + 150, cy + 290)]
    return [PathEl([ph] + notch, "ink", 6, 1500), PathEl([robe, head, bun, arm], "ink", 5, 1100),
            PathEl(cup(hx + 82, foot - 250, .22), "gold", 4, 600), PathEl([bubble], "red", 5, 1100),
            TextEl("诗", cx + 95, cy - 250, "cjk-black", 90, "red", 300, anchor="c"),
            PathEl([play, [(cx - 150, cy + 290), (cx - 20, cy + 290)]], "gold", 6, 1200),
            PathEl(star(cx + 250, cy - 300) + star(cx - 260, cy - 120, 16) + star(cx + 260, cy + 140, 14), "gold", 4, 900)]


def ear_scene(cx, cy):
    ear = [(cx - 60, cy + 40), (cx - 90, cy - 40), (cx - 70, cy - 130), (cx, cy - 170), (cx + 70, cy - 140),
           (cx + 90, cy - 60), (cx + 60, cy + 10), (cx + 30, cy + 60), (cx + 30, cy + 120), (cx - 10, cy + 150), (cx - 50, cy + 130)]
    inner = [(cx - 20, cy - 60), (cx, cy - 100), (cx + 40, cy - 90), (cx + 40, cy - 40), (cx + 10, cy - 10)]
    waves_ = [circle(cx + 150, cy - 40, 40 + 30 * k, -50, 100, 14) for k in range(3)]
    return [PathEl([ear, inner], "ink", 6, 1100), PathEl(waves_, "blue", 4, 1200),
            TextEl("?", cx - 260, cy - 200, "SemiBold", 140, "red", 300, anchor="c"),
            TextEl("?", cx + 300, cy - 190, "SemiBold", 110, "red", 300, anchor="c"),
            TextEl("?", cx - 200, cy + 40, "SemiBold", 90, "gold", 300, anchor="c")]


def build_intro_scenes(I, poems):
    sc = I["scenes"]
    rnd = random.Random("intro")
    scenes = []
    # 0 hook
    els = [chrome(I, 0, 0)]
    y = 300
    for ln, col in ((sc[0]["line1"], "ink"), (sc[0]["line2"], "red")):
        els.append(TextEl(ln, W / 2, y, "SemiBold", 92, col, 700, anchor="c"))
        y += 116
    for ln in wrap(sc[0]["sub"], font("Italic", 44), TEXTW - 40):
        els.append(TextEl(ln, W / 2, y + 10, "Italic", 44, "gray", 900, anchor="c"))
        y += 60
    els += phone_scene(W / 2, 1180)
    scenes.append(dict(els=els, say=sc[0]["say"]))
    # 1 problem
    hd, y = header(sc[1]["label"], sc[1]["title"])
    els = [chrome(I, 1, 4)] + hd + ear_scene(W / 2, y + 300)
    b, _ = bullets(sc[1]["bullets"], y + 600, size=52, gap=44)
    scenes.append(dict(els=els + b, say=sc[1]["say"]))
    # 2 the series
    hd, y = header(sc[2]["label"], sc[2]["title"])
    els = [chrome(I, 2, 4)] + hd + [ImgEl(seal_img("唐诗宋词", 230), W / 2 - 115, y + 20),
                                    PathEl(star(W / 2 + 190, y + 40) + star(W / 2 - 190, y + 200, 16), "gold", 4, 800)]
    yy = y + 320
    for i, item in enumerate(sc[2]["items"]):
        els.append(PathEl([circle(X0 + 38, yy + 44, 36)], "red", 5, 900))
        els.append(TextEl(str(i + 1), X0 + 38, yy + 14, "SemiBold", 42, "red", 300, anchor="c"))
        lines = wrap(item, font("Medium", 54), TEXTW - 110)
        for k, ln in enumerate(lines):
            els.append(TextEl(ln, X0 + 106, yy + k * 70, "Medium", 54, "ink", 900))
        yy += 70 * len(lines) + 78
    scenes.append(dict(els=els, say=sc[2]["say"]))
    # 3 line-up
    hd, y = header(sc[3]["label"], sc[3]["title"])
    els = [chrome(I, 3, 4)] + hd
    cw, ch = 410, 205
    for i, p in enumerate(poems[:8]):
        col, row = i % 2, i // 2
        x0 = X0 + col * (cw + 40)
        y0 = y + 20 + row * (ch + 28)
        box = [(x0, y0), (x0 + cw, y0 + 4), (x0 + cw - 4, y0 + ch), (x0 + 4, y0 + ch - 3), (x0, y0)]
        els.append(PathEl([box], "red" if i % 3 == 0 else "gold" if i % 3 == 1 else "blue", 4, 2600))
        zs = 58 if len(p["title_zh"]) <= 4 else 46
        els.append(TextEl(p["title_zh"], x0 + cw / 2, y0 + 22, "cjk-black", zs, "ink", 700, anchor="c"))
        els.append(TextEl(p["title_vi"], x0 + cw / 2, y0 + 120, "Medium", 34, "red", 1200, anchor="c"))
    scenes.append(dict(els=els, say=sc[3]["say"]))
    # 4 outro
    els = [chrome(I, 0, 0), WashEl(wash_mountains(W - 100, 520, rnd.randint(1, 99)), 50, 1180, 1.2)]
    els.append(TextEl("唐诗宋词", W / 2, 320, "cjk-black", 170, "ink", 500, anchor="c"))
    els.append(TextEl(sc[4]["line1"], W / 2, 600, "SemiBold", 72, "red", 700, anchor="c"))
    els.append(PathEl([[(260, 712), (540, 706), (820, 712)]], "red", 5, 1500))
    y = 740
    for ln in sc[4]["cta"]:
        els.append(TextEl(ln, W / 2, y, "SemiBold", 42, "ink", 900, anchor="c"))
        y += 64
    els.append(PathEl(star(170, 610) + star(910, 560, 18) + star(880, 760, 14), "gold", 4, 900))
    els += drawing("wine", W / 2, 1300, .8)
    scenes.append(dict(els=els, say=sc[4]["say"]))
    return scenes


# ---------------------------------------------------------------------------- "thơ vs từ" explainer

def build_tho_tu_scenes(X):
    sc = X["scenes"]
    rnd = random.Random("tho-tu")
    scenes = []
    # 0 hook: 诗 vs 词
    els = [chrome(X, 0, 0)]
    els.append(TextEl(sc[0]["line1"], W / 2, 300, "SemiBold", 96, "ink", 700, anchor="c"))
    y = 440
    for ln in wrap(sc[0]["sub"], font("Italic", 44), TEXTW - 40):
        els.append(TextEl(ln, W / 2, y, "Italic", 44, "gray", 900, anchor="c"))
        y += 60
    els.append(ImgEl(seal_img("诗", 300), 110, 760))
    els.append(TextEl("VS", W / 2, 840, "SemiBold", 96, "gold", 300, anchor="c"))
    els.append(ImgEl(seal_img("词", 300), W - 410, 760))
    els.append(TextEl("THƠ", 260, 1080, "SemiBold", 60, "red", 400, anchor="c"))
    els.append(TextEl("TỪ", W - 260, 1080, "SemiBold", 60, "red", 400, anchor="c"))
    els.append(PathEl(star(W / 2, 740, 24) + star(W / 2 - 40, 1010, 16) + star(W / 2 + 50, 1040, 14), "gold", 4, 900))
    els += drawing("moon_big", W / 2, 1420, .55)
    scenes.append(dict(els=els, say=sc[0]["say"]))
    # 1 thơ: uniform grid (Tĩnh dạ tứ, 4 × 5)
    hd, y = header(sc[1]["label"], sc[1]["title"])
    els = [chrome(X, 1, 4)] + hd
    rows = sc[1]["grid"]
    cell = 100
    gx = W / 2 - cell * len(rows[0]) / 2
    for r, row in enumerate(rows):
        yy = y + 20 + r * (cell + 14)
        box = [[(gx + k * cell, yy), (gx + (k + 1) * cell, yy)] for k in range(len(row))]
        els.append(PathEl([[(gx, yy), (gx + cell * len(row), yy), (gx + cell * len(row), yy + cell), (gx, yy + cell), (gx, yy)]]
                          + [[(gx + k * cell, yy), (gx + k * cell, yy + cell)] for k in range(1, len(row))], "gold", 3, 3000))
        for k, ch in enumerate(row):
            els.append(TextEl(ch, gx + k * cell + cell / 2, yy + 2, "cjk", 66, "ink", 300, anchor="c"))
        els.append(TextEl("%d chữ" % len(row), gx + cell * len(row) + 20, yy + 26, "Medium", 32, "red", 600))
    els.append(TextEl(sc[1]["caption"], W / 2, y + 20 + len(rows) * (cell + 14) + 10, "Italic", 36, "blue", 900, anchor="c"))
    b, _ = bullets(sc[1]["bullets"], y + 20 + len(rows) * (cell + 14) + 90, size=40, gap=26)
    scenes.append(dict(els=els + b, say=sc[1]["say"]))
    # 2 từ: ragged lines (Thủy điệu ca đầu)
    hd, y = header(sc[2]["label"], sc[2]["title"])
    els = [chrome(X, 2, 4)] + hd
    cell = 74
    for r, line in enumerate(sc[2]["lines"]):
        yy = y + 20 + r * (cell + 10)
        gx = X0 + 20
        lw = font("cjk", 62).getlength(line)
        els.append(TextEl(line, gx, yy - 6, "cjk", 62, "ink", 500))
        els.append(PathEl([[(gx, yy + cell), (gx + lw, yy + cell)]], "gold", 3, 2400))
        els.append(TextEl("%d chữ" % len(line), gx + lw + 24, yy + 16, "SemiBold", 32, "red", 400))
    yy = y + 20 + len(sc[2]["lines"]) * (cell + 10)
    els.append(TextEl(sc[2]["caption"], W / 2, yy + 6, "Italic", 36, "blue", 900, anchor="c"))
    b, _ = bullets(sc[2]["bullets"], yy + 80, size=40, gap=24)
    scenes.append(dict(els=els + b, say=sc[2]["say"]))
    # 3 comparison table
    hd, y = header(sc[3]["label"], sc[3]["title"])
    els = [chrome(X, 3, 4)] + hd
    c0, c1, c2, c3 = X0, X0 + 230, X0 + 545, XR
    ty = y + 20
    head_h, row_h = 90, 150
    nrows = len(sc[3]["rows"])
    bottom = ty + head_h + nrows * row_h
    grid = [[(c0, ty), (c3, ty)], [(c0, ty + head_h), (c3, ty + head_h)]] + \
           [[(c0, ty + head_h + k * row_h), (c3, ty + head_h + k * row_h)] for k in range(1, nrows + 1)] + \
           [[(c1, ty), (c1, bottom)], [(c2, ty), (c2, bottom)]]
    els.append(PathEl(grid, "ink", 3, 4200))
    els.append(TextEl("THƠ", (c1 + c2) / 2 - 30, ty + 18, "SemiBold", 44, "red", 600, anchor="c"))
    els.append(TextEl("诗", (c1 + c2) / 2 + 50, ty + 8, "cjk-black", 46, "red", 300, anchor="c"))
    els.append(TextEl("TỪ", (c2 + c3) / 2 - 30, ty + 18, "SemiBold", 44, "red", 600, anchor="c"))
    els.append(TextEl("词", (c2 + c3) / 2 + 42, ty + 8, "cjk-black", 46, "red", 300, anchor="c"))
    for k, (lab, a, b2) in enumerate(sc[3]["rows"]):
        ry = ty + head_h + k * row_h
        for txt, x0, w, kind, col in ((lab, c0, c1 - c0, "SemiBold", "gray"), (a, c1, c2 - c1, "Medium", "ink"), (b2, c2, c3 - c2, "Medium", "ink")):
            lines = wrap(txt, font(kind, 34), w - 30)
            top = ry + (row_h - len(lines) * 46) / 2 - 4
            for i, ln in enumerate(lines):
                els.append(TextEl(ln, x0 + 16, top + i * 46, kind, 34, col, 1100))
    els.append(TextEl(sc[3]["motto_zh"], W / 2, bottom + 40, "cjk-black", 78, "red", 400, anchor="c"))
    els.append(TextEl(sc[3]["motto_vi"], W / 2, bottom + 170, "Italic", 38, "blue", 900, anchor="c"))
    scenes.append(dict(els=els, say=sc[3]["say"]))
    # 4 tips
    hd, y = header(sc[4]["label"], sc[4]["title"])
    els = [chrome(X, 4, 4)] + hd
    yy = y + 40
    for i, (tip, ex) in enumerate(sc[4]["tips"]):
        els.append(PathEl([circle(X0 + 38, yy + 44, 36)], "red", 5, 900))
        els.append(TextEl(str(i + 1), X0 + 38, yy + 14, "SemiBold", 42, "red", 300, anchor="c"))
        for k, ln in enumerate(wrap(tip, font("SemiBold", 48), TEXTW - 110)):
            els.append(TextEl(ln, X0 + 106, yy + k * 64, "SemiBold", 48, "ink", 900))
            last = yy + k * 64
        yy = last + 74
        for k, ln in enumerate(wrap(ex, font("Italic", 38), TEXTW - 110)):
            els.append(TextEl(ln, X0 + 106, yy, "Italic", 38, "blue", 1100))
            yy += 52
        yy += 60
    scenes.append(dict(els=els, say=sc[4]["say"]))
    # 5 outro
    els = [chrome(X, 0, 0), WashEl(wash_mountains(W - 100, 520, rnd.randint(1, 99)), 50, 1180, 1.2)]
    els.append(TextEl("诗 · 词", W / 2, 320, "cjk-black", 170, "ink", 500, anchor="c"))
    y = 600
    for ln in wrap(sc[5]["line1"], font("SemiBold", 64), TEXTW):
        els.append(TextEl(ln, W / 2, y, "SemiBold", 64, "red", 700, anchor="c"))
        y += 84
    els.append(PathEl([[(260, y + 16), (540, y + 10), (820, y + 16)]], "red", 5, 1500))
    y += 44
    for ln in sc[5]["cta"]:
        els.append(TextEl(ln, W / 2, y, "SemiBold", 42, "ink", 900, anchor="c"))
        y += 64
    els.append(PathEl(star(170, 610) + star(910, 560, 18), "gold", 4, 900))
    els += drawing("moon_big", W / 2, 1330, .7)
    scenes.append(dict(els=els, say=sc[5]["say"]))
    return scenes


EXTRAS = {"tho-va-tu": build_tho_tu_scenes}

# ---------------------------------------------------------------------------- timeline + rendering

GAP, ENTER, EXIT, FADE, VOICE_AT = 0.18, 0.45, 0.55, 0.4, 0.35
OFF = (900, 2200)


def plan(scene, voice_len):
    """Fit the drawing to the narration: slow it a little when the voice is much longer."""
    natural = sum(el.dur for el in scene["els"] if not isinstance(el, Static)) + GAP * len(scene["els"])
    stretch = 1.0
    if voice_len and natural < voice_len * 0.75:
        stretch = min(1.6, voice_len * 0.75 / max(natural, 0.1))
    t = ENTER
    items = []
    for el in scene["els"]:
        if isinstance(el, Static):
            continue
        dur = el.dur * stretch
        items.append((t, t + dur, el))
        t += dur + GAP
    end_write = t - GAP
    hold = 1.6 if voice_len else 2.5
    total = max(end_write + EXIT + hold, VOICE_AT + voice_len + 0.9) + FADE
    return items, end_write, total


def render_scene(scene, voice_len, out=None, still_t=None):
    items, end_write, total = plan(scene, voice_len)
    bg = paper()
    done = bg.copy()
    for el in scene["els"]:
        if isinstance(el, Static):
            el.draw(done, 1)
    nfr = int(round(total * FPS))
    writing = []
    proc = None
    tmp = None
    if out:
        tmp = str(out)[:-4] + ".part.mp4"
        proc = subprocess.Popen([FFMPEG, "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (W, H),
                                 "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
                                 "-pix_fmt", "yuv420p", tmp], stdin=subprocess.PIPE)
    idx = 0
    H_ = hand()
    bg_rgb = bg.convert("RGB")
    last_pos = OFF
    frames = [int(round(still_t * FPS))] if still_t is not None else range(nfr)
    if still_t is not None:
        # bake everything that finished before still_t
        pass
    for fi in frames:
        t = fi / float(FPS)
        while idx < len(items) and t >= items[idx][1]:
            items[idx][2].draw(done, 1)
            e = items[idx][2].end()
            if e is not None:
                last_pos = e
            idx += 1
        c = done.copy()
        pos = None
        w = False
        if idx < len(items):
            s, e, el = items[idx]
            if t >= s:
                pos = el.draw(c, (t - s) / (e - s))
                w = pos is not None
                if pos is None:
                    pos = None
            else:
                st = el.start()
                if st is None:
                    pos = None
                else:
                    p0 = s - (GAP if idx > 0 else ENTER)
                    prev = last_pos if last_pos else OFF
                    k = ease((t - p0) / max(1e-3, s - p0))
                    pos = (prev[0] + (st[0] - prev[0]) * k, prev[1] + (st[1] - prev[1]) * k)
                    if last_pos == OFF and k <= 0:
                        pos = None
        else:
            k = ease((t - end_write) / EXIT)
            if k < 1 and last_pos and last_pos != OFF:
                pos = (last_pos[0] + (OFF[0] - last_pos[0]) * k, last_pos[1] + (OFF[1] - last_pos[1]) * k)
        if pos is not None:
            c.alpha_composite(H_, (int(pos[0] - TIP[0]), int(pos[1] - TIP[1])))
        img = c.convert("RGB")
        fo = (t - (total - FADE)) / FADE
        if fo > 0:
            img = Image.blend(img, bg_rgb, min(1.0, fo))
        writing.append(1 if w else 0)
        if proc:
            proc.stdin.write(img.tobytes())
        else:
            return img
    proc.stdin.close()
    if proc.wait() != 0:
        raise RuntimeError("ffmpeg failed while encoding " + str(out))
    os.replace(tmp, str(out))
    return writing, total


# ---------------------------------------------------------------------------- voice

def _clean(text):
    return re.sub(r"\s{2,}", " ", text.replace("~", "khoảng ")).strip()


async def _edge(text, path, rate=None):
    import edge_tts
    part = str(path) + ".part"
    for attempt in range(5):   # backoff 2,4,8,16 s like demo.edge_save; the free endpoint drops some requests or hangs: timeout + bounded retry
        try:
            await asyncio.wait_for(edge_tts.Communicate(_clean(text), VOICE, rate=rate or VOICE_RATE,
                                                        pitch=VOICE_PITCH).save(part), 60)
            if os.path.getsize(part) == 0:
                raise RuntimeError("empty audio file")
            os.replace(part, str(path))
            return
        except Exception as e:
            if os.path.exists(part):
                os.remove(part)
            if attempt == 4:
                raise
            print("   retry %d after: %s" % (attempt + 1, str(e)[:80] or type(e).__name__))
            await asyncio.sleep(2 * 2 ** attempt)


def make_voice(scenes, work, mode, rate=None):
    """Returns per-scene wav paths (or None) and lengths."""
    paths, lens = [], []
    for i, sc in enumerate(scenes):
        if mode == "none":
            words = len(sc["say"].split())
            paths.append(None)
            lens.append(words / 3.1)
            continue
        mp3 = work / ("voice_%02d.mp3" % i)
        wav = work / ("voice_%02d.wav" % i)
        if not wav.exists():
            print("🎙️  scene %d/%d" % (i + 1, len(scenes)))
            asyncio.run(_edge(sc["say"], mp3, rate))
            run([FFMPEG, "-v", "error", "-y", "-i", str(mp3), "-ar", "48000", "-ac", "1", str(wav)])
        paths.append(wav)
        lens.append(wav_seconds(wav))
    return paths, lens


# ---------------------------------------------------------------------------- audio mix

def build_audio(work, durations, voice_paths, writing, music, out_wav):
    total = sum(durations)
    # 1. voice track: each scene's clip at VOICE_AT, padded to the scene length
    parts = []
    for i, (d, vp) in enumerate(zip(durations, voice_paths)):
        part = work / ("vpart_%02d.wav" % i)
        if vp:
            run([FFMPEG, "-v", "error", "-y", "-i", str(vp), "-af",
                 "adelay=%d,apad=whole_dur=%.3f,atrim=0:%.3f" % (int(VOICE_AT * 1000), d, d), "-ar", "48000", "-ac", "1", str(part)])
        else:
            run([FFMPEG, "-v", "error", "-y", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono", "-t", "%.3f" % d, str(part)])
        parts.append(part)
    lst = work / "vparts.txt"
    lst.write_text("".join("file '%s'\n" % p.name for p in parts))
    voice = work / "voice_track.wav"
    run([FFMPEG, "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(voice)])
    # 2. marker track from the writing flags (pure Python byte copying)
    with wave.open(str(ASSETS / "marker.wav"), "rb") as m:
        mrate, mw, mframes = m.getframerate(), m.getsampwidth(), m.readframes(m.getnframes())
    per = int(mrate / FPS) * mw
    loop_len = len(mframes)
    silence = b"\x00" * per
    out = bytearray()
    pos = 0
    for f in writing:
        if f:
            if pos + per > loop_len:
                pos = 0
            out += mframes[pos:pos + per]
            pos += per
        else:
            out += silence
    marker = work / "marker_track.wav"
    with wave.open(str(marker), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(mw)
        w.setframerate(mrate)
        w.writeframes(bytes(out))
    # 3. mix: music ducked under the voice, soft marker
    mus = ASSETS / ("music_%s.m4a" % music)
    fc = ("[0:a]aloop=loop=-1:size=2e9,atrim=0:%.3f,volume=0.30,afade=t=in:d=1.5,afade=t=out:st=%.3f:d=2.5[m];"
          "[1:a]asplit=2[v1][v2];"
          "[m][v1]sidechaincompress=threshold=0.03:ratio=8:attack=20:release=500[md];"
          "[2:a]lowpass=f=5000,volume=0.11[mk];"
          "[md][v2][mk]amix=inputs=3:normalize=0,loudnorm=I=-16:TP=-1.5:LRA=11[out]") % (total, max(0, total - 2.5))
    run([FFMPEG, "-v", "error", "-y", "-i", str(mus), "-i", str(voice), "-i", str(marker), "-filter_complex", fc,
         "-map", "[out]", "-ar", "48000", "-ac", "2", str(out_wav)])



# ---------------------------------------------------------------------------- Google Drive

def _load_env():
    env = ROOT / ".env"
    if not env.exists():
        return
    for line in env.read_text(encoding="utf-8").splitlines():
        m = re.match(r"\s*([A-Z0-9_]+)\s*=\s*(.*)$", line)
        if m and m.group(1) not in os.environ:
            os.environ[m.group(1)] = m.group(2).strip().strip('"').strip("'")


def upload_all_to_drive():
    """Upload every poetry folder to DRIVE_FOLDER_ID/sport/<folder>/ (same layout as the exercise videos).
    A folder whose video.mp4 is already on Drive with the same MD5 is skipped; local files are kept."""
    import hashlib
    _load_env()
    os.chdir(str(ROOT))   # drive_upload keeps its OAuth token in the project root
    sys.path.insert(0, str(ROOT))
    import drive_upload as du
    root = os.environ.get("DRIVE_FOLDER_ID", "").strip()
    if not root:
        print("DRIVE_FOLDER_ID chưa có trong .env")
        return 1
    st = load_state()
    s = du._session()
    sport = du._find_or_create_folder(s, "sport", root)
    failed = 0
    for key, info in st.items():
        folder = Path(info["folder"])
        video = folder / "video.mp4"
        if not video.is_file():
            continue
        local_md5 = hashlib.md5(video.read_bytes()).hexdigest()
        if info.get("drive_md5") == local_md5:
            continue
        safe = folder.name.replace("'", "\\'")
        q = "name = '%s' and '%s' in parents and mimeType = '%s' and trashed = false" % (safe, sport, du.FOLDER_MIME)
        found = du._check(s.get(du.API + "/files", params={"q": q, "fields": "files(id)", "pageSize": 1})).json()["files"]
        if found:
            fid = du._find_file(s, "video.mp4", found[0]["id"])
            if fid:
                md5 = du._check(s.get(du.API + "/files/" + fid, params={"fields": "md5Checksum"})).json().get("md5Checksum")
                if md5 == local_md5:
                    print("✓ đã có trên Drive: " + folder.name)
                    info["drive_md5"] = local_md5
                    info["drive"] = "https://drive.google.com/drive/folders/" + found[0]["id"]
                    save_state(st)
                    continue
        try:
            link = du.upload_video_folder(folder, "", path=["sport"], replace_existing=True)
        except Exception as e:
            failed += 1
            print("[DRIVE_FAILED] %s: %s" % (folder.name, " ".join(str(e).split())[:160]))
            continue
        info["drive_md5"] = local_md5
        info["drive"] = link
        save_state(st)
        print("☁️  " + folder.name + " → " + link)
    return 1 if failed else 0

# ---------------------------------------------------------------------------- pipeline

def load():
    return json.loads(POEMS.read_text(encoding="utf-8"))


def load_state():
    return json.loads(STATE.read_text(encoding="utf-8")) if STATE.exists() else {}


def save_state(st):
    tmp = STATE.with_suffix(".tmp")
    tmp.write_text(json.dumps(st, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(str(tmp), str(STATE))


def out_base(arg):
    if arg:
        return Path(arg).expanduser()
    try:
        sys.path.insert(0, str(ROOT))
        import video_paths
        return video_paths.base_dir("sport")
    except Exception:
        return Path("~/Documents/tiktok_video/sport").expanduser()


def post_text(P):
    if P.get("caption"):
        return "%s\n\n%s\n\n---\nGiọng đọc: edge-tts (%s). Nhạc nền: tự tạo trong dự án.\n" % (
            P["caption"], " ".join(P.get("hashtags", [])), VOICE)
    tags = " ".join(P.get("hashtags", []))
    return ("%s (%s) – %s\n%s\n\n%s\n\n"
            "---\nGiọng đọc: edge-tts (%s). Nhạc nền: tự tạo trong dự án. Font: Fira Sans, Noto Serif SC (OFL).\n"
            "Checklist đăng: tiêu đề, hashtag, ảnh bìa (giây 2–3), không gắn giỏ hàng.\n") % (
        P["title_vi"], P["title_zh"], P["author"]["name"], P["hook"], tags, VOICE)


def make_video(P, base, voice_mode="edge", scenes=None):
    scenes = scenes or build_scenes(P)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    folder = base / ("%s_tho-%s" % (stamp, P["id"]))
    work = folder / "_work"
    work.mkdir(parents=True, exist_ok=True)
    print("📜 %s → %s" % (P["title_vi"], folder))
    vpaths, vlens = make_voice(scenes, work, voice_mode, P.get("voice_rate"))
    writing, durs, files = [], [], []
    for i, sc in enumerate(scenes):
        f = work / ("s%02d.mp4" % i)
        w, d = render_scene(sc, vlens[i] if voice_mode != "none" else 0.0, f)
        if voice_mode == "none":
            pass
        writing += w
        durs.append(len(w) / float(FPS))
        files.append(f)
        print("   🎬 scene %d/%d  %.1fs" % (i + 1, len(scenes), durs[-1]))
    lst = work / "list.txt"
    lst.write_text("".join("file '%s'\n" % f.name for f in files))
    silent = work / "video_silent.mp4"
    run([FFMPEG, "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(silent)])
    mix = work / "mix.wav"
    build_audio(work, durs, vpaths, writing, P.get("music", "calm"), mix)
    tmp = folder / "video.part.mp4"
    run([FFMPEG, "-v", "error", "-y", "-i", str(silent), "-i", str(mix), "-map", "0:v", "-map", "1:a", "-c:v", "copy",
         "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(tmp)])
    os.replace(str(tmp), str(folder / "video.mp4"))
    (folder / "post.txt").write_text(post_text(P), encoding="utf-8")
    # Studio (backend/app/api/studio.py) lists every VIDEO_ROOT/sport folder with video.mp4; without
    # product.json it is view-only and takes its title, caption and hashtags from script.json.
    (folder / "script.json").write_text(json.dumps(dict(
        kind="poetry", tts_provider="edge" if voice_mode == "edge" else "none", poem_id=P["id"],
        caption=P.get("caption") or "Thơ %s · %s (%s) – %s\n%s" % (
            "Đường" if P.get("dynasty") == "duong" else "Tống", P["title_vi"], P["title_zh"], P["author"]["name"], P["hook"]),
        hashtags=P.get("hashtags", [])), ensure_ascii=False, indent=1), encoding="utf-8")
    (folder / "poem.json").write_text(json.dumps(P, ensure_ascii=False, indent=1), encoding="utf-8")
    (folder / "narration.json").write_text(json.dumps(
        [dict(scene=i, say=s["say"], seconds=round(d, 2)) for i, (s, d) in enumerate(zip(scenes, durs))],
        ensure_ascii=False, indent=1), encoding="utf-8")
    if os.environ.get("POETRY_KEEP_WORK") != "1":
        for p in work.iterdir():
            try:
                p.unlink()
            except OSError:
                pass
        try:
            work.rmdir()
        except OSError:
            pass
    print("✅ %s  (%.0fs)" % (folder / "video.mp4", sum(durs)))
    return folder


def main(argv=None):
    ap = argparse.ArgumentParser(description="Tang/Song poetry explainer videos")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--list", action="store_true")
    g.add_argument("--poem")
    g.add_argument("--next", action="store_true")
    g.add_argument("--all", action="store_true")
    g.add_argument("--intro", action="store_true", help="the series intro video (poems.json → intro)")
    g.add_argument("--drive", action="store_true", help="upload every poetry video to Google Drive (sport/)")
    g.add_argument("--extra", help="a stand-alone explainer from poems.json → extras (e.g. tho-va-tu)")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--voice", choices=["edge", "none"], default="edge")
    ap.add_argument("--output-dir")
    ap.add_argument("--still", type=int, help="with --poem: save a preview frame of this scene and stop")
    ap.add_argument("--at", default="end", help="with --still: seconds into the scene, or 'end'")
    a = ap.parse_args(argv)
    data = load()
    st = load_state()
    poems = data["poems"]
    if a.drive:
        return upload_all_to_drive()
    if a.list:
        for p in poems:
            print("%-28s %-22s %s" % (p["id"], p["title_vi"], st.get(p["id"], {}).get("folder", "-")))
        return 0
    if a.intro or a.extra:
        key = "_intro" if a.intro else "_extra_" + a.extra
        if key in st and not a.force and a.still is None:
            print("Video đã có: %s (dùng --force để làm lại)" % st[key]["folder"])
            return 0
        if a.intro:
            I = data["intro"]
            scenes = build_intro_scenes(I, poems)
        else:
            I = data.get("extras", {}).get(a.extra)
            if not I or a.extra not in EXTRAS:
                print("unknown extra: " + a.extra)
                return 2
            scenes = EXTRAS[a.extra](I)
        if a.still is not None:
            sc = scenes[a.still]
            items, ew, total = plan(sc, 0)
            img = render_scene(sc, 0, None, ew + EXIT + .2 if a.at == "end" else float(a.at))
            out = Path("poetry_still_%s_%d.jpg" % (I["id"], a.still))
            img.save(str(out), quality=90)
            print(out)
            return 0
        folder = make_video(I, out_base(a.output_dir), a.voice, scenes)
        st = load_state()
        st[key] = dict(folder=str(folder), made_at=datetime.now().isoformat(timespec="seconds"), voice=a.voice)
        save_state(st)
        return 0
    if a.poem:
        todo = [p for p in poems if p["id"] == a.poem]
        if not todo:
            print("unknown poem id: " + a.poem)
            return 2
    else:
        todo = [p for p in poems if a.force or p["id"] not in st]
        if a.next:
            todo = todo[:1]
    if a.still is not None:
        sc = build_scenes(todo[0])[a.still]
        items, ew, total = plan(sc, 0)
        t = ew + EXIT + .2 if a.at == "end" else float(a.at)
        img = render_scene(sc, 0, None, t)
        out = Path("poetry_still_%s_%d.jpg" % (todo[0]["id"], a.still))
        img.save(str(out), quality=90)
        print(out)
        return 0
    base = out_base(a.output_dir)
    for p in todo:
        if p["id"] in st and not a.force and not a.poem:
            continue
        folder = make_video(p, base, a.voice)
        st = load_state()
        st[p["id"]] = dict(folder=str(folder), made_at=datetime.now().isoformat(timespec="seconds"), voice=a.voice)
        save_state(st)
    if not todo:
        print("Không còn bài nào chưa có video (dùng --force để làm lại).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
