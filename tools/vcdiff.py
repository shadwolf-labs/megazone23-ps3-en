"""Minimal VCDIFF (RFC 3284) writer/reader, xdelta3-compatible (from the Harlock PS2 project's tools/vcdiff.py,
made streaming and numpy-fast for multi-GB disc images). No secondary compression, default code table, one window
per 1 MiB of target with the same range of the source as its source segment, ADD / COPY (mode 0) instructions
only, and xdelta3's Adler-32 of each target window (Win_Indicator bit 0x04), so xdelta3 and the patchers built on
it (Delta Patcher, xdeltaUI, Rom Patcher JS) reject a wrong source file. Source and target must be the same size
or the target larger (extra windows have no source segment overlap beyond the source end).
usage: vcdiff.py make <source> <target> <patch> | apply <source> <patch> <out>"""
import sys, zlib
import numpy as np
WIN = 1 << 20
MINCOPY = 8

def vint(n):
    b = [n & 0x7F]; n >>= 7
    while n: b.append(0x80 | (n & 0x7F)); n >>= 7
    return bytes(reversed(b))

def rint(buf, p):
    n = 0
    while True:
        c = buf[p]; p += 1; n = (n << 7) | (c & 0x7F)
        if not c & 0x80: return n, p

def runs(src, tgt):
    """-> list of (start, end, equal) covering tgt; equal runs shorter than MINCOPY are merged into ADDs."""
    n = len(tgt); m = min(n, len(src))
    eq = np.zeros(n, bool)
    if m: eq[:m] = np.frombuffer(src, np.uint8, m) == np.frombuffer(tgt, np.uint8, m)
    d = np.flatnonzero(np.diff(eq.astype(np.int8))) + 1
    bounds = np.concatenate(([0], d, [n])).tolist()
    out = []
    for a, b in zip(bounds[:-1], bounds[1:]):
        e = bool(eq[a]) and (b - a >= MINCOPY or b == n)
        if out and not e and not out[-1][2]: out[-1] = (out[-1][0], b, False)   # merge neighbouring ADDs
        else: out.append((a, b, e))
    return out

def window(src, tgt, s0):
    data, inst, addr = bytearray(), bytearray(), bytearray()
    if src == tgt:
        inst += bytes([19]) + vint(len(tgt)); addr += vint(0)
    else:
        for a, b, e in runs(src, tgt):
            if e: inst += bytes([19]) + vint(b - a); addr += vint(a)
            else: inst += bytes([1]) + vint(b - a); data += tgt[a:b]
    body = vint(len(tgt)) + b'\x00' + vint(len(data)) + vint(len(inst)) + vint(len(addr)) + \
           zlib.adler32(tgt).to_bytes(4, 'big') + data + inst + addr
    return bytes([0x01 | 0x04]) + vint(len(src)) + vint(s0) + vint(len(body)) + body

def make(src_path, tgt_path, patch_path):
    import os
    ssize = os.path.getsize(src_path)
    with open(src_path, 'rb') as fs, open(tgt_path, 'rb') as ft, open(patch_path, 'wb') as fo:
        fo.write(b'\xd6\xc3\xc4\x00\x00'); o = 0
        while True:
            t = ft.read(WIN)
            if not t: break
            fs.seek(min(o, ssize)); s = fs.read(WIN) if o < ssize else b''
            if not s:                                   # beyond the source: whole window is ADD
                body = vint(len(t)) + b'\x00' + vint(len(t)) + vint(len(bytes([1]) + vint(len(t)))) + vint(0) + \
                       zlib.adler32(t).to_bytes(4, 'big') + t + bytes([1]) + vint(len(t))
                fo.write(bytes([0x04]) + vint(len(body)) + body)
            else:
                fo.write(window(s, t, o))
            o += len(t)

def apply(src_path, patch_path, out_path):
    with open(src_path, 'rb') as fs, open(patch_path, 'rb') as fp, open(out_path, 'wb') as fo:
        patch = fp.read()
        assert patch[:4] == b'\xd6\xc3\xc4\x00' and patch[4] == 0
        p = 5
        while p < len(patch):
            wi = patch[p]; p += 1
            assert wi in (0x01, 0x05, 0x04, 0x00)
            seg = b''
            if wi & 1:
                ssz, p = rint(patch, p); spos, p = rint(patch, p); fs.seek(spos); seg = fs.read(ssz)
            enc, p = rint(patch, p); end = p + enc
            tsz, p = rint(patch, p); assert patch[p] == 0; p += 1
            dl, p = rint(patch, p); il, p = rint(patch, p); al, p = rint(patch, p)
            ck = None
            if wi & 4: ck = int.from_bytes(patch[p:p + 4], 'big'); p += 4
            data = patch[p:p + dl]; p += dl; ins = patch[p:p + il]; p += il; ad = patch[p:p + al]; p += al
            assert p == end
            t = bytearray(); dp = ip = ap = 0
            while ip < len(ins):
                c = ins[ip]; ip += 1; sz, ip = rint(ins, ip)
                if c == 1: t += data[dp:dp + sz]; dp += sz
                elif c == 19:
                    a, ap = rint(ad, ap); assert a + sz <= len(seg); t += seg[a:a + sz]
                else: raise ValueError('code %d' % c)
            assert len(t) == tsz
            if ck is not None and zlib.adler32(bytes(t)) != ck: raise ValueError('wrong source file (checksum)')
            fo.write(t)

if __name__ == '__main__':
    cmd, a, b, c = sys.argv[1:5]
    (make if cmd == 'make' else apply)(a, b, c)
