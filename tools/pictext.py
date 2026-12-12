"""Draw English text into game pictures (Pillow). Game-independent helpers.
text_layer(text, font, size, ...) -> RGBA image of the text (with optional outline, glow, horizontal stretch),
auto-shrunk to max_w. put(im, layer, x, y, anchor) pastes it. erase(im, box, ...) clears a box."""
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import numpy as np

def font(path, size):
    return ImageFont.truetype(path, size)

def text_layer(text, fpath, size, fill=(255, 255, 255, 255), stroke=0, stroke_fill=(0, 0, 0, 255),
               glow=None, stretch=1.0, max_w=None, min_size=8, spacing=0):
    """glow = (radius, (r,g,b), strength) soft halo behind the text. spacing = extra px between letters."""
    while True:
        f = ImageFont.truetype(fpath, size)
        w = _width(text, f, stroke, spacing) * stretch
        if not max_w or w <= max_w or size <= min_size: break
        size -= 1
    asc, desc = f.getmetrics()
    pad = stroke + (glow[0] * 2 if glow else 0) + 2
    W = int(_width(text, f, stroke, spacing)) + 2 * pad; H = asc + desc + 2 * pad
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    if spacing:
        x = pad
        for ch in text:
            d.text((x, pad), ch, font=f, fill=fill, stroke_width=stroke, stroke_fill=stroke_fill)
            x += f.getlength(ch) + spacing
    else:
        d.text((pad, pad), text, font=f, fill=fill, stroke_width=stroke, stroke_fill=stroke_fill)
    if glow:
        r, col, k = glow
        a = lay.getchannel("A").filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(r))
        a = a.point(lambda v: min(255, int(v * k)))
        g = Image.new("RGBA", lay.size, col + (0,)); g.putalpha(a)
        g.alpha_composite(lay); lay = g
    if stretch != 1.0:
        lay = lay.resize((max(1, int(lay.width * stretch)), lay.height), Image.LANCZOS)
    lay.info["pad"] = pad; lay.info["asc"] = asc; lay.info["size"] = size; lay.info["stretch"] = stretch
    return lay

def _width(text, f, stroke, spacing):
    return f.getlength(text) + 2 * stroke + spacing * max(0, len(text) - 1)

def put(im, lay, x, y, anchor="ls"):
    """anchor: first letter l/m/r (left/centre/right of the ink), second s (baseline y) or m (centre of the
    layer box). Coordinates are for the text itself, not the padding."""
    pad = lay.info.get("pad", 0); asc = lay.info.get("asc", 0)
    padx = pad * lay.info.get("stretch", 1.0)
    if anchor[0] == "l": px = x - padx
    elif anchor[0] == "m": px = x - lay.width / 2
    else: px = x - lay.width + padx
    py = y - pad - asc if anchor[1] == "s" else y - lay.height // 2
    im.alpha_composite(lay, (int(round(px)), int(round(py))))

def ink_width(lay):
    return lay.width - 2 * lay.info.get("pad", 0) * lay.info.get("stretch", 1.0)

def erase(im, box, color=None):
    """Clear box: to transparent (color None) or to a colour."""
    x0, y0, x1, y1 = box
    im.paste(Image.new("RGBA", (x1 - x0, y1 - y0), color or (0, 0, 0, 0)), (x0, y0))

def ink_box(im, thr=40, box=None):
    a = np.asarray(im.convert("RGBA"))
    if box: a = a[box[1]:box[3], box[0]:box[2]]
    m = a[..., 3] > thr if a[..., 3].min() < 255 else a[..., :3].max(2) > thr
    ys, xs = np.where(m)
    if not len(xs): return None
    ox, oy = (box[0], box[1]) if box else (0, 0)
    return xs.min() + ox, ys.min() + oy, xs.max() + 1 + ox, ys.max() + 1 + oy
