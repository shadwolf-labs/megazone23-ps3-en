"""Story text painted into scenery pictures (found by the full picture sweep, 2026-12-12):
- script/bg/bg_019_a/_b: construction-site banner "MDC TV / 新社屋建設予定地" -> 2nd line in English.
- script/bg/bg_023_a/_b: big street screen "ニュース速報" (breaking news) -> "BREAKING / NEWS".
- script/event/ev019: Ayaka's MDC staff ID card, tilted ~32 degrees, partly under her thumb.
Shop signs and adverts in the street scenes are scenery and stay as drawn (docs/DECISIONS.md).
Text is removed by filling the letter pixels from their surroundings (diffusion), then English is drawn."""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
IPK = os.path.join(ROOT, "work", "ipk")
F = "C:/Windows/Fonts/"

def load(rel):
    return Image.open(os.path.join(IPK, rel)).convert("RGBA")

def fill(im, mask, iters=400, nosrc=None):
    """Replace mask pixels by repeated averaging of their neighbours (smooth inpaint), worked in the mask's box."""
    ys, xs = np.where(mask)
    if not len(xs): return im.copy()
    x0, y0 = max(0, xs.min() - 4), max(0, ys.min() - 4); x1, y1 = xs.max() + 5, ys.max() + 5
    ns = None if nosrc is None else nosrc[y0:y1, x0:x1]
    part = _fill(im.crop((x0, y0, x1, y1)), mask[y0:y1, x0:x1], iters, ns)
    out = im.copy(); out.paste(part, (x0, y0)); return out

def _fill(im, mask, iters, nosrc=None):
    a = np.asarray(im).astype(np.float32).copy(); m = mask.astype(bool)
    known = ~m if nosrc is None else ~m & ~nosrc          # nosrc: pixels never used as a source
    for _ in range(iters):
        s = np.zeros_like(a); n = np.zeros(m.shape, np.float32)
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            k = np.roll(known, (dy, dx), (0, 1)); s += np.roll(a, (dy, dx), (0, 1)) * k[..., None]; n += k
        upd = m & (n > 0)
        a[upd] = s[upd] / n[upd][:, None]
        known = known | upd
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))

def grow(mask, r):
    return np.asarray(Image.fromarray(mask.astype(np.uint8) * 255).filter(ImageFilter.MaxFilter(2 * r + 1))) > 0

def box_mask(shape, box):
    m = np.zeros(shape[:2], bool); x0, y0, x1, y1 = box; m[y0:y1, x0:x1] = True; return m

def fit_font(path, text, w, size):
    while size > 6:
        f = ImageFont.truetype(path, size)
        if f.getlength(text) <= w: return f
        size -= 1
    return ImageFont.truetype(path, size)

# ---- banner (bg_019) --------------------------------------------------------------------------------
BANNER_LINE2 = (1112, 640, 1650, 730)       # Japanese 2nd line (x0, y0, x1, y1)

def banner(rel):
    im = load(rel); a = np.asarray(im).astype(int)
    lum = a[..., :3].mean(2)
    m = box_mask(a.shape, BANNER_LINE2) & (lum < 150)
    ink = a[m][:, :3].mean(0).astype(int)              # the banner's brown letter colour
    out = fill(im, grow(m, 2))
    d = ImageDraw.Draw(out)
    x0, y0, x1, y1 = BANNER_LINE2
    f = fit_font(F + "arialbd.ttf", "Site of New Headquarters", x1 - x0 - 10, 58)
    d.text(((x0 + x1) / 2, (y0 + y1) / 2 + 2), "Site of New Headquarters", font=f, fill=tuple(ink) + (255,),
           anchor="mm")
    return out

# ---- street screen (bg_023) ---------------------------------------------------------------------------
SCREEN_BOXES = [(850, 314, 962, 352), (955, 360, 1060, 422)]   # 2nd starts below the white swoosh      # ニュース, 速報

def screen(rel):
    im = load(rel); a = np.asarray(im).astype(int)
    lum = a[..., :3].mean(2); blue = a[..., 2] - a[..., 0]
    m = np.zeros(lum.shape, bool)
    for b in SCREEN_BOXES:
        m |= box_mask(a.shape, b) & ((lum > 150) | ((blue > 60) & (lum < 90)))   # white letters + dark shadow
    out = fill(im, grow(m, 2))
    lay = Image.new("RGBA", out.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    f1 = fit_font(F + "georgiaz.ttf", "BREAKING", 108, 30); f2 = fit_font(F + "georgiaz.ttf", "NEWS", 112, 56)
    for dx, dy, col in ((3, 3, (10, 40, 110, 200)), (0, 0, (245, 248, 255, 255))):
        d.text((906 + dx, 336 + dy), "BREAKING", font=f1, fill=col, anchor="mm")
        d.text((1008 + dx, 388 + dy), "NEWS", font=f2, fill=col, anchor="mm")
    out.alpha_composite(lay); return out

# ---- ID card (ev019) ------------------------------------------------------------------------------------
ANGLE = 32.0                     # text rises to the right by this many degrees
THUMB = [(549, 789), (650, 762), (700, 748), (700, 1080), (499, 1080), (518, 900), (529, 850), (549, 791)]  # incl. outline
# (centre x, centre y, length along the text, height across) of each Japanese item, and its English
CARD = [((400, 768), 64, 18, "Staff No.", "arial.ttf", 13),
        ((415, 821), 40, 18, "Name", "arial.ttf", 13),
        ((555, 728), 196, 50, "Ayaka Chitose", "arialbd.ttf", 30),
        ((541, 801), 226, 14, "This certifies that the above person is an employee of our company.", "arial.ttf", 9),
        ((520, 868), 130, 24, "MDC TV Inc.", "arialbd.ttf", 17),
        ((520, 896), 110, 16, "Shinagawa, Tokyo", "arial.ttf", 10)]

def rot_rect(c, length, h):
    t = np.radians(ANGLE); u = np.array([np.cos(t), -np.sin(t)]); v = np.array([np.sin(t), np.cos(t)])
    c = np.array(c, float)
    return [tuple(c + sx * u * length / 2 + sy * v * h / 2) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]

def poly_mask(size, poly):
    m = Image.new("L", size, 0); ImageDraw.Draw(m).polygon(poly, fill=255); return np.asarray(m) > 0

def id_card(rel="script/event/ev019.dds"):
    im = load(rel); a = np.asarray(im).astype(int)
    thumb = poly_mask(im.size, THUMB)
    dark = a[..., :3].max(2) < 222                  # letters incl. their light anti-aliasing
    m = np.zeros(dark.shape, bool)
    for c, L, h, *_ in CARD:
        m |= poly_mask(im.size, rot_rect(c, L, h)) & dark
    m &= ~thumb
    out = fill(im, grow(m, 2) & ~thumb, nosrc=grow(thumb, 2))
    for (cx, cy), L, h, text, font, size in CARD:
        f = fit_font(F + font, text, L, size)
        w = int(f.getlength(text)) + 8; hh = size * 2
        lay = Image.new("RGBA", (w, hh), (0, 0, 0, 0))
        ImageDraw.Draw(lay).text((w / 2, hh / 2), text, font=f, fill=(20, 20, 20, 255), anchor="mm")
        lay = lay.rotate(ANGLE, resample=Image.BICUBIC, expand=True)
        full = Image.new("RGBA", out.size, (0, 0, 0, 0))
        full.alpha_composite(lay, (int(cx - lay.width / 2), int(cy - lay.height / 2)))
        al = np.asarray(full.getchannel("A")).copy(); al[thumb] = 0     # stays under the thumb
        full.putalpha(Image.fromarray(al)); out.alpha_composite(full)
    return out

def pictures():
    out = {}
    for s in ("a", "b"):
        out[f"script/bg/bg_019_{s}.dds"] = banner(f"script/bg/bg_019_{s}.dds")
        out[f"script/bg/bg_023_{s}.dds"] = screen(f"script/bg/bg_023_{s}.dds")
    out["script/event/ev019.dds"] = id_card()
    return out

if __name__ == "__main__":
    os.makedirs(os.path.join(ROOT, "work", "pic_en"), exist_ok=True)
    crops = {"bg_019_a": (1000, 450, 1800, 780), "bg_019_b": (1000, 450, 1800, 780),
             "bg_023_a": (750, 250, 1150, 480), "bg_023_b": (750, 250, 1150, 480), "ev019": (300, 640, 720, 960)}
    for k, v in pictures().items():
        n = os.path.basename(k)[:-4]
        v.convert("RGB").crop(crops[n]).save(os.path.join(ROOT, "work", "pic_en", n + "_crop.png"))
