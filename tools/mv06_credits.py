"""English staff credits for the ending movie MV06.
The Japanese credits scroll up at a constant 67 px per 30 frames (measured, see NOTES.md): roll row Y is on screen
at y = Y - 67/30*(n - 932) for frames 913..5541 (n = frame number), then stays put.
work/movies/mv06/items.json = Japanese text boxes in roll coordinates (found from the frames);
script/en/credits_mv06.json = [{"ids": [...], "ja": ..., "en": text or null}] in roll order.
Draws work/movies/mv06/overlay.png (1280 x roll height, transparent; a black box over each replaced Japanese text
with the English on it) and returns the overlay arguments for tools/ps3/pamf_burn.py.
  python -X utf8 tools/mv06_credits.py      -> overlay.png + preview sheets work/movies/mv06/en_NN.png"""
import json, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, "work", "movies", "mv06")
FONT = os.path.join(ROOT, "work", "ipk", "font", "FOT-NewRodinPro-B.otf")
K0, K1, NUM, DEN = 932, 5541, 67, 30
SIZE = 22          # English text size (Japanese glyphs are ~22-24 px tall)
PAD = 5            # black box margin around the Japanese (the movie's sub-pixel scrolling wobbles by 1 px)
Y_EXPR = f"-(min(max(n\\,913)\\,{K1})-{K0})*{NUM}/{DEN}"


def load():
    items = {i["id"]: i for i in json.load(open(os.path.join(D, "items.json")))}
    groups = json.load(open(os.path.join(ROOT, "script", "en", "credits_mv06.json"), encoding="utf8"))
    return items, groups


def others(items, ids):
    return [b for i, b in items.items() if i not in ids]


def grow(mask, x0, x1, y0, y1, other, gap=70, rounds=4):
    """Widen a box to take in faint text pixels within `gap` px of it (not reaching other boxes)."""
    for _ in range(rounds):
        band = mask[max(0, y0 - 3):y1 + 3]
        cols = band.any(0)
        nx0, nx1 = x0, x1
        for x in range(x0 - 1, max(0, x0 - gap) - 1, -1):
            if cols[x] and not hit(other, x, y0, y1): nx0 = x
        for x in range(x1 + 1, min(mask.shape[1], x1 + gap + 1)):
            if cols[x] and not hit(other, x, y0, y1): nx1 = x
        rows = mask[:, nx0:nx1 + 1].any(1)
        ny0, ny1 = y0, y1
        while ny0 > y0 - 6 and rows[ny0 - 1]: ny0 -= 1
        while ny1 < y1 + 6 and rows[ny1 + 1]: ny1 += 1
        if (nx0, nx1, ny0, ny1) == (x0, x1, y0, y1): break
        x0, x1, y0, y1 = nx0, nx1, ny0, ny1
    return x0, x1, y0, y1


def hit(other, x, y0, y1):
    return any(b["x0"] - 4 <= x <= b["x1"] + 4 and b["y0"] < y1 and y0 < b["y1"] for b in other)


def render():
    items, groups = load()
    mn = np.load(os.path.join(D, "strip_min.npy")); H, W = mn.shape
    faint = mn > 45                          # thin strokes the detection threshold missed
    font = ImageFont.truetype(FONT, SIZE)
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    seen = set(); boxes = []; texts = []
    for g in groups:
        ids = g["ids"]; seen.update(ids)
        if g.get("en") is None: continue
        bx = [items[i] for i in ids]
        x0 = min(b["x0"] for b in bx); x1 = max(b["x1"] for b in bx)
        y0 = min(b["y0"] for b in bx); y1 = max(b["y1"] for b in bx)
        x0, x1, y0, y1 = grow(faint, x0, x1, y0, y1, others(items, ids))
        tw = d.textlength(g["en"], font=font)
        cy = (y0 + y1) / 2
        boxes.append((x0 - PAD - 3, y0 - PAD, max(x1, x0 + tw) + PAD + 3, y1 + PAD))
        texts.append((x0, cy, g["en"]))
    missing = set(items) - seen
    if missing: print("boxes not covered by credits_mv06.json:", sorted(missing))
    # overlap check between English boxes and kept (en null) Japanese boxes
    keep = [items[i] for g in groups if g.get("en") is None for i in g["ids"]]
    for b in boxes:
        for k in keep:
            if b[0] < k["x1"] and k["x0"] < b[2] and b[1] < k["y1"] and k["y0"] < b[3]:
                print("English box covers kept text", b, k)
    for i, a in enumerate(boxes):
        for b in boxes[i + 1:]:
            if a[0] < b[0] < a[2] and a[1] < b[1] < a[3] and b[2] > a[2]:
                pass
    for b in boxes: d.rectangle(b, fill=(0, 0, 0, 255))
    for x, cy, s in texts: d.text((x, cy), s, font=font, fill=(255, 255, 255, 255), anchor="lm")
    out = os.path.join(D, "overlay.png"); im.save(out)
    return out, im, mn


def previews(im, mn):
    crisp = np.load(os.path.join(D, "strip_crisp.npy"))
    base = Image.fromarray(crisp).convert("RGBA"); base.alpha_composite(im)
    ys = np.nonzero((mn > 110).any(1))[0]; k = 0
    for y in range(ys.min() - 20, ys.max() + 20, 1400):
        base.crop((0, y, 1280, y + 1400)).convert("RGB").save(os.path.join(D, f"en_{k:02d}.png")); k += 1
    return k


def overlay_args():
    out, _, _ = render()
    return (out, "0", Y_EXPR)


if __name__ == "__main__":
    out, im, mn = render(); print(out, previews(im, mn), "preview sheets")
