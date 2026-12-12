"""Read / change a PS3 PARAM.SFO (game-independent). Values are changed in place: same file size, each new value
must fit the entry's reserved length (max_len).
  python -X utf8 -I tools/ps3/sfo.py PARAM.SFO                  list the entries"""
import struct, sys


def entries(d):
    assert d[:4] == b"\0PSF"
    kt, dt, n = struct.unpack("<III", d[8:20])
    out = []
    for i in range(n):
        ko, fmt, ln, mx, do = struct.unpack("<HHIII", d[20 + 16 * i:36 + 16 * i])
        key = d[kt + ko:d.index(b"\0", kt + ko)].decode()
        out.append(dict(i=i, key=key, fmt=fmt, len=ln, max=mx, off=dt + do))
    return out


def get(d, key):
    e = next(e for e in entries(d) if e["key"] == key)
    v = d[e["off"]:e["off"] + e["len"]]
    return v.rstrip(b"\0").decode("utf8") if e["fmt"] == 0x204 else struct.unpack("<I", v)[0]


def set_text(d, key, text):
    """-> new bytes with UTF-8 string entry KEY = text."""
    d = bytearray(d); e = next(e for e in entries(d) if e["key"] == key)
    assert e["fmt"] == 0x204, key
    b = text.encode("utf8") + b"\0"
    assert len(b) <= e["max"], f"{key}: {len(b)} bytes, room for {e['max']}"
    d[e["off"]:e["off"] + e["max"]] = b + bytes(e["max"] - len(b))
    struct.pack_into("<I", d, 20 + 16 * e["i"] + 4, len(b))
    return bytes(d)


if __name__ == "__main__":
    d = open(sys.argv[1], "rb").read()
    for e in entries(d):
        print(e["key"], hex(e["fmt"]), e["len"], e["max"], repr(get(d, e["key"])))
