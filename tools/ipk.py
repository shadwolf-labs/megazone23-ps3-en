"""DATA.IPH (index) + DATA.IPK (data) archive of Megazone 23 PS3.
IPH: "IPK1", u32 0x10, u32 count (LE), u32 ?, then count entries of 0x50 bytes:
  name[0x40] (backslashes, 0-padded), u32 flags, u32 stored size, u32 offset in IPK, u32 real size (all LE).
  flags 3 = zlib-compressed (others: see summary).
usage: python -X utf8 -I tools/ipk.py list | extract [OUTDIR=work/ipk] [FILTER]"""
import os, struct, sys, zlib
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IPH = os.path.join(ROOT, "work/disc/PS3_GAME/USRDIR/DATA_P/DATA.IPH")
IPK = os.path.join(ROOT, "work/disc/PS3_GAME/USRDIR/DATA_P/DATA.IPK")

def read_index(path=IPH):
    d = open(path, "rb").read()
    assert d[:4] == b"IPK1"
    n = struct.unpack("<I", d[8:12])[0]
    hdr = d[:16]; out = []
    for i in range(n):
        e = d[16 + i * 0x50:16 + (i + 1) * 0x50]
        name = e[:0x40].split(b"\0")[0].decode("cp932")
        fl, st, off, size = struct.unpack("<4I", e[0x40:])
        out.append(dict(name=name, flags=fl, stored=st, offset=off, size=size, raw=e))
    return hdr, out

def read_file(f, e):
    f.seek(e["offset"]); b = f.read(e["stored"])
    if e["stored"] != e["size"]:
        b = zlib.decompress(b)
    assert len(b) == e["size"], (e["name"], len(b), e["size"])
    return b

def main():
    cmd = sys.argv[1]; _, ents = read_index()
    if cmd == "list":
        for e in ents: print(f'{e["flags"]} {e["offset"]:10x} {e["stored"]:10d} {e["size"]:10d} {e["name"]}')
        return
    out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(ROOT, "work/ipk")
    flt = sys.argv[3].lower() if len(sys.argv) > 3 else ""
    with open(IPK, "rb") as f:
        for e in ents:
            if flt not in e["name"].lower(): continue
            p = os.path.join(out, *e["name"].split("\\")); os.makedirs(os.path.dirname(p), exist_ok=True)
            open(p, "wb").write(read_file(f, e))

if __name__ == "__main__":
    main()
