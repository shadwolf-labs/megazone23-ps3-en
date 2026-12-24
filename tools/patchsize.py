"""Size of the xdelta patch for a test disc (same method as tools/release.py, which writes the real patch), per
file on the disc. Reads the image in parallel parts. usage: python -X utf8 tools/patchsize.py test_X/MZ23_X.iso"""
import collections, os, sys
from concurrent.futures import ProcessPoolExecutor
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools")); sys.path.insert(0, os.path.join(ROOT, "tools", "ps3"))
import vcdiff
from iso_extract import files
ORIGINAL = os.path.join(ROOT, "Megazone 23 - Aoi Garland (Japan).iso")
W = vcdiff.WIN

def part(a):
    disc, lo, hi = a; n = 0; ch = []
    with open(ORIGINAL, "rb") as fs, open(disc, "rb") as ft:
        fs.seek(lo); ft.seek(lo)
        for o in range(lo, hi, W):
            s, t = fs.read(min(W, hi - o)), ft.read(min(W, hi - o)); k = len(vcdiff.window(s, t, o)); n += k
            if s != t: ch.append((o, k))
    return n, ch

if __name__ == "__main__":
    disc = sys.argv[1]; size = os.path.getsize(ORIGINAL); assert size == os.path.getsize(disc)
    step = 64 * W; jobs = [(disc, o, min(o + step, size)) for o in range(0, size, step)]
    with ProcessPoolExecutor(4) as ex: res = list(ex.map(part, jobs))
    ch = [c for _, x in res for c in x]
    with open(ORIGINAL, "rb") as f: table = files(f)
    by = collections.Counter()
    for o, k in ch:
        own = [p for p, ext in table.items() if any(l * 2048 < o + W and l * 2048 + s > o for l, s in ext)]
        by[" + ".join(os.path.basename(p) for p in own[:3])] += k
    print("patch: %.2f MB, %d MiB windows changed" % ((5 + sum(n for n, _ in res)) / 1e6, len(ch)))
    for p, n in by.most_common(12): print("  %8.2f MB  %s" % (n / 1e6, p))
