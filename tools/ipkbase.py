"""Make the baseline archive work/base/DATA.IPK + DATA.IPH: every zlib entry recompressed at level 9 when that is
smaller (saves ~1.3 % = ~14 MB). Builds then start from this baseline, so the translated archive still fits the
original's place on the disc (no file-system changes). Run once (a few minutes, all CPU cores)."""
import os, struct, sys, zlib
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(__file__))
import ipk
ROOT = ipk.ROOT; OUT = os.path.join(ROOT, "work", "base")

def job(e):
    with open(ipk.IPK, "rb") as f:
        f.seek(e["offset"]); blob = f.read(e["stored"])
    if e["flags"] == 3 and e["stored"] != e["size"]:
        z = zlib.compress(zlib.decompress(blob), 9)
        if len(z) < len(blob): blob = z
    return blob

def main():
    os.makedirs(OUT, exist_ok=True)
    hdr, ents = ipk.read_index(); idx = bytearray(hdr); pos = 0
    with Pool() as pool, open(os.path.join(OUT, "DATA.IPK"), "wb") as dst:
        for e, blob in zip(ents, pool.imap(job, ents, chunksize=8)):
            pad = (-pos) % 16; dst.write(bytes(pad)); pos += pad
            dst.write(blob)
            idx += e["raw"][:0x40] + struct.pack("<4I", e["flags"], len(blob), pos, e["size"])
            pos += len(blob)
    struct.pack_into("<I", idx, 12, pos)
    open(os.path.join(OUT, "DATA.IPH"), "wb").write(idx)
    print(f"baseline DATA.IPK {pos:,} bytes (original {os.path.getsize(ipk.IPK):,})")

if __name__ == "__main__":
    main()
