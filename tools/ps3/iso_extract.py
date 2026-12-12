"""List or extract the files of a PS3 disc image (.iso, 2048-byte sectors, ISO9660).
Handles multi-extent files (PS3 splits big files into several directory records).
Also reports which files sit in the encrypted area of the disc (region table in sector 0).
usage: python -X utf8 -I tools/ps3/iso_extract.py IMAGE.iso [OUTDIR]   (no OUTDIR = list only)"""
import os, struct, sys

def regions(f):
    """Encrypted sector ranges [start, end) from the PS3 region table (odd regions are encrypted)."""
    f.seek(0); s = f.read(4096)
    n = struct.unpack(">I", s[:4])[0]
    b = [struct.unpack(">I", s[8 + 4 * i:12 + 4 * i])[0] for i in range(n * 2)]
    return [(b[i] + 1, b[i + 1]) for i in range(1, len(b) - 1, 2)]

def files(f):
    """Yield (path, [(lba, size), ...]) for every file."""
    def rd(lba, n): f.seek(lba * 2048); return f.read(n)
    pvd = rd(16, 2048)
    assert pvd[1:6] == b"CD001", "not an ISO9660 image"
    out = {}
    def walk(lba, size, path):
        data = rd(lba, size); i = 0
        while i < len(data):
            L = data[i]
            if L == 0: i = (i // 2048 + 1) * 2048; continue
            r = data[i:i + L]; i += L
            el, sz, fl, nl = struct.unpack("<I", r[2:6])[0], struct.unpack("<I", r[10:14])[0], r[25], r[32]
            nm = r[33:33 + nl]
            if nm in (b"\0", b"\1"): continue
            name = nm.decode("latin1").split(";")[0]
            if fl & 2: walk(el, sz, path + name + "/")
            else: out.setdefault(path + name, []).append((el, sz))
    root = pvd[156:190]
    walk(struct.unpack("<I", root[2:6])[0], struct.unpack("<I", root[10:14])[0], "")
    return out

def main():
    img = sys.argv[1]; dest = sys.argv[2] if len(sys.argv) > 2 else None
    with open(img, "rb") as f:
        enc = regions(f)
        for path, ext in sorted(files(f).items(), key=lambda kv: kv[1][0][0]):
            total = sum(s for _, s in ext)
            e = any(a <= ext[0][0] < b for a, b in enc)
            print(f"{ext[0][0]:8d} {total:14,d} {'ENC' if e else '   '} {len(ext)} {path}")
            if dest:
                op = os.path.join(dest, *path.split("/")); os.makedirs(os.path.dirname(op), exist_ok=True)
                with open(op, "wb") as o:
                    for lba, sz in ext:
                        f.seek(lba * 2048)
                        while sz:
                            b = f.read(min(sz, 1 << 24)); o.write(b); sz -= len(b)

if __name__ == "__main__":
    main()
