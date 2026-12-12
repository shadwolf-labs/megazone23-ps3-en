"""Overwrite files of a PS3 disc image in place (same size, same sectors: no file-system change).
replace(iso_path, {"PS3_GAME/USRDIR/DATA_P/DATA.IPK": local_file_or_bytes, ...})"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from iso_extract import files

def replace(iso, items):
    with open(iso, "r+b") as f:
        table = files(f)
        for path, src in items.items():
            ext = table[path]; total = sum(s for _, s in ext)
            data = src if isinstance(src, (bytes, bytearray)) else None
            size = len(data) if data is not None else os.path.getsize(src)
            assert size == total, f"{path}: {size:,} bytes, must be {total:,}"
            inp = open(src, "rb") if data is None else None
            done = 0
            for lba, sz in ext:
                f.seek(lba * 2048); left = sz
                while left:
                    n = min(left, 1 << 24)
                    b = data[done:done + n] if data is not None else inp.read(n)
                    f.write(b); left -= n; done += n
            if inp: inp.close()
