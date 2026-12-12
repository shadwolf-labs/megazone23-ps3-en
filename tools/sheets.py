"""Contact sheets of pictures: python -X utf8 tools/sheets.py SRC_DIR OUT_PREFIX [cols] [cell]
Each cell: the picture fitted on a checkerboard, with its index; OUT_PREFIX_index.txt lists index -> file."""
import os, sys
from PIL import Image, ImageDraw
src, out = sys.argv[1], sys.argv[2]
cols = int(sys.argv[3]) if len(sys.argv) > 3 else 6; cell = int(sys.argv[4]) if len(sys.argv) > 4 else 300
files = sorted(os.path.join(r, f) for r, _, fs in os.walk(src) for f in fs if f.lower().endswith((".dds", ".png")))
per = cols * 5
os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
with open(out + "_index.txt", "w", encoding="utf8") as ix:
    for s in range(0, len(files), per):
        sheet = Image.new("RGB", (cols * cell, 5 * (cell + 16)), (40, 40, 40)); d = ImageDraw.Draw(sheet)
        for k, f in enumerate(files[s:s + per]):
            im = Image.open(f).convert("RGBA"); im.thumbnail((cell - 4, cell - 4))
            bg = Image.new("RGBA", im.size, (90, 90, 120, 255)); bg.alpha_composite(im)
            x, y = (k % cols) * cell, (k // cols) * (cell + 16)
            sheet.paste(bg.convert("RGB"), (x + 2, y + 16)); d.text((x + 2, y + 2), f"{s + k}", fill=(255, 255, 0))
            ix.write(f"{s + k}\t{f}\t{Image.open(f).size}\n")
        sheet.save(f"{out}_{s // per:02d}.png")
print(len(files), "pictures")
