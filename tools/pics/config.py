"""Configuration screen pictures in English. Only config_02.dds has Japanese (config_01 = background, frames and
the "CONFIGURATION" title, config_03/04 = frames and rings: left as they are).

config_02.dds rectangles (from 2d/system/config/*.csv):
  0,232 / 980,232 (976x128)   help sentences of the sound / text pages: white, dark drop shadow, centred
  0|544|1088, 360 (544x128)   menu buttons, normal (green text in a dark box); y 488 = selected (yellow box)
  1632,360 / 1632,472         "Text Skip" normal (green, no box) / selected (yellow box)
  1440,616 / 1680,616         "Text Speed" normal / selected (240x112)
  0..880 step 176, 748 (176x80) value words: ON, OFF (English, kept), Slow, Mid, Fast, Max
Kept as drawn: INFORMATION, OK, BGM, VOICE, SE, ON, OFF, brackets, SOUND SETTING / TEXT SETTING headings.
The menu buttons had a Japanese line over a small English line (SOUND SETTING / TEXT SETTING / EXIT); both are
replaced by one English line, since the two would say the same thing."""
import os
from PIL import Image, ImageFont
import numpy as np
import pictext

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
IPK = os.path.join(ROOT, "work", "ipk")
FONT = os.path.join(IPK, "font", "FOT-NewRodinPro-B.otf")

GREEN = (0, 240, 168, 255)
GREEN_GLOW = (2, (0, 210, 150), 0.9)
SEL = dict(fill=(255, 255, 255, 255), stroke=3, stroke_fill=(248, 176, 0, 255), glow=(3, (255, 211, 0), 1.0))

HELP = [((0, 232), ["Adjust the volume of the BGM, VOICE and SE.",
                    "Left/Right to adjust, Up/Down to select."]),
        ((980, 232), ["Text settings. Text speed has 4 levels.",
                      "Left/Right to change, Up/Down to select."])]
BUTTONS = [(0, "Sound Settings"), (544, "Text Settings"), (1088, "Back")]
VALUES = {2: "Slow", 3: "Mid", 4: "Fast", 5: "Max"}   # short: the selection brackets leave 83 px


def fit(text, size, w_max, narrow=0.75, **kw):
    pad_extra = 2 * kw.get("stroke", 0)
    for sz in range(size, 7, -1):
        w = ImageFont.truetype(FONT, sz).getlength(text) + pad_extra
        if w <= w_max: return pictext.text_layer(text, FONT, sz, **kw)
        if w * narrow <= w_max: return pictext.text_layer(text, FONT, sz, stretch=w_max / w, **kw)
    return pictext.text_layer(text, FONT, 8, **kw)


def put_centred(im, lay, cx, cy, box):
    """Draw lay with its capital height centred on (cx, cy), clipped to box (x0, y0, x1, y1)."""
    f = ImageFont.truetype(FONT, lay.info["size"]); hb = f.getbbox("H")
    x0, y0, x1, y1 = box
    cell = Image.new("RGBA", (x1 - x0, y1 - y0), (0, 0, 0, 0))
    pictext.put(cell, lay, cx - x0, cy - y0 + (hb[3] - hb[1]) / 2, "ms")
    im.alpha_composite(cell, (x0, y0))


def ink_centre(a, box, thr=200):
    x0, y0, x1, y1 = box; m = a[y0:y1, x0:x1, 3] > thr
    ys = np.where(m.any(1))[0]; xs = np.where(m.any(0))[0]
    return x0 + (xs.min() + xs.max() + 1) / 2, y0 + (ys.min() + ys.max() + 1) / 2


def pictures():
    im = Image.open(os.path.join(IPK, "2d", "system", "config", "config_02.dds")).convert("RGBA")
    a = np.asarray(im).copy()
    jobs = []   # (text, style, centre x, centre y, clip box)

    # value words and the plain (unselected) labels: transparent background
    for k, text in VALUES.items():
        box = (176 * k, 748, 176 * k + 176, 828); cx, cy = ink_centre(a, box)
        jobs.append((fit(text, 38, 92, glow=GREEN_GLOW, fill=GREEN), cx, cy, box))
    for box, text in (((1632, 360, 1872, 472), "Text Skip"), ((1440, 616, 1680, 728), "Text Speed")):
        cx, cy = ink_centre(a, box)
        jobs.append((fit(text, 40, 220, glow=GREEN_GLOW, fill=GREEN), cx, cy, box))
    for (x0, y0, x1, y1) in [(176 * k, 748, 176 * k + 176, 828) for k in VALUES] + \
                            [(1632, 360, 1872, 472), (1440, 616, 1680, 728)]:
        a[y0:y1, x0:x1] = 0

    # help sentences
    for (x, y), lines in HELP:
        a[y:y + 128, x:x + 976] = 0
    # menu buttons: refill the box interior with a clean column of the same box
    for x, text in BUTTONS:
        a[385:464, x + 45:x + 500] = a[385:464, x + 45:x + 46]      # normal
        a[505:599, x + 45:x + 500] = a[505:599, x + 45:x + 46]      # selected
        jobs.append((fit(text, 46, 420, glow=GREEN_GLOW, fill=GREEN), x + 272, 424, (x, 360, x + 544, 488)))
        jobs.append((fit(text, 46, 420, **SEL), x + 272, 552, (x, 488, x + 544, 616)))
    # small selected boxes (same frame in both): interior rows 28..84, columns 20..219 of the 240x112 cell,
    # rebuilt from the Text Speed box's clean edges (left 20..28, right 211..219; flat in between)
    tpl = a[616:728, 1680:1920].copy()
    for r in range(28, 85):
        row = tpl[r]; row[29:211] = row[28]
    for x, y, text in ((1632, 472, "Text Skip"), (1680, 616, "Text Speed")):
        a[y + 28:y + 85, x + 20:x + 220] = tpl[28:85, 20:220]
        jobs.append((fit(text, 36, 186, **SEL), x + 120, y + 56, (x, y, x + 240, y + 112)))

    im = Image.fromarray(a)
    for lay, cx, cy, box in jobs:
        put_centred(im, lay, cx, cy, box)
    for (x, y), lines in HELP:
        for k, line in enumerate(lines):
            for col, off in (((0, 0, 0, 165), 3), ((255, 255, 255, 255), 0)):
                lay = fit(line, 38, 930, fill=col)
                cell = Image.new("RGBA", (976, 128), (0, 0, 0, 0))
                pictext.put(cell, lay, 488 + off, 50 + 60 * k + off, "ms")
                im.alpha_composite(cell, (x, y))
    return {"2d/system/config/config_02.dds": im}
