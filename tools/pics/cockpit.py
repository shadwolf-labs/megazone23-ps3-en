"""Cockpit screens (2d/system/cockpit/*.dds) in English.

Rectangles come from the layout CSVs beside the pictures (cockpit_main/map1-3/map_info/info/shutdown/machine/
battlecmd/btlcmd_*.csv); cells picked by the code (curr_area, targetU/V, start/target/passU/V) follow the same
grids. Each word keeps its own rectangle.

Text style: most words are drawn by "restyle": the look of the original word (fill colour, then outline / glow /
halo colour ring by ring outwards, 1 px per ring) is measured from the original cell and painted around the
English letters (rendered 4x and reduced, so edges stay smooth). Labels on opaque plates (menu buttons, AREA
plates, SYSTEM panel) are drawn with an explicit fill / outline / drop shadow sampled from the original, after
the Japanese is erased: the plate is rebuilt from the same pixel of the other plates where that pixel is not
lettering, the rest filled smoothly from the surrounding pixels.

cockpit_01: info ticker lines (y 1952 / 2000), SYSTEM "destination / are you sure?" panel. The "COCKPIT" title
  and "Multi Monitor" are English already; the "select / OK / cancel" hint at x 1070-1700, y 1225-1265 lies
  outside every rectangle the CSVs use (not shown), so it is left alone.
cockpit_02: 15 menu buttons, 22 AREA plates (512x96), small coloured place lists (176x64).
cockpit_03: route-map place names (272x112), Hideout 3 cells, info ticker lines (y 1760/1808/1856).
cockpit_04: destination names (336x96 grid), small coloured place lists (176x64).
cockpit_05: all English already (SYSTEM, SAVE, LOAD, DELETE, CANCEL) - not redrawn.
cockpit_mm_bcs_00: machine monitor labels, Beam/Rifle, rounds suffix, battle command names, category titles.
cockpit_mm_bcs_01: battle command help lines (ticker; the CSV scrolls each line up to a fixed end x, which is
  the line's width limit)."""
import os
from PIL import Image, ImageFont, ImageFilter
import numpy as np
import pictext

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
IPK = os.path.join(ROOT, "work", "ipk")
FONT = os.path.join(IPK, "font", "FOT-NewRodinPro-B.otf")
SS = 4          # supersampling for drawn text
KANJI_EM = 0.96  # ink height of a kanji / font size in NewRodin B

def load(name):
    return Image.open(os.path.join(IPK, "2d", "system", "cockpit", name + ".dds")).convert("RGBA")

# ---------------------------------------------------------------- generic helpers
def dilate(m, n):
    """Grow a bool mask by n px (alternating square / cross steps -> roughly round)."""
    if n <= 0: return m
    im = Image.fromarray(m.astype(np.uint8) * 255)
    for i in range(n):
        if i % 2 == 0:
            im = im.filter(ImageFilter.MaxFilter(3))
        else:
            a = np.asarray(im); b = a.copy()
            b[1:] = np.maximum(b[1:], a[:-1]); b[:-1] = np.maximum(b[:-1], a[1:])
            b[:, 1:] = np.maximum(b[:, 1:], a[:, :-1]); b[:, :-1] = np.maximum(b[:, :-1], a[:, 1:])
            im = Image.fromarray(b)
    return np.asarray(im) > 0

def erode(m, n):
    return ~dilate(~m, n)

def text_mask(text, size, stretch=1.0, ss=SS):
    """Float mask (0..1) of the text at ss x scale, with padding; returns (mask, info) where info gives the
    origin (x of pen start, y of baseline) in 1x pixels inside the padded mask."""
    f = ImageFont.truetype(FONT, size * ss)
    asc, desc = f.getmetrics()
    pad = 12 * ss
    w = int(f.getlength(text)) + 2 * pad
    h = asc + desc + 2 * pad
    lay = Image.new("L", (w, h), 0)
    from PIL import ImageDraw
    ImageDraw.Draw(lay).text((pad, pad), text, font=f, fill=255)
    if stretch != 1.0:
        nw = max(ss, int(round(w * stretch / ss)) * ss)
        lay = lay.resize((nw, h), Image.LANCZOS)
    # make dimensions multiples of ss
    W = (lay.width + ss - 1) // ss * ss; H = (h + ss - 1) // ss * ss
    full = Image.new("L", (W, H), 0); full.paste(lay, (0, 0))
    m = np.asarray(full).astype(np.float32) / 255
    return m, {"x0": pad * stretch / ss, "base": (pad + asc) / ss, "cap": f.getbbox("H")[3] / ss
               - f.getbbox("H")[1] / ss, "ink_w": f.getlength(text) * stretch / ss}

def _to_img(out):
    o = out.copy(); o[..., 3] *= 255
    return Image.fromarray(np.clip(np.round(o), 0, 255).astype(np.uint8), "RGBA")

def render(text, size, profile, stretch=1.0, shadow=None):
    """Draw text with a ring profile: profile[0] = fill RGBA, profile[k] = colour k px outside the letters.
    shadow = (dx, dy, blur, (r,g,b), alpha): a soft copy of the whole drawn shape, offset, behind it.
    Returns (RGBA layer at 1x, info)."""
    m, info = text_mask(text, size, stretch)
    core = m >= 0.5
    n = len(profile) - 1
    D = np.full(core.shape, n + 1, np.int16); D[core] = 0
    cur = core
    for k in range(1, n + 1):
        cur = dilate(cur, SS)
        D[cur & (D > k)] = k
    prof = np.array(list(profile) + [(0, 0, 0, 0)], np.float32)
    col = prof[D]; col[..., 3] /= 255
    if shadow:
        dx, dy, blur, rgb, al = shadow
        shape = (D <= n).astype(np.float32)
        s = Image.fromarray((shape * 255).astype(np.uint8))
        if blur: s = s.filter(ImageFilter.GaussianBlur(blur * SS))
        s = np.asarray(s).astype(np.float32) / 255 * al / 255
        s = np.roll(np.roll(s, int(dy * SS), 0), int(dx * SS), 1)
        base = np.zeros(col.shape, np.float32); base[..., :3] = rgb; base[..., 3] = s
        # col over base
        a1 = col[..., 3:4]; a0 = base[..., 3:4]
        ao = a1 + a0 * (1 - a1)
        rgbo = (col[..., :3] * a1 + base[..., :3] * a0 * (1 - a1)) / np.maximum(ao, 1e-6)
        col = np.concatenate([rgbo, ao], 2)
    return _to_img(reduce_layer(col)), info

def reduce_layer(a, ss=SS):
    h, w = a.shape[0] // ss, a.shape[1] // ss
    a = a[:h * ss, :w * ss]
    pm = a.copy(); pm[..., :3] *= a[..., 3:4]
    pm = pm.reshape(h, ss, w, ss, 4).mean((1, 3))
    out = pm.copy(); al = pm[..., 3:4]
    out[..., :3] = np.where(al > 1e-6, pm[..., :3] / np.maximum(al, 1e-6), 0)
    return out

def font_w(text, size):
    return ImageFont.truetype(FONT, size).getlength(text)

def fit_size(text, size, w_max, narrow=0.72, min_size=10):
    """Keep the size and narrow the letters down to `narrow`; only then shrink. -> (size, stretch)."""
    for sz in range(size, min_size - 1, -1):
        w = font_w(text, sz)
        if w <= w_max: return sz, 1.0
        if w * narrow <= w_max: return sz, w_max / w
    return min_size, min(1.0, w_max / font_w(text, min_size))

def ink_box(a, thr=200):
    ys, xs = np.where(a[..., 3] > thr)
    if not len(xs): return None
    return xs.min(), ys.min(), xs.max() + 1, ys.max() + 1

def extract_profile(cell, n):
    """Measure the look of the original word in a transparent cell: fill colour + n rings outwards."""
    a = np.asarray(cell).astype(np.float32)
    opaque = a[..., 3] > 200
    if opaque.sum() < 10: raise ValueError("no ink in cell")
    e = opaque
    for _ in range(3):
        e2 = erode(e, 1)
        if e2.sum() < 0.2 * opaque.sum(): break
        e = e2
    fill = np.median(a[e], 0)
    core = opaque & (np.abs(a[..., :3] - fill[:3]).max(2) < 48)
    prof = [tuple(fill[:3]) + (255.0,)]
    cur = core
    for k in range(1, n + 1):
        nxt = dilate(cur, 1); ring = nxt & ~cur; cur = nxt
        px = a[ring]
        al = float(np.median(px[:, 3])) if len(px) else 0
        vis = px[px[:, 3] > 20]
        rgb = tuple(np.median(vis[:, :3], 0)) if len(vis) else prof[-1][:3]
        prof.append(tuple(rgb) + (al,))
    ys, xs = np.where(core)
    box = (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)
    return prof, box

def place_in(cell_size, lay, info, x, base, anchor):
    """Paste position of the layer so that the pen start (anchor l), centre (c) or end (r) of the ink is at x
    and the baseline at base."""
    w = info["ink_w"]
    if anchor == "l": px = x - info["x0"]
    elif anchor == "c": px = x - w / 2 - info["x0"]
    else: px = x - w - info["x0"]
    return int(round(px)), int(round(base - info["base"]))

def word_into(cell, text, size, profile, align, x, ymid, w_max, shadow=None, narrow=0.72, margin=None):
    """Draw `text` into the (already cleared) transparent/opaque cell. ymid = vertical centre of the capitals.
    The drawn shape (with its halo) is kept inside the cell."""
    n = len(profile) - 1
    margin = n + 1 if margin is None else margin
    sz, st = fit_size(text, size, w_max, narrow)
    lay, info = render(text, sz, profile, st, shadow)
    base = ymid + info["cap"] / 2
    px, py = place_in(cell.size, lay, info, x, base, align)
    # keep the full ink + halo inside the cell
    bb = ink_box(np.asarray(lay), thr=0)
    if bb:
        l, t, r, b = bb
        if px + l < 0: px = -l
        if px + r > cell.width: px = cell.width - r
        if py + t < 0: py = -t
        if py + b > cell.height: py = cell.height - b
    cell.alpha_composite(lay, (px, py)) if (px >= 0 and py >= 0) else _composite_clip(cell, lay, px, py)
    return cell

def _composite_clip(cell, lay, px, py):
    l = max(0, -px); t = max(0, -py)
    cell.alpha_composite(lay.crop((l, t, lay.width, lay.height)), (px + l, py + t))

def jp_size(core_h):
    return int(round(core_h / KANJI_EM))

def restyle(im, rect, text, n=6, align="l", size=None, w_max=None, size_scale=1.0, narrow=0.72, profile=None,
            pad=2):
    """Replace the word in the transparent rectangle rect=(x,y,w,h) of im with `text` in the same style."""
    x, y, w, h = rect
    cell = im.crop((x, y, x + w, y + h))
    prof, (l, t, r, b) = extract_profile(cell, n)
    if profile: prof = profile
    size = size or jp_size(b - t)
    size = int(round(size * size_scale))
    ymid = (t + b) / 2
    if align == "l": ax = l
    elif align == "c": ax = (l + r) / 2
    elif align == "C": ax = w / 2; align = "c"
    else: ax = r
    if w_max is None:
        room = w - 2 * (len(prof) - 1) - 2 * pad
        if align == "l": w_max = min(room, w - l - (len(prof) - 1) - pad)
        elif align == "r": w_max = min(room, r - (len(prof) - 1) - pad)
        else: w_max = room
    new = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    word_into(new, text, size, prof, align, ax, ymid, w_max, narrow=narrow)
    im.paste(new, (x, y))
    return prof

# ---------------------------------------------------------------- background rebuilding
def harmonic_fill(a, hole, iters=600):
    """Fill hole pixels of float array a (H,W,C) smoothly from the surrounding pixels (Laplace)."""
    a = a.copy()
    ys, xs = np.where(hole)
    if not len(ys): return a
    y0, y1 = max(0, ys.min() - 1), min(a.shape[0], ys.max() + 2)
    x0, x1 = max(0, xs.min() - 1), min(a.shape[1], xs.max() + 2)
    sub = a[y0:y1, x0:x1]; hm = hole[y0:y1, x0:x1]
    # start from row-wise linear interpolation
    for yy in range(sub.shape[0]):
        row = hm[yy]
        if row.any() and (~row).any():
            idx = np.arange(row.size)
            for c in range(sub.shape[2]):
                sub[yy, row, c] = np.interp(idx[row], idx[~row], sub[yy, ~row, c])
    for _ in range(iters):
        p = np.pad(sub, ((1, 1), (1, 1), (0, 0)), mode="edge")
        avg = (p[:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:]) / 4
        sub[hm] = avg[hm]
    a[y0:y1, x0:x1] = sub
    return a

def rebuild(cells, masks, keeps=None):
    """cells: list of float arrays of the same plate with different lettering, masks: lettering masks.
    One clean plate is made: each pixel is the median of the cells where it is not lettering; pixels lettered
    in every cell are filled smoothly from around them. Every cell then gets the clean plate wherever any cell
    has lettering (so all cells share one identical background there), except its own `keeps` pixels (other
    lettering of that cell that must stay). Returns the rebuilt arrays."""
    import warnings
    S = np.stack(cells); M = np.stack(masks)
    Sm = np.where(M[..., None], np.nan, S)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        med = np.nanmedian(Sm, axis=0)
    nowhere = np.isnan(med[..., 0])
    med = np.where(np.isnan(med), np.median(S, axis=0), med)
    clean = harmonic_fill(med, nowhere)
    union = M.any(0)
    out = []
    for i, c in enumerate(cells):
        u = union & ~keeps[i] if keeps is not None else union
        r = c.copy(); r[u] = clean[u]; out.append(r)
    return out

def to_arr(im): return np.asarray(im).astype(np.float32)
def to_im(a): return Image.fromarray(np.clip(np.round(a), 0, 255).astype(np.uint8), "RGBA")

# ---------------------------------------------------------------- cockpit_02: menu buttons
BTN = ["Route Select", "Battle Command Set", "Machine Monitor", "Configuration", "Save / Load"]
BTN_VARIANTS = [(0, 0), (688, 0), (0, 720)]     # cell origin of item 0; items 144 px apart
BW, BH = 688, 144

def btn_mask(c):
    """Lettering of the big label: white letters above the small English subtitle, grown over the outline and
    the drop shadow."""
    a = c
    white = (a[..., :3].min(2) > 185) & (a[..., 3] > 200)
    white[:, :110] = False; white[:, 600:] = False
    # rows of the label: white pixels above the subtitle (subtitle starts where the long label ends)
    white[72:] = False
    white[:12] = False
    m = dilate(white, 5)
    sh = np.zeros_like(m); sh[6:, 6:] = m[:-6, :-6]
    return dilate(m | sh, 3)

def sub_keep(c):
    """The small English subtitle (white letters below the label rows) with its outline and shadow."""
    white = (c[..., :3].min(2) > 185) & (c[..., 3] > 200)
    white[:74] = False; white[:, :110] = False; white[:, 600:] = False
    ys, xs = np.where(white)
    k = np.zeros(white.shape, bool)
    k[max(0, ys.min() - 3):ys.max() + 6, max(0, xs.min() - 3):xs.max() + 6] = True
    return k

def buttons(im):
    a = to_arr(im)
    for vx, vy in BTN_VARIANTS:
        cells = [a[vy + BH * k: vy + BH * (k + 1), vx: vx + BW] for k in range(5)]
        masks = [btn_mask(c) for c in cells]
        # style of the label (outline colour = darkest-saturated ring next to the white letters)
        c0 = cells[0]; white = (c0[..., :3].min(2) > 200) & (c0[..., 3] > 200); white[72:] = False
        white[:, :110] = False
        ring = dilate(white, 2) & ~dilate(white, 1)
        outline = tuple(np.median(c0[ring][:, :3], 0))
        ys, xs = np.where(white)
        lx, top, bot = xs.min(), ys.min(), ys.max() + 1
        new = rebuild(cells, masks, [sub_keep(c) for c in cells])
        for k, txt in enumerate(BTN):
            cell = to_im(new[k])
            prof = [(255, 255, 255, 255), outline + (255,), outline + (255,)]
            word_into(cell, txt, 40, prof, "l", lx + 4, (top + bot) / 2 - 1, 360,
                      shadow=(4, 5, 1.5, (0, 12, 0) if vy == 0 else (0, 10, 30), 200), narrow=0.8, margin=0)
            a[vy + BH * k: vy + BH * (k + 1), vx: vx + BW] = to_arr(cell)
    return to_im(a)

# ---------------------------------------------------------------- AREA plates (512x96)
PW, PH = 512, 96
PLATES_A = {(1376, 0): "Elevator", (1376, 96): "Bahamut", (1376, 192): "Area 1", (1376, 288): "Area 2",
            (1376, 384): "Area 3", (1376, 480): "Area 4", (1376, 576): "Area 5", (1376, 672): "Hideout 1",
            (1376, 768): "Hideout 2", (192, 1856): "Hideout 3", (192, 1952): "Rinkai Landfill"}
PLATES_B = {(704, 784): "Elevator", (704, 880): "Ikebukuro", (704, 976): "Shinjuku", (704, 1072): "Suidobashi",
            (704, 1168): "Miyakezaka", (704, 1264): "Akihabara", (1216, 880): "Sangenjaya",
            (1216, 976): "Shibuya", (1216, 1072): "Roppongi", (1216, 1168): "Shiodome", (1216, 1264): "Odaiba"}
NAME_X0 = 190      # the name lies right of the "AREA" word

def plate_mask(c):
    white = (c[..., :3].min(2) > 150) & (c[..., 3] > 200)
    white[:, :NAME_X0] = False; white[:, 480:] = False; white[:14] = False; white[82:] = False
    m = dilate(white, 7)
    sh = np.zeros_like(m); sh[3:, 3:] = m[:-3, :-3]
    return dilate(m | sh, 3), white

def plates(im):
    a = to_arr(im)
    for group in (PLATES_A, PLATES_B):
        keys = list(group)
        cells = [a[y:y + PH, x:x + PW] for x, y in keys]
        mw = [plate_mask(c) for c in cells]
        new = rebuild(cells, [m for m, w in mw])
        c0 = cells[1]; white = mw[1][1]
        ring = dilate(white, 2) & ~dilate(white, 1)
        outline = tuple(np.median(c0[ring][:, :3], 0))
        for k, (x, y) in enumerate(keys):
            ys, xs = np.where(mw[k][1])
            cx = (xs.min() + xs.max() + 1) / 2; cy = (ys.min() + ys.max() + 1) / 2
            cell = to_im(new[k])
            prof = [(255, 255, 255, 255), outline + (255,), outline + (255,)]
            w_max = 2 * min(cx - 200, 476 - cx)      # keep clear of the "AREA" word and the plate's tip
            word_into(cell, group[(x, y)], 38, prof, "c", cx, cy, w_max, shadow=(2, 3, 1.5, (0, 0, 10), 170),
                      narrow=0.75, margin=0)
            a[y:y + PH, x:x + PW] = to_arr(cell)
    return to_im(a)

# ---------------------------------------------------------------- place lists
ROW10 = ["Ikebukuro", "Shinjuku", "Suidobashi", "Miyakezaka", "Akihabara", "Sangenjaya", "Shibuya", "Roppongi",
         "Shiodome", "Odaiba"]

def list02(im):
    for c in range(5):
        for r, name in enumerate(ROW10):
            restyle(im, (704 + 176 * c, 1360 + 64 * r, 176, 64), name, n=6)
        restyle(im, (1728, 880 + 64 * c, 176, 64), "Elevator", n=6)

MAP03 = [["Ikebukuro", "Shinjuku", "Suidobashi", "Shibuya", "Sangenjaya"],
         ["Roppongi", "Shiodome", "Odaiba", "Elevator", "Bahamut"],
         ["Area 1", "Area 2", "Area 3", "Area 4", "Area 5"],
         ["Rinkai Landfill", "Miyakezaka", "Akihabara", "Hideout 1", "Hideout 2"]]

def list03(im):
    for c, col in enumerate(MAP03):
        for r, name in enumerate(col):
            for j in range(2):
                restyle(im, (720 + 272 * c, 512 + 112 * (2 * r + j), 272, 112), name, n=4, align="C")
    for y in (1824, 1936):
        restyle(im, (0, y, 272, 112), "Hideout 3", n=4, align="C")

BIG04 = [["Ikebukuro", "Shinjuku", "Suidobashi", "Miyakezaka", "Akihabara", "Bahamut", "Area 1"],
         ["Sangenjaya", "Shibuya", "Roppongi", "Shiodome", "Odaiba", "Area 2", "Area 3"],
         ["Hideout 1", "Hideout 2", "Hideout 3", "Rinkai Landfill", "Elevator", "Area 4", "Area 5"]]

def list04(im):
    for c, col in enumerate(BIG04):
        for r, name in enumerate(col):
            restyle(im, (336 * c, 1088 + 96 * r, 336, 96), name, n=4, align="c", pad=8)
    # small lists: columns x 1360/1536/1712, rows from y 1088; bottom row y 1984
    small = {}
    for r, nm in enumerate(["Hideout 1", "Hideout 2", "Hideout 3", "Area 1", "Area 2", "Area 3", "Area 4"]):
        y = 1088 + 128 * r
        for c in range(3): small[(1360 + 176 * c, y)] = nm
        small[(1360, y + 64)] = nm; small[(1536, y + 64)] = nm
        if r < 5: small[(1712, y + 64)] = "Rinkai Landfill"
    for k in range(10):
        small[(176 * k, 1984)] = "Area 5" if k < 5 else "Bahamut"
    for (x, y), nm in small.items():
        restyle(im, (x, y, 176, 64), nm, n=6)

# ---------------------------------------------------------------- info / help ticker lines
INFO01 = {1952: "Set up the commands used in battle.",
          2000: "Choose your next destination on the navigation monitor's map."}
INFO03 = {(720, 1760, 1024): "Save, load or delete your play data.",
          (1248, 1808, 784): "Check the condition of the Garland.",
          (1248, 1856, 656): "Change the game's settings."}
INFO01_W = {1952: 960, 2000: 1488}

HELP = ["Fires large-caliber gunpowder piercing rounds.",
        "Fires a high-power beam attack.",
        "Aims in two stages to adjust your accuracy.",
        "Manual aiming that lets you pick the target.",
        "Automatic aiming with high accuracy and critical hit rate.",
        "Automatic aiming that uses fewer Action Points.",
        "A deadly attack firing saber and shot into a single point.",
        "Long-range attack with a gun. Uses ammo.",
        "A powerful long-range attack with rapid shots.",
        "Several long-range shot attacks.",
        "Melee attack with a punch. Using it leaves damage to the arms.",
        "A direct kick attack. Its accuracy is low.",
        "Melee attack with a body slam. Using it leaves damage to the body.",
        "Attacks with a powerful high-density beam blade.",
        "Takes a defensive stance and ends the turn. Damage is halved.",
        "Guards and strikes back using the enemy's melee force.",
        "Clears the command."]
HELP_END = [848, 784, 1008, 800, 1104, 1280, 1312, 1096, 1120, 976, 1456, 1360, 1624, 992, 1272, 1192, 496]

TICK_SIZE = 34    # the Japanese lines are 37 px kanji (size 39); one size for every line

def ticker(im, x, y, w, text):
    restyle(im, (x, y, w, 48), text, n=4, align="l", size=TICK_SIZE, narrow=0.88)

# ---------------------------------------------------------------- cockpit_01 SYSTEM panel
def system_panel(im):
    a = to_arr(im)
    # "destination" label inside the box (box interior right of the arrow is clean)
    lab = (1212, 1532, 1392, 1604)
    ys = slice(lab[1], lab[3])
    region = a[ys, lab[0]:lab[2]]
    white = region[..., :3].min(2) > 150
    xs = np.where(white.any(0))[0]; yy = np.where(white.any(1))[0]
    l, t, b = lab[0] + xs.min(), lab[1] + yy.min(), lab[1] + yy.max() + 1
    a[ys, lab[0]:lab[2]] = a[ys, 1500:1501]
    # "are you sure?" line
    q = (1300, 1664, 1760, 1748)
    region = a[q[1]:q[3], q[0]:q[2]]
    white = region[..., :3].min(2) > 150
    xs = np.where(white.any(0))[0]; yy = np.where(white.any(1))[0]
    qcx = q[0] + (xs.min() + xs.max() + 1) / 2; qt, qb = q[1] + yy.min(), q[1] + yy.max() + 1
    a[q[1]:q[3], q[0]:q[2]] = a[q[1]:q[3], 1250:1251]
    out = to_im(a)
    prof = [(240, 240, 240, 255)]
    # (the measured box includes the arrow; the kanji are 25-27 px high)
    sz, st = fit_size("Destination", 28, lab[2] - l - 6, 0.8)
    lay, info = render("Destination", sz, prof, st)
    px, py = place_in(None, lay, info, l, (t + b) / 2 + info["cap"] / 2, "l")
    out.alpha_composite(lay, (px, py))
    size = jp_size(qb - qt)
    lay, info = render("Are you sure?", size, prof)
    px, py = place_in(None, lay, info, qcx, (qt + qb) / 2 + info["cap"] / 2, "c")
    out.alpha_composite(lay, (px, py))
    return out

# ---------------------------------------------------------------- cockpit_mm_bcs_00
LABELS = ["Level", "EXP", "Gun Type", "Melee Level", "Punch Damage", "Body Damage", "Hit Points"]
CMDS = ["Saber & Shot", "Shot", "Burst Shot", "Double Shot", "Counter", "Guard", "Saber", "Kick",
        "Shoulder Attack", "Punch", "Auto Lock-On", "Lock-On", "Rough Shot", "Gun Hold", "Beam Ammo",
        "Rifle Ammo"]          # the 17th (y 1872) is "Empty", English already
TITLES = {(656, 1592): "Shot Type", (1024, 1592): "Ammo", (656, 1640): "Lock Type",
          (1024, 1640): "Rapid Fire Type", (1632, 1920): "Standby Type", (1632, 1968): "Melee Type"}

def mm_bcs_00():
    im = load("cockpit_mm_bcs_00")
    for k, s in enumerate(LABELS):
        restyle(im, (1312, 176 + 64 * k, 416, 64), s, n=5)
    restyle(im, (1728, 192, 224, 48), "Beam", n=5, align="r")
    restyle(im, (1728, 240, 224, 48), "Rifle", n=5, align="r")
    restyle(im, (1968, 96, 48, 48), "rds", n=4, align="C", narrow=0.8)
    for k, s in enumerate(CMDS):
        # gun commands: ammo icon and digits are drawn from x+384 of the row
        w_max = 330 if k >= 14 else None
        restyle(im, (1568, 1104 + 48 * k, 480, 48), s, n=5, w_max=w_max)
    for (x, y), s in TITLES.items():
        restyle(im, (x, y, 368, 48), s, n=6)
    return im

def mm_bcs_01():
    im = load("cockpit_mm_bcs_01")
    for k, (s, end) in enumerate(zip(HELP, HELP_END)):
        ticker(im, 0, 48 * k, end, s)
    return im

def pictures():
    out = {}
    im = load("cockpit_01")
    for y, s in INFO01.items(): ticker(im, 0, y, INFO01_W[y], s)
    out["2d/system/cockpit/cockpit_01.dds"] = system_panel(im)
    im = load("cockpit_02")
    im = buttons(im); im = plates(im); list02(im)
    out["2d/system/cockpit/cockpit_02.dds"] = im
    im = load("cockpit_03"); list03(im)
    for (x, y, w), s in INFO03.items(): ticker(im, x, y, w, s)
    out["2d/system/cockpit/cockpit_03.dds"] = im
    im = load("cockpit_04"); list04(im)
    out["2d/system/cockpit/cockpit_04.dds"] = im
    out["2d/system/cockpit/cockpit_mm_bcs_00.dds"] = mm_bcs_00()
    out["2d/system/cockpit/cockpit_mm_bcs_01.dds"] = mm_bcs_01()
    return out
