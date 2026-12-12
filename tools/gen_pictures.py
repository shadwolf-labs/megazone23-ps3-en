"""English pictures. build() -> {archive name: DDS bytes}. Sources: work/ipk (extracted originals).
Name plates (2d/system/adv/adv_charaname.dds, 2x texture, cells 640x64, macro clips in scenario/first.ks):
the text area of the blue bar is refilled with a clean bar column, English drawn in the game's own font
(NewRodin Pro B) white with a dark outline like the original."""
import io, os
from PIL import Image, ImageDraw, ImageFont
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
IPK = os.path.join(ROOT, "work", "ipk")
FONT = os.path.join(IPK, "font", "FOT-NewRodinPro-B.otf")

# (row, col) of the 640x64 cell -> English. Text as drawn on the original cell (full names where the original
# shows full names).
PLATES = {
    (0, 0): "Hiroto Takanaka", (0, 1): "Mira Arai", (0, 2): "Ichiko Tachibana",
    (1, 0): "Ayaka Chitose", (1, 1): "Mami Nakagawa", (1, 2): "Masamune Oda",
    (2, 0): "Old Man Oda", (2, 1): "Eve Tokimatsuri", (2, 2): "Shogo Yahagi",
    (3, 0): "Yui Takanaka", (3, 1): "Mai Yumekano", (3, 2): "Coco",
    (4, 0): "B.D.", (4, 1): "Saria", (4, 2): "Ice Cream Man",
    (5, 0): "Master", (5, 1): "Producer", (5, 2): "Soldier",
    (6, 0): "Resistance", (6, 1): "Flagga Unit", (6, 2): "Hargun Unit",
    (7, 0): "Mysterious Man", (7, 1): "Announcement", (7, 2): "Radio",
    (8, 0): "Soldier A", (8, 1): "Soldier B", (8, 2): "Resistance",
    (9, 0): "Young Resistance", (9, 1): "Man A", (9, 2): "Man B",
    (10, 0): "Military Police B", (10, 1): "Military Police A", (10, 2): "???",
    (11, 0): "Maid", (11, 1): "Maids", (11, 2): "Man in Black",
    (12, 0): "Woman A", (12, 1): "Woman B", (12, 2): "Shopkeeper",
    (13, 0): "Myu",
}
BAR = (126, 514)          # text area inside the cell (x), filled with the clean bar
CLEAN = (4, 0, 200)       # cell (row, col) and x of a clean bar column (B.D. plate)

def text_img(text, h_max, w_max, fill=(255, 255, 255, 255), stroke=(8, 26, 44, 255), sw=4, size=46):
    while True:
        f = ImageFont.truetype(FONT, size)
        x0, y0, x1, y1 = f.getbbox(text, stroke_width=sw)
        if x1 - x0 <= w_max or size <= 20: break
        size -= 1
    im = Image.new("RGBA", (x1 - x0 + 4, h_max), (0, 0, 0, 0))
    # vertical: centre the cap height (use 'H' box for a stable baseline)
    hx0, hy0, hx1, hy1 = f.getbbox("H")
    y = (h_max - (hy1 - hy0)) // 2 - hy0
    ImageDraw.Draw(im).text((2 - x0, y), text, font=f, fill=fill, stroke_width=sw, stroke_fill=stroke)
    return im

def plates():
    src = os.path.join(IPK, "2d", "system", "adv", "adv_charaname.dds")
    im = Image.open(src).convert("RGBA"); a = np.asarray(im).copy()
    r, c, x = CLEAN; col = a[r * 64:(r + 1) * 64, c * 640 + x].copy()
    for (r, c), text in PLATES.items():
        y0, x0 = r * 64, c * 640
        a[y0:y0 + 64, x0 + BAR[0]:x0 + BAR[1]] = col[:, None, :]
    out = Image.fromarray(a)
    for (r, c), text in PLATES.items():
        t = text_img(text, 64, 330, size=40, sw=3)
        out.alpha_composite(t, (c * 640 + (BAR[0] + BAR[1] - t.width) // 2, r * 64 - 1))
    return out

import pictext
ARIAL = "C:/Windows/Fonts/arial.ttf"

def load(rel):
    return Image.open(os.path.join(IPK, rel.replace("\\", os.sep))).convert("RGBA")

def fmt_of(rel):
    with open(os.path.join(IPK, rel.replace("\\", os.sep)), "rb") as f: return f.read(128)[84:88].decode()

# Startup notice (title/warning_message.dds, 2048x512, white text with a blue glow on transparent)
WARN = ("Notice", ["This game uses autosave and system cache functions.",
                   "Do not turn off the power while the HDD access lamp is flashing."])

def warning():
    im = load("2d/system/title/warning_message.dds"); pictext.erase(im, (0, 0, im.width, im.height))
    glow = (3, (18, 71, 208), 2.2)
    t = pictext.text_layer(WARN[0], FONT, 40, glow=glow); pictext.put(im, t, 591, 101, "ms")
    tw = t.width - 2 * t.info["pad"]
    pictext.erase(im, (591 - tw // 2, 110, 591 + tw // 2 + 1, 112), (255, 255, 255, 255))
    for k, line in enumerate(WARN[1]):
        t = pictext.text_layer(line, FONT, 38, glow=glow, max_w=1080)
        pictext.put(im, t, 52, 218 + 70 * k, "ls")
    return im

# Chapter cards (adv/sector_title_NN.dds 1920x1080, "Sector.N  <title>" white on black). The "Sector.N" part
# is kept as drawn; the Japanese title is redrawn in a widened Arial matched to the letter height.
SECTORS = {"02": "Film/1986", "03": "Right Stuff", "04": "Idol Hack", "06": "Eve", "07": "Last Drive"}

def sector(nn, title):
    im = load(f"2d/system/adv/sector_title_{nn}.dds"); a = np.asarray(im.convert("L"))
    ys = np.where(a.max(1) > 60)[0]; band = a[ys.min():ys.max() + 1]
    cols = np.where(band.max(0) > 60)[0]
    gap = next(i for i in range(len(cols) - 1) if cols[i + 1] - cols[i] > 40)
    sx0, sx1 = cols[0], cols[gap] + 1; space = cols[gap + 1] - cols[gap] - 1
    # letter height of "S" (first glyph)
    s_cols = a[:, sx0:sx0 + 10]; sy = np.where(s_cols.max(1) > 60)[0]; cap = sy.max() - sy.min() + 1
    base = sy.max() + 1
    part = im.crop((sx0, 0, sx1, im.height))
    size = int(cap / 0.716)   # Arial cap height = 0.716 em
    lay = pictext.text_layer(title, ARIAL, size, stretch=1.28, spacing=4)
    lw = lay.width - 2 * lay.info["pad"] * 1.28
    total = (sx1 - sx0) + space + lw; x0 = int(960 - total / 2)
    out = Image.new("RGBA", im.size, (0, 0, 0, 255)); out.paste(part, (x0, 0))
    pictext.put(out, lay, x0 + (sx1 - sx0) + space, base, "ls")
    return out

def sector09():   # card 09 = 軍司令部 (card 08 is the English "MEGAZONE23 EVE." card, kept)
    im = Image.new("RGBA", (1920, 1080), (0, 0, 0, 255))
    lay = pictext.text_layer("- Military Command -", ARIAL, 50, stretch=1.28, spacing=4)
    pictext.put(im, lay, 960, 540, "mm"); return im

# Area name plates (adv/areaname_*.dds): 396x72 cells at x 12/428, y 36+128k. A clean plate is rebuilt as
# the per-pixel median of all 21 cells where that pixel is not lettering (white text / dark shadow).
AREAS = {"areaname_2006_1986": [["Ikebukuro", "Suidobashi", "Miyakezaka", "Shibuya", "Shinjuku", "Sangenjaya",
                                 "Roppongi", "Akihabara"],
                                ["Shiodome", "Odaiba", "Rinkai Landfill", "Hideout 1", "Hideout 2", "Hideout 3"]],
         "areaname_bahamuto": [["Bahamut", "Elevator", "Area 1", "Area 2", "Area 3", "Area 4", "Area 5"]]}
ACW, ACH = 396, 72

def area_cells(im, cols):
    return [(12 + 416 * c, 36 + 128 * r) for c, names in enumerate(cols) for r in range(len(names))]

def area_blank():
    stack, masks = [], []
    from PIL import ImageFilter
    for f, cols in AREAS.items():
        im = load(f"2d/system/adv/{f}.dds")
        for x, y in area_cells(im, cols):
            c = im.crop((x, y, x + ACW, y + ACH)); a = np.asarray(c).astype(float)
            br = a[..., :3].mean(2)
            m = Image.fromarray(((br > 170) | ((br < 60) & (a[..., 3] > 200))).astype(np.uint8) * 255)
            m = np.asarray(m.filter(ImageFilter.MaxFilter(7))) > 0
            stack.append(a); masks.append(m)
    S = np.stack(stack); M = np.stack(masks)
    Sm = np.where(M[..., None], np.nan, S)
    clean = np.nanmedian(Sm, axis=0)
    fallback = np.median(S, axis=0)
    clean = np.where(np.isnan(clean), fallback, clean)
    # the frame (outside the bar) must stay exactly as the cells have it: keep pixels all cells agree on
    return Image.fromarray(clean.clip(0, 255).astype(np.uint8), "RGBA")

def area_pictures():
    blank = area_blank(); out = {}
    for f, cols in AREAS.items():
        im = load(f"2d/system/adv/{f}.dds")
        names = [n for col in cols for n in col]
        for (x, y), name in zip(area_cells(im, cols), names):
            cell = blank.copy()
            lay = pictext.text_layer(name, FONT, 40, stroke=2, stroke_fill=(30, 32, 20, 255), max_w=290,
                                     glow=(2, (0, 0, 0), 1.2))
            pictext.put(cell, lay, ACW // 2 + 2, ACH // 2 + 1, "mm")
            im.paste(cell, (x, y))
        out[f"2d/system/adv/{f}.dds"] = im
    return out

# Pause menu (adv/pausemenu_00.dds): two menu lines in a normal (white) and highlighted (green outline)
# version, and the quit dialog text inside a box whose fill is uniform across x.
def pause_menu():
    im = load("2d/system/adv/pausemenu_00.dds")
    pictext.erase(im, (0, 268, 1024, 364))
    for cx, stroke, sw in ((222, (70, 70, 70, 255), 2), (702, (0, 240, 16, 255), 3)):
        for y, s in ((309, "Return to Title"), (357, "Cancel")):
            lay = pictext.text_layer(s, FONT, 38, stroke=sw, stroke_fill=stroke, max_w=420)
            pictext.put(im, lay, cx, y, "ms")
    a = np.asarray(im).copy(); a[446:552, 140:852] = a[446:552, 120:121]; im = Image.fromarray(a)
    for y, s in ((488, "Quit and return to the title screen."), (538, "Are you sure?")):
        lay = pictext.text_layer(s, FONT, 34, stroke=2, stroke_fill=(0, 0, 0, 255), max_w=700)
        pictext.put(im, lay, 495, y, "ms")
    return im

# Pop-up messages (system/system_message_00.dds): 3 boxes 368 px apart; title above an underline, one line.
SYSMSG = [("Garland Repaired", "The Garland's damage has been repaired."),
          ("LIBRARY Unlocked", "The LIBRARY can now be selected."),
          ("Movie Obtained", "You got the blue Garland's transformation movie.")]

def system_message():
    im = load("2d/system/system/system_message_00.dds"); a = np.asarray(im).copy()
    for k in range(3):
        o = 368 * k + (1 if k == 2 else 0)
        for y0, y1 in ((86, 154), (210, 272)):
            a[o + y0:o + y1, 105:1110] = a[o + y0:o + y1, 100:101]
    im = Image.fromarray(a)
    for k, (title, msg) in enumerate(SYSMSG):
        o = 368 * k + (1 if k == 2 else 0)
        lay = pictext.text_layer(title, FONT, 54, stroke=3, stroke_fill=(0, 0, 0, 255), max_w=780)
        pictext.put(im, lay, 608, o + 146, "ms")
        lay = pictext.text_layer(msg, FONT, 44, stroke=3, stroke_fill=(0, 0, 0, 255), max_w=900)
        pictext.put(im, lay, 600, o + 260, "ms")
    return im

# Controls help words (button/button_set.dds 512x512): the layout CSVs cut these rectangles (x, y, w, h).
BUTTONS = [((0, 64, 96, 64), "Select"), ((96, 64, 32, 64), "/"), ((128, 64, 96, 64), "Adjust"),
           ((224, 64, 96, 64), "OK"), ((320, 64, 96, 64), "Move"), ((0, 128, 224, 64), "Cancel"),
           ((224, 128, 96, 64), "Play"), ((320, 128, 96, 64), "Stop"), ((0, 192, 224, 64), "Next Page"),
           ((224, 192, 128, 64), "Zoom"), ((352, 192, 96, 64), "Rotate"), ((0, 256, 96, 64), "Transform"),
           ((304, 256, 96, 64), "Back"), ((400, 256, 96, 64), "Show"), ((0, 320, 184, 64), "Change Mech"),
           ((224, 320, 192, 64), "Change Outfit"), ((0, 384, 184, 64), "Tilt View"),
           ((0, 448, 456, 64), "System Display ON/OFF")]

def fit_layer(text, size, w_max, min_size=None, fpath=None, narrow=0.72, **kw):
    """Keep `size` and narrow the letters (down to `narrow`) to fit w_max; only if that is not enough, also
    use a smaller size."""
    fpath = fpath or FONT
    for sz in range(size, 7, -1):
        f = ImageFont.truetype(fpath, sz); w = f.getlength(text) + 2 * kw.get("stroke", 0)
        if w <= w_max: return pictext.text_layer(text, fpath, sz, **kw)
        if w * narrow <= w_max: return pictext.text_layer(text, fpath, sz, stretch=w_max / w, **kw)
    return pictext.text_layer(text, fpath, 8, **kw)

def buttons():
    im = load("2d/system/button/button_set.dds")
    for (x, y, w, h), s in BUTTONS:
        pictext.erase(im, (x, y, x + w, y + h))
    for (x, y, w, h), s in BUTTONS:
        lay = fit_layer(s, 38, w - 8, narrow=0.6, glow=(2, (0, 0, 0), 1.6))
        cell = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        anchor_x = w // 2 if w <= 32 else 4
        pictext.put(cell, lay, anchor_x, 46, "ms" if w <= 32 else "ls")
        im.alpha_composite(cell, (x, y))
    return im

# Title screen (title/title_00.dds): the copyright strip (texture 0,1088 1920x184, shown at screen y 896) is
# moved up 18 px and our credit is written under it in the same style (white, dark outline).
CREDIT = "Translation by shadwolf-labs"

def title_screen():
    im = load("2d/system/title/title_00.dds")
    strip = im.crop((0, 1088, 1920, 1272)); pictext.erase(im, (0, 1088, 1920, 1272))
    im.alpha_composite(strip.crop((0, 18, 1920, 184)), (0, 1088))
    lay = pictext.text_layer(CREDIT, FONT, 30, stroke=3, stroke_fill=(0, 0, 0, 255), fill=(228, 228, 228, 255))
    pictext.put(im, lay, 960, 1088 + 160, "ms")
    return im

def dds(im, fmt):
    b = io.BytesIO(); im.save(b, "DDS", pixel_format=fmt); return b.getvalue()

def all_pictures():
    out = {"2d/system/adv/adv_charaname.dds": plates(), "2d/system/title/warning_message.dds": warning(),
           "2d/system/adv/sector_title_09.dds": sector09()}
    out["2d/system/title/title_00.dds"] = title_screen()
    out.update(area_pictures()); out["2d/system/adv/pausemenu_00.dds"] = pause_menu()
    out["2d/system/system/system_message_00.dds"] = system_message(); out["2d/system/button/button_set.dds"] = buttons()
    for nn, title in SECTORS.items(): out[f"2d/system/adv/sector_title_{nn}.dds"] = sector(nn, title)
    # helper modules tools/pics/<area>.py, each with pictures() -> {archive path with /: RGBA Image}
    import importlib, glob as _g
    for mp in ([] if os.environ.get("ONLY_MAIN_PICS") else sorted(_g.glob(os.path.join(HERE, "pics", "*.py")))):
        name = os.path.basename(mp)[:-3]
        if name.startswith("_") or name in os.environ.get("PICS_SKIP", "").split(","): continue
        mod = importlib.import_module(f"pics.{name}")
        for k, v in mod.pictures().items():
            assert k not in out, f"{k} made twice"; out[k] = v
    return out

def build():
    return {k.replace("/", "\\"): dds(v, fmt_of(k)) for k, v in all_pictures().items()}

if __name__ == "__main__":
    os.makedirs(os.path.join(ROOT, "work", "pic_en"), exist_ok=True)
    for k, v in all_pictures().items():
        b = Image.new("RGBA", v.size, (90, 90, 120, 255)); b.alpha_composite(v)
        b.convert("RGB").save(os.path.join(ROOT, "work", "pic_en", os.path.basename(k)[:-4] + ".png"))
    p = plates(); p.save(os.path.join(ROOT, "work", "plates_en.png"))
    s = Image.new("RGBA", p.size, (60, 60, 60, 255)); s.alpha_composite(p)
    s.crop((0, 0, 1920, 896)).resize((1440, 672)).save(os.path.join(ROOT, "work", "plates_en_view.png"))
