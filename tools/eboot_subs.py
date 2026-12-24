"""Live movie subtitles: adds a small routine + subtitle pictures to the game program (movies stay untouched).

The game draws every movie frame itself: FUN_000b8024 draws the frame as a 2D picture, then (optionally) the save
icon over it with transparency. We branch to our routine between the two (0xb8390). It looks up the movie's name
and time (microseconds), unpacks the right picture into video memory once, and draws it with the same calls the
movie frame uses. Everything lives in the unused padding of the program's two first segments, so the file keeps
its size. The picture goes into the unused end of the game's own movie buffer: no extra memory.

script/en/movies.json -> tools/movie_ass.py -> ffmpeg (same look as the burned-in version) -> packed pictures.
usage: python -X utf8 tools/eboot_subs.py      -> work/eboot/EBOOT_subs.elf + previews work/eboot/subs/*.png"""
import json, os, struct, subprocess, sys
import numpy as np
from PIL import Image
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools")); sys.path.insert(0, os.path.join(ROOT, "tools", "ps3"))
import movie_ass
from ppcasm import Asm

ELF = os.path.join(ROOT, "work", "eboot", "EBOOT.elf")
OUT = os.path.join(ROOT, "work", "eboot", "EBOOT_subs.elf")
PREV = os.path.join(ROOT, "work", "eboot", "subs")
SUBS = os.path.join(ROOT, "work", "movies", "subs")
# padding after segment 0 (code, read-only) and segment 1 (data, writable); (address, file offset, end offset)
CODE = (0x2525c0, 0x2425c0, 0x250000)
DATA = (0x272900, 0x262900, 0x270000)          # after the thread-local template (ends 0x2728a0)
HOOK, HOOK_OLD = 0xB8390, 0x2FB60000           # cmpdi cr7, r22, 0
# the game reserves 32 MB for movie frames and uses 4 x 0x384000 bytes (measured); we take the last MB
EXTRA, EXTRA_SIZE = 0x1F00000, 0x100000
T_PLAYER, T_CTX = -0x7708, -0x65E4             # TOC slots: movie player pointer, graphics context pointer
F_SETTEX, F_OFFSET, F_CONST, F_DRAW, F_FILTER = 0x5553C, 0x250D8C, 0x20DDB8, 0x20CEE0, 0x20C944
VPAD = 2                                       # transparent border around every picture


def render(ass, t):
    """the subtitle picture at time t (seconds), RGBA 1280x720, straight alpha."""
    rel = os.path.relpath(ass, ROOT).replace("\\", "/")
    p = subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", f"color=black@0:s=1280x720:r=100:d=0.01,format=rgba",
                        "-vf", f"setpts=PTS+{t}/TB,ass={rel}:alpha=1", "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgba", "-"],
                       cwd=ROOT, capture_output=True)
    assert p.returncode == 0 and len(p.stdout) == 1280 * 720 * 4, p.stderr.decode()
    return np.frombuffer(p.stdout, np.uint8).reshape(720, 1280, 4)


def intervals(lines):
    """[(start, end)] in which the set of visible lines does not change."""
    ts = sorted({t for l in lines for t in l[:2]})
    return [(a, b) for a, b in zip(ts, ts[1:]) if any(l[0] <= a and l[1] >= b for l in lines)]


# 16 colours (value, alpha): black outline/shadow with 6 strengths, then opaque-ish greys up to white
PAL = [(0, 0), (0, 36), (0, 73), (0, 109), (0, 146), (0, 182), (0, 219), (0, 255),
       (32, 255), (64, 255), (96, 255), (128, 255), (160, 255), (192, 255), (224, 255), (255, 255)]


def quantise(px):        # ffmpeg draws black as 16 and white as 235
    a = px[..., 3].astype(int); v = px[..., :3].astype(int).mean(-1); v = np.clip((v - 16) * 255 / 219, 0, 255)
    pal = np.array(PAL); cost = np.abs(a[..., None] - pal[:, 1]) * 2 + np.abs(v[..., None] - pal[:, 0]) * (a[..., None] / 255)
    return cost.argmin(-1).astype(np.uint8)


def pack(idx):
    """run lengths: byte = colour << 4 | n; n < 15: n+1 pixels, n = 15: 16 + next u16 (big-endian) pixels."""
    f = idx.ravel(); cut = np.flatnonzero(np.diff(f)) + 1
    out = bytearray(); st = np.concatenate([[0], cut]); en = np.concatenate([cut, [len(f)]])
    for a, b in zip(st, en):
        n = int(b - a); c = int(f[a]) << 4
        while n:
            if n < 16: out.append(c | n - 1); n = 0
            else: k = min(n, 65535 + 16); out.append(c | 15); out += struct.pack(">H", k - 16); n -= k
    return bytes(out)


def unpack(b, n):
    out = []; i = 0
    while len(out) < n:
        c, k = b[i] >> 4, b[i] & 15; i += 1
        if k == 15: k = 15 + struct.unpack(">H", b[i:i + 2])[0]; i += 2
        out += [c] * (k + 1)
    assert len(out) == n and i == len(b); return np.array(out, np.uint8)


def pictures():
    cwd = os.getcwd(); os.chdir(ROOT)
    try: movie_ass.main(SUBS)
    finally: os.chdir(cwd)
    movies = json.load(open(os.path.join(ROOT, "script", "en", "movies.json"), encoding="utf8"))
    os.makedirs(PREV, exist_ok=True); res = []
    for name, lines in movies.items():
        if name.startswith("_"): continue
        for a, b in intervals(lines):
            px = render(os.path.join(SUBS, name + ".ass"), (a + b) / 2)
            ys, xs = np.nonzero(px[..., 3])
            x0, x1 = max(0, xs.min() - VPAD), min(1280, xs.max() + 1 + VPAD)
            y0, y1 = max(0, ys.min() - VPAD), min(720, ys.max() + 1 + VPAD)
            w = x1 - x0 + 15 & ~15; x0 = min(x0, 1280 - w); x1 = x0 + w      # row length a multiple of 64 bytes
            idx = quantise(px[y0:y1, x0:x1]); data = pack(idx)
            assert (unpack(data, idx.size) == idx.ravel()).all()
            assert idx.size * 4 <= EXTRA_SIZE
            pal = np.array([(v, v, v, al) for v, al in PAL], np.uint8)
            Image.fromarray(pal[idx], "RGBA").save(os.path.join(PREV, f"{name}_{int(a * 100):05d}.png"))
            res.append((name, a, b, int(x0), int(y0), int(x1 - x0), int(y1 - y0), data))
    return res


ENTRY = 48     # name, start us, end us, w, h, data address, 4 floats (x, y, w, h as parts of the picture), 2 unused


def routine(base, table, palette, state, tex):
    """r26-r31 of the caller are saved; r22-r24, r27 of FUN_000b8024 are only read."""
    a = Asm(base); FR = 0x110
    a.mflr(0); a.stdu(1, -FR, 1); a.std(0, FR + 16, 1)
    for i, r in enumerate((28, 29, 30, 31)): a.std(r, 0xE0 + 8 * i, 1)
    a.la32(29, state)
    a.lwz(31, T_PLAYER, 2); a.lwz(31, 0, 31)                       # r31 = movie player
    a.cmplwi(31, 0); a.bc("beq", "none")
    a.addi(9, 31, 4); a.lwz(0, 0x18, 31); a.cmplwi(0, 16); a.bc("blt", "short"); a.lwz(9, 4, 31)
    a.label("short"); a.lwz(8, 0, 9); a.oris(8, 8, 0x2020); a.ori(8, 8, 0x2020)       # first 4 letters of the name
    a.ld(7, 0x658, 31)                                             # r7 = time, microseconds
    a.la32(30, table)
    a.label("next"); a.lwz(0, 0, 30); a.cmpwi(0, 0); a.bc("beq", "none")
    a.cmplw(0, 8); a.bc("bne", "skip")
    a.lwz(0, 4, 30); a.cmpld(7, 0); a.bc("blt", "skip")
    a.lwz(0, 8, 30); a.cmpld(7, 0); a.bc("blt", "found")
    a.label("skip"); a.addi(30, 30, ENTRY); a.b("next")
    a.label("none"); a.li(0, 0); a.stw(0, 0, 29); a.b("out")
    # already unpacked? same entry, same buffer, time moved forward
    a.label("found"); a.lwz(28, 0x684, 31); a.lis(0, EXTRA >> 16); a.add(28, 28, 0)
    a.lwz(0, 0, 29); a.cmplw(0, 30); a.bc("bne", "load")
    a.lwz(0, 4, 29); a.cmplw(0, 28); a.bc("bne", "load")
    a.ld(0, 8, 29); a.cmpld(7, 0); a.bc("bgt", "draw")
    a.label("load"); a.stw(30, 0, 29); a.stw(28, 4, 29); a.std(7, 8, 29)
    a.lwz(10, 12, 30); a.lwz(11, 16, 30)                           # w, h
    a.la32(5, tex); a.sth(10, 8, 5); a.sth(11, 10, 5); a.slwi(0, 10, 2); a.stw(0, 16, 5)
    a.mullw(6, 10, 11); a.lwz(9, 20, 30); a.la32(4, palette); a.mr(8, 28)              # pixels left, source, colours, target
    a.label("run"); a.lbz(0, 0, 9); a.addi(9, 9, 1)
    a.rlwinm(11, 0, 30, 26, 29); a.add(11, 11, 4); a.lwz(11, 0, 11)                    # colour
    a.rlwinm(10, 0, 0, 28, 31); a.cmpwi(10, 15); a.bc("bne", "len")
    a.lhz(10, 0, 9); a.addi(9, 9, 2); a.addi(10, 10, 15)
    a.label("len"); a.addi(10, 10, 1); a.mtctr(10)
    a.raw(31 << 26 | 6 << 21 | 10 << 16 | 6 << 11 | 40 << 1)       # subf r6, r10, r6
    a.label("fill"); a.stw(11, 0, 8); a.addi(8, 8, 4); a.bc("bdnz", "fill")
    a.cmpwi(6, 0); a.bc("bgt", "run")
    a.sync()
    a.mr(3, 28); a.addi(4, 1, 0x70); a.bl(F_OFFSET); a.ld(2, 0x28, 1)
    a.lwz(0, 0x70, 1); a.la32(5, tex); a.stw(0, 20, 5)
    a.label("draw"); a.ld(0, 0x658, 31); a.std(0, 8, 29)
    a.lwz(28, T_CTX, 2)
    a.lwz(3, 0, 28); a.la32(4, tex); a.bl(F_SETTEX); a.nop()
    a.lwz(3, 0, 28); a.li(4, 0); a.li(5, 0); a.li(6, 2); a.li(7, 2); a.li(8, 1); a.bl(F_FILTER); a.nop()    # smooth when scaled (SD)
    # position matrix = the movie's own one (r23), narrowed to our rectangle
    for o in range(0, 64, 4): a.lwz(0, o, 23); a.stw(0, 0x80 + o, 1)
    for size, move, k in ((0, 48, 0), (20, 52, 4)):
        a.lfs(1, 0x80 + size, 1); a.lfs(2, 0x80 + move, 1); a.lfs(3, 24 + k, 30); a.lfs(4, 32 + k, 30)
        a.fmadds(2, 1, 3, 2); a.fmuls(1, 1, 4); a.stfs(1, 0x80 + size, 1); a.stfs(2, 0x80 + move, 1)
    a.lwz(3, 0, 28); a.li(4, 0); a.li(5, 16); a.addi(6, 1, 0x80); a.bl(F_CONST); a.nop()
    a.lwz(3, 0, 28); a.li(4, 6); a.li(5, 0); a.li(6, 4); a.bl(F_DRAW); a.nop()
    a.label("out")
    a.ld(0, FR + 16, 1)
    for i, r in enumerate((28, 29, 30, 31)): a.ld(r, 0xE0 + 8 * i, 1)
    a.mtlr(0); a.addi(1, 1, FR)
    a.raw(HOOK_OLD); a.blr()
    return a.code()


def build():
    e = bytearray(open(ELF, "rb").read())
    pics = pictures()
    # writable: state (16) + texture description (24) + table + palette; packed pictures fill both areas
    da, do, dend = DATA; ca, co, cend = CODE
    state, tex, table = da, da + 16, da + 48
    palette = table + ENTRY * len(pics) + 16
    dpos = palette + 64; cpos = ca + 0x400
    w = lambda va, b, area: e.__setitem__(slice(area[1] + va - area[0], area[1] + va - area[0] + len(b)), b)
    # A8R8G8B8 linear, 1 mip, 2D, no border flag as the movie's own; default channel order; location 0 (video memory)
    w(tex, struct.pack(">BBBBIHHHBBII", 0xA5, 1, 2, 0, 0xAAE4, 0, 0, 1, 0, 0, 0, 0), DATA)
    w(palette, b"".join(struct.pack(">BBBB", al, v, v, v) for v, al in PAL), DATA)
    for i, (name, t0, t1, x, y, pw, ph, data) in enumerate(pics):
        if cpos + len(data) <= ca + cend - co: at, area = cpos, CODE; cpos += len(data)
        else:
            at, area = dpos, DATA; dpos += len(data)
            assert dpos <= da + dend - do, "subtitle pictures do not fit"
        w(at, data, area)
        w(table + i * ENTRY, struct.pack(">4s5I4f2I", name.encode(), int(t0 * 1e6), int(t1 * 1e6), pw, ph, at,
                                         x / 1280, y / 720, pw / 1280, ph / 720, 0, 0), DATA)
    code = routine(ca, table, palette, state, tex); assert len(code) <= 0x400
    w(ca, code, CODE)
    def patch(va, old, new):
        o = va - 0x10000; assert struct.unpack(">I", e[o:o + 4])[0] == old, hex(va); e[o:o + 4] = struct.pack(">I", new)
    patch(HOOK, HOOK_OLD, 0x48000001 | (ca - HOOK) & 0x3FFFFFC)
    # the two segments now reach over their padding
    for i, end in ((0, co + cpos - ca), (1, do + dpos - da)):
        p = 64 + i * 56; off, va, pa, fs, ms = struct.unpack(">5Q", e[p + 8:p + 48])
        assert fs == ms; n = end - off + 15 & ~15
        e[p + 32:p + 48] = struct.pack(">QQ", n, n)
    assert len(e) == os.path.getsize(ELF)
    print(f"{len(pics)} subtitle pictures, code {len(code)} bytes, used {cpos - ca:,} + {dpos - da:,} of {cend - co:,} + {dend - do:,}")
    return bytes(e)


def eboot_bin():
    """the file for the disc, same size as the original EBOOT.BIN."""
    import selfpack
    rd = lambda *p: open(os.path.join(ROOT, *p), "rb").read()
    S = selfpack.pack(rd("work", "eboot", "EBOOT.BIN"), rd("work", "eboot", "EBOOT.elf"), build(),
                      os.path.join(ROOT, "captures", "rpcs3", "rpcs3.exe"))
    return bytes(S.d)


if __name__ == "__main__":
    open(OUT, "wb").write(build()); print(OUT)
