"""Log the game's video-memory heap and the movie frame addresses while a run is going (reads only).
usage: python -X utf8 tools/vmem.py RUN SECONDS"""
import collections, os, struct, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import run as R
from movmon import Mem
pid = int(open(os.path.join(R.ROOT, "captures", sys.argv[1], "pid.txt")).read()); m = Mem(pid)
def heap(n):
    """(free bytes, largest free block, total) by walking the heap's block list."""
    h = m.u32(m.u32(0x269868)) + n * 0x20; p = m.u32(h + 4); free = big = tot = 0
    for _ in range(200000):
        b = m.read(p, 12)
        if not b: return None
        tag, _x, sz = struct.unpack(">III", b)
        if tag == 0x5874734C: return free, big, tot
        if tag not in (0x586C6544, 0x586D654D): return None
        s = (sz >> 8) * 16; tot += s + 16
        if tag == 0x586C6544: free += s; big = max(big, s)
        p += s + 16
seen = collections.OrderedDict(); t0 = time.time(); low = 1 << 40; last = 0
while time.time() - t0 < float(sys.argv[2]):
    try: p = m.player()
    except Exception: p = None
    if p and p[2] in (6, 7):
        base, off = m.u32(p[3] + 0x684), m.u32(p[3] + 0x130)
        k = seen.setdefault(p[0], [base, set(), 0, None]); k[1].add(off); k[2] = max(k[2], p[1])
        if k[3] is None or time.time() - last > 3: k[3] = heap(2); last = time.time()
    time.sleep(0.01)
print("heap 2 now", heap(2))
for n, (b, o, t, h) in seen.items():
    o = sorted(x for x in o if x); print(n, "buffer %x" % b, "to %.1fs" % t, "frames", len(o), "offsets", ["%x" % (x - o[0]) for x in o], "heap", h)
