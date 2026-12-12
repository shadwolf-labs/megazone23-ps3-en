"""Battle screen pictures (2d/system/battle/battle_01..03.dds) in English.

battle_01 / battle_03: command plates are 472x248 cells (battle_cmd.csv draws cmdU,cmdV,472,248; the code picks
the cell). battle_01 cells start at (0,0), battle_03 command cells at y 864 and 1112. Each cell holds an optional
"LEVEL :" label (already English, kept) and the command word: white with a blue glow, centred. The word rows are
cleared to transparent and the English drawn at the same centre and a similar letter height.
battle_02: enemy name plates, 312x88 cells (battle_enemystate/bossstate.csv: plate_nameU/V,312,88) in three
columns x 88/400/712, white letters with a dark outline (normal) or a bright green outline (selected),
left aligned at cell x+48.
battle_03 1024,464..784 (528x80, battle_mystate.csv): the End Turn / Cancel menu and its message line.
Kept as drawn (already English): ATTACK POINT, LEVEL, EVE SYSTEM, LOSE / GAME OVER, digits, km/h, Speed, HP."""
import os
from PIL import Image, ImageFont
import numpy as np
import pictext

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
IPK = os.path.join(ROOT, "work", "ipk")
FONT = os.path.join(IPK, "font", "FOT-NewRodinPro-B.otf")
CW, CH = 472, 248

# (file, column, row) of the command cell -> English
CMDS = {
    ("battle_01", 2, 0): "Command", ("battle_01", 3, 0): "Gun Hold",
    ("battle_01", 0, 1): "Kick", ("battle_01", 1, 1): "Saber & Shot", ("battle_01", 2, 1): "End Turn",
    ("battle_01", 3, 1): "Download",
    ("battle_01", 0, 2): "Lock-On", ("battle_01", 1, 2): "Auto Lock-On", ("battle_01", 2, 2): "Targeting...",
    ("battle_01", 3, 2): "Target Locked",
    ("battle_01", 0, 3): "Punch", ("battle_01", 1, 3): "Shoulder Attack", ("battle_01", 2, 3): "Saber",
    ("battle_01", 3, 3): "Burst Shot",
    ("battle_01", 0, 4): "Rough Shot", ("battle_01", 1, 4): "Double Shot", ("battle_01", 2, 4): "Shot",
    ("battle_01", 3, 4): "Guard",
    ("battle_01", 0, 5): "Counter Stance", ("battle_01", 1, 5): "Cancel",
    ("battle_03", 0, 0): "Full Throttle", ("battle_03", 1, 0): "Slalom", ("battle_03", 2, 0): "Transform",
    ("battle_03", 3, 0): "Brake", ("battle_03", 0, 1): "Boost",
}
CELL_Y0 = {"battle_01": 0, "battle_03": 864}
# cells where the blue bar above the word touches the word's glow: the word starts at this row of the cell
WORD_TOP = {("battle_01", 2, 0): 134, ("battle_01", 0, 3): 134, ("battle_01", 1, 3): 134}
W_MAX = 300   # widest original word is 295 px; the plate's inner area is about 350 px
GLOW = (4, (0, 160, 240), 1.9)

# enemy names: (column x, row) -> English; even/odd variants are told apart by their outline colour
NAMES = {
    (712, 0): "Hargun", (712, 1): "Hargun", (712, 2): "Hargun Kai", (712, 3): "Hargun Kai",
    (712, 4): "Type-7 Hargun", (712, 5): "Type-7 Hargun", (712, 6): "Flagga", (712, 7): "Flagga",
    (712, 8): "Escort Vehicle", (712, 9): "Escort Vehicle", (712, 10): "Type-7 Kai",
    (400, 6): "Type-7 Kai", (400, 7): "Armored Carrier", (400, 8): "Armored Carrier",
    (400, 9): "Saria's Mech", (400, 10): "Saria's Mech",
    (88, 6): "Zavrau Tau", (88, 7): "Zavrau Tau", (88, 8): "Garland", (88, 9): "Garland",
}
NW, NH = 312, 88
NAME_SIZE = 34

# End Turn menu (battle_03, x 1024, 528x80): y -> (text, outline colour or None)
MENU = {464: ("End Turn", (0, 0, 0, 255)), 544: ("End Turn", (32, 248, 0, 255)),
        624: ("Cancel", (0, 0, 0, 255)), 704: ("Cancel", (32, 248, 0, 255)),
        784: ("End your turn?", None)}


def load(name):
    return Image.open(os.path.join(IPK, "2d", "system", "battle", name + ".dds")).convert("RGBA")


def fit(text, size, w_max, narrow=0.72, **kw):
    """Keep the size and narrow the letters (down to `narrow`) to fit w_max; then shrink if still too wide."""
    pad_extra = 2 * kw.get("stroke", 0)
    for sz in range(size, 7, -1):
        w = ImageFont.truetype(FONT, sz).getlength(text) + pad_extra
        if w <= w_max: return pictext.text_layer(text, FONT, sz, **kw)
        if w * narrow <= w_max: return pictext.text_layer(text, FONT, sz, stretch=w_max / w, **kw)
    return pictext.text_layer(text, FONT, 8, **kw)


def bands(alpha, thr=30):
    m = (alpha > thr).any(1); out = []; s = None
    for i, v in enumerate(m):
        if v and s is None: s = i
        if not v and s is not None: out.append((s, i)); s = None
    if s is not None: out.append((s, len(m)))
    return out


def word_box(a, x, y, key):
    """Rows (in the picture) of the command word in the cell and its core ink box (alpha>200)."""
    sub = a[y:y + CH, x:x + CW, 3]
    bs = bands(sub); s, e = bs[-1]
    prev = bs[-2][1] if len(bs) > 1 else 0
    if key in WORD_TOP: s = prev = WORD_TOP[key]
    core = sub[s:e] > 200
    ys = np.where(core.any(1))[0]; xs = np.where(core.any(0))[0]
    return y + max(prev, s - 8), y + e, (x + xs.min(), y + s + ys.min(), x + xs.max() + 1, y + s + ys.max() + 1)


def draw_word(im, text, box, cell, w_max):
    x0, y0, x1, y1 = box; cx0, cy0, cx1, cy1 = cell
    size = round((y1 - y0) / 0.95)
    lay = fit(text, size, w_max, glow=GLOW)
    cx = (x0 + x1) / 2; cy = (y0 + y1) / 2
    # vertical: centre the capital height on the old word's centre
    f = ImageFont.truetype(FONT, lay.info["size"]); hy0, hy1 = f.getbbox("H")[1], f.getbbox("H")[3]
    base = cy + (hy1 - hy0) / 2
    layer = Image.new("RGBA", im.size, (0, 0, 0, 0)); pictext.put(layer, lay, cx, base, "ms")
    # never draw outside the cell
    clip = Image.new("RGBA", im.size, (0, 0, 0, 0)); clip.paste(layer.crop(cell), cell[:2])
    im.alpha_composite(clip)


def commands(name):
    im = load(name); a = np.asarray(im).copy(); jobs = []
    for (f, c, r), text in CMDS.items():
        if f != name: continue
        x, y = CW * c, CELL_Y0[f] + CH * r
        ys, ye, box = word_box(a, x, y, (f, c, r))
        a[ys:y + CH, x:x + CW] = 0   # word rows (with the faint end of its glow) down to the cell end
        jobs.append((text, box, (x, y, x + CW, y + CH)))
    im = Image.fromarray(a)
    for text, box, cell in jobs:
        draw_word(im, text, box, cell, W_MAX)
    return im


def charge(im):
    """battle_03: "Charge" (チャージ) under the blue bar at about (1790, 580); its cell is chosen by the code."""
    a = np.asarray(im).copy(); sub = a[545:640, 1640:1940, 3] > 200
    ys = np.where(sub.any(1))[0]; xs = np.where(sub.any(0))[0]
    box = (1640 + xs.min(), 545 + ys.min(), 1640 + xs.max() + 1, 545 + ys.max() + 1)
    assert not (a[545:640, 1552:1640, 3].any() or a[545:640, 1940:2024, 3].any())
    a[545:640, 1640:1940] = 0; im = Image.fromarray(a)
    draw_word(im, "Charge", box, (1640, 545, 1940, 640), 280)
    return im


def names(im):
    a = np.asarray(im).copy(); jobs = []
    for (x, r), text in NAMES.items():
        y = NH * r; sub = a[y:y + NH, x:x + NW]
        core = sub[..., 3] > 200
        ys = np.where(core.any(1))[0]; xs = np.where(core.any(0))[0]
        # outline colour: the commonest strong non-white colour
        px = sub[core]; px = px[px[:, :3].min(1) < 200]
        green = px[:, 1].mean() > 150
        jobs.append((text, x + xs.min(), y + (ys.min() + ys.max() + 1) / 2, ys.max() + 1 - ys.min(), green))
        a[y:y + NH, x:x + NW] = 0
    im = Image.fromarray(a)
    for text, lx, cy, h, green in jobs:
        stroke = (0, 248, 0, 255) if green else (8, 26, 10, 255)
        size = NAME_SIZE   # one size for all names; long names are narrowed
        lay = fit(text, size, NW - 48 - 8, stroke=3, stroke_fill=stroke)
        f = ImageFont.truetype(FONT, lay.info["size"]); hb = f.getbbox("H")
        pictext.put(im, lay, lx, cy + (hb[3] - hb[1]) / 2, "ls")
    return im


def menu(im):
    a = np.asarray(im).copy(); jobs = []
    for y, (text, stroke) in MENU.items():
        sub = a[y:y + 80, 1024:1552, 3] > 200
        ys = np.where(sub.any(1))[0]
        jobs.append((y, text, stroke, ys.min(), ys.max() + 1))
        a[y:y + 80, 1024:1552] = 0
    im = Image.fromarray(a)
    for y, text, stroke, t, b in jobs:
        kw = dict(stroke=3, stroke_fill=stroke) if stroke else {}
        size = 46 if stroke else 50   # caps about as tall as the kana were
        lay = fit(text, size, 528 - 24, **kw)
        f = ImageFont.truetype(FONT, lay.info["size"]); hb = f.getbbox("H")
        cell = Image.new("RGBA", (528, 80), (0, 0, 0, 0))
        pictext.put(cell, lay, 264, (t + b) / 2 + (hb[3] - hb[1]) / 2, "ms")
        im.alpha_composite(cell, (1024, y))
    return im


def pictures():
    b1 = commands("battle_01")
    b3 = menu(charge(commands("battle_03")))
    b2 = names(load("battle_02"))
    return {"2d/system/battle/battle_01.dds": b1, "2d/system/battle/battle_02.dds": b2,
            "2d/system/battle/battle_03.dds": b3}
