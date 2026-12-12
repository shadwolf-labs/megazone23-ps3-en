"""Write a new DATA.IPH + DATA.IPK with some files replaced.
Unchanged files keep their stored (compressed) bytes; replaced files are zlib-compressed (level 9) when that is
smaller, else stored. Offsets aligned to 16 as in the original. IPH header +0xC = IPK file size."""
import os, shutil, struct, sys, zlib
sys.path.insert(0, os.path.dirname(__file__))
import ipk

BASE = os.path.join(ipk.ROOT, "work", "base")

def pack(replacements, out_iph, out_ipk, pad_to=None):
    """replacements: {archive name (backslashes, case as in the index): bytes}.
    Starts from the level-9 baseline (tools/ipkbase.py). pad_to: pad the IPK with zeros to this size (the
    original's, so it keeps its place on the disc); the header then holds the padded size, like the original."""
    hdr, ents = ipk.read_index(os.path.join(BASE, "DATA.IPH"))
    rep = {k.lower(): v for k, v in replacements.items()}
    names = {e["name"].lower() for e in ents}
    missing = [k for k in rep if k not in names]
    assert not missing, f"not in the archive: {missing}"
    idx = bytearray(hdr); pos = 0
    with open(os.path.join(BASE, "DATA.IPK"), "rb") as src, open(out_ipk, "wb") as dst:
        for e in ents:
            data = rep.get(e["name"].lower())
            if data is None:
                src.seek(e["offset"]); blob = src.read(e["stored"]); size = e["size"]; flags = e["flags"]
            else:
                size = len(data); z = zlib.compress(data, 9)
                blob, flags = (z, 3) if len(z) < size else (data, e["flags"] if e["flags"] != 3 else 0)
            pad = (-pos) % 16
            if pad: dst.write(bytes(pad)); pos += pad
            dst.write(blob)
            idx += e["raw"][:0x40] + struct.pack("<4I", flags, len(blob), pos, size)
            pos += len(blob)
        if pad_to:
            assert pos <= pad_to, f"archive too big by {pos - pad_to:,} bytes"
            dst.write(bytes(pad_to - pos)); pos = pad_to
    struct.pack_into("<I", idx, 12, pos)
    open(out_iph, "wb").write(idx)
    return pos


def pack_inplace(replacements, out_iph, out_ipk):
    """Like pack(), but every unchanged file keeps its original bytes AT ITS ORIGINAL OFFSET (so a patch against
    the original disc stays small). Replaced files go back into their own slot when they fit; the others are
    placed in free space (leftover room in other slots); if that is not enough, unchanged files with the largest
    level-9 savings (work/base) are recompressed in place to make room. Same IPK size as the original."""
    hdr, ents = ipk.read_index(ipk.IPH)
    _, bents = ipk.read_index(os.path.join(BASE, "DATA.IPH"))
    total = os.path.getsize(ipk.IPK)
    rep = {k.lower(): v for k, v in replacements.items()}
    missing = [k for k in rep if k not in {e["name"].lower() for e in ents}]
    assert not missing, f"not in the archive: {missing}"
    order = sorted(range(len(ents)), key=lambda i: ents[i]["offset"])
    slot_end = {}
    for a, b in zip(order, order[1:] + [None]):
        slot_end[a] = ents[b]["offset"] if b is not None else total
    blobs, flags = {}, {}
    for i, e in enumerate(ents):
        data = rep.get(e["name"].lower())
        if data is not None:
            z = zlib.compress(data, 9)
            blobs[i], flags[i] = (z, 3) if len(z) < len(data) else (data, e["flags"] if e["flags"] != 3 else 0)
    place = {i: ents[i]["offset"] for i in range(len(ents))}
    used = {i: ents[i]["stored"] if i not in blobs else len(blobs[i]) for i in range(len(ents))}
    movers = [i for i in blobs if len(blobs[i]) > slot_end[i] - ents[i]["offset"]]
    recomp = {}
    def holes():
        h = []
        for i in range(len(ents)):
            if i in movers: start = ents[i]["offset"]
            else: start = ents[i]["offset"] + used[i]
            start = (start + 15) & ~15
            if slot_end[i] > start: h.append([start, slot_end[i]])
        return h
    cands = sorted((i for i in range(len(ents)) if i not in blobs and bents[i]["stored"] < ents[i]["stored"]),
                   key=lambda i: ents[i]["stored"] - bents[i]["stored"], reverse=True)
    while True:
        h = holes(); ok = True; spot = {}
        for i in sorted(movers, key=lambda i: -len(blobs[i])):
            n = len(blobs[i]); best = None
            for k, (s, t) in enumerate(h):
                if t - s >= n and (best is None or t - s < h[best][1] - h[best][0]): best = k
            if best is None: ok = False; break
            spot[i] = h[best][0]; h[best][0] = (h[best][0] + n + 15) & ~15
        if ok: break
        j = cands.pop(0)                                   # make room: recompress one unchanged file in place
        with open(os.path.join(BASE, "DATA.IPK"), "rb") as f:
            f.seek(bents[j]["offset"]); recomp[j] = f.read(bents[j]["stored"])
        used[j] = len(recomp[j])
    place.update(spot)
    shutil.copyfile(ipk.IPK, out_ipk)
    with open(out_ipk, "r+b") as dst:
        for i in range(len(ents)):                        # clear the unused rest of changed / moved slots
            if i in blobs or i in recomp:
                s = ents[i]["offset"] + (0 if i in movers else used[i])
                dst.seek(s); dst.write(bytes(slot_end[i] - s))
        for i, b in list(blobs.items()) + list(recomp.items()):
            dst.seek(place[i]); dst.write(b)
    idx = bytearray(hdr)
    for i, e in enumerate(ents):
        if i in blobs: fl, st = flags[i], len(blobs[i])
        elif i in recomp: fl, st = 3, len(recomp[i])
        else: fl, st = e["flags"], e["stored"]
        size = len(rep[e["name"].lower()]) if i in blobs else e["size"]
        idx += e["raw"][:0x40] + struct.pack("<4I", fl, st, place[i], size)
    struct.pack_into("<I", idx, 12, total)
    open(out_iph, "wb").write(idx)
    print(f"archive: {len(blobs)} replaced, {len(movers)} moved to free space, {len(recomp)} recompressed for room")
    return total
