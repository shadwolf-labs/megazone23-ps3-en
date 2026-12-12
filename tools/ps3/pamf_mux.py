"""Rebuild a PS3 PAMF movie with a new H.264 video stream, keeping the original audio packets.
Game-independent (checked on Megazone 23 movies, PAMF0041, H.264 I/P only + LPCM).

Layout of the originals (all packs exactly 2048 bytes, pack header with constant mux rate):
- each GOP starts a new pack: [pack hdr][0xBB system header][0xBF GOP index][0xE0 PES with PTS+DTS+ext]
  GOP index = 01 E0, u16 x4 "pack count from the GOP start to the end of the 1st..4th reference picture",
  4 zero bytes, u16 len (= 2 + 4n), u16 n (pictures in GOP), n x u32 (0x800000 | picture size in bytes,
  measured from its access unit delimiter).
- then packs of one 0xE0 PES (no timestamps, except: the PES in which frame 16, 32, ... of the GOP starts
  gets PTS+DTS of that frame - a timestamp at least every ~0.5 s; frames are 3003 ticks apart, PTS = DTS+6006) or one audio PES (copied as they were); the last video pack of a
  GOP is completed with a 0xBE padding PES.
The new video must have the same number of frames and the same GOP starts (same timestamps per GOP).

  python -X utf8 -I tools/ps3/pamf_mux.py ORIG.pam NEW.h264 OUT.pam   (OUT padded to the size of ORIG)
  python -X utf8 -I tools/ps3/pamf_mux.py --selftest ORIG.pam         (remux ORIG's own video, compare)"""
import bisect, re, struct, sys

PACK = 2048
FRAME = 3003      # 29.97 fps in 90 kHz ticks


def scr_of(b):
    return (((b[0] >> 3) & 7) << 30 | (b[0] & 3) << 28 | b[1] << 20 | (b[2] >> 3) << 15 | (b[2] & 3) << 13
            | b[3] << 5 | b[4] >> 3)


def scr_bytes(v, ext=0):
    return bytes([0x44 | ((v >> 30) & 7) << 3 | (v >> 28) & 3, (v >> 20) & 0xFF,
                  ((v >> 15) & 0x1F) << 3 | 4 | (v >> 13) & 3, (v >> 5) & 0xFF, (v & 0x1F) << 3 | 4 | (ext >> 7) & 3,
                  (ext & 0x7F) << 1 | 1])


def full_scr(p):
    b = p[4:10]; return scr_of(b) * 300 + ((b[4] & 3) << 7 | b[5] >> 1)


def ts_of(b):
    return ((b[0] >> 1) & 7) << 30 | b[1] << 22 | (b[2] >> 1) << 15 | b[3] << 7 | b[4] >> 1


def ts_bytes(v, prefix):
    return bytes([prefix << 4 | ((v >> 30) & 7) << 1 | 1, (v >> 22) & 0xFF, ((v >> 15) & 0x7F) << 1 | 1,
                  (v >> 7) & 0xFF, (v & 0x7F) << 1 | 1])


def parse(path):
    """-> dict(header, packs=[(sids, bytes)], es, gops=[dict(es_off, pts, dts, ext, sysh)], audio=[...])"""
    d = open(path, "rb").read()
    hdr = d[:PACK]; size = struct.unpack(">I", d[12:16])[0]
    packs, es, gops, audio, scr0 = [], bytearray(), [], [], None
    for k in range(size):
        p = d[PACK * (k + 1):PACK * (k + 2)]
        assert p[:4] == b"\0\0\1\xba", (path, k)
        if scr0 is None: scr0 = scr_of(p[4:10]); scr0_full = full_scr(p); pack_tail = p[10:14]
        j = 14 + (p[13] & 7); sids = []
        while j < PACK and p[j:j + 3] == b"\0\0\1":
            sid = p[j + 3]; ln = struct.unpack(">H", p[j + 4:j + 6])[0]; sids.append(sid)
            if sid == 0xBB: sysh = p[j:j + 6 + ln]
            if sid == 0xE0:
                hl = p[j + 8]
                if p[j + 7] & 0xC0 == 0xC0 and 0xBF in sids:
                    gops.append(dict(es_off=len(es), pts=ts_of(p[j + 9:j + 14]), dts=ts_of(p[j + 14:j + 19]),
                                     hdrdata=p[j + 6:j + 9 + hl], sysh=sysh))
                es += p[j + 9 + hl:j + 6 + ln]
            if sid == 0xBD:
                audio.append(dict(pack=p, es_pos=len(es), pts=ts_of(p[j + 9:j + 14]) if p[j + 7] & 0x80 else None))
            j += 6 + ln
        packs.append((tuple(sids), p))
    return dict(data=d, header=hdr, size=size, packs=packs, es=bytes(es), gops=gops, audio=audio, scr0=scr0,
                scr0_full=scr0_full, pack_tail=pack_tail)


def access_units(es):
    """Split an Annex-B stream at access unit delimiters -> [(start, end, primary_pic_type)]."""
    starts = []
    for m in re.finditer(b"\x00\x00\x01\x09", es):
        s = m.start()
        if s > 0 and es[s - 1] == 0: s -= 1        # 4-byte start code
        starts.append((s, es[m.start() + 4] >> 5))
    assert starts and starts[0][0] == 0, "stream must start with an access unit delimiter"
    return [(s, (starts[i + 1][0] if i + 1 < len(starts) else len(es)), t) for i, (s, t) in enumerate(starts)]


def gop_index(sizes, is_ref, ref_end_packs):
    n = len(sizes); refs = (list(ref_end_packs) + [0, 0, 0, 0])[:4]
    body = b"\x01\xe0" + b"".join(struct.pack(">H", r) for r in refs) + b"\0\0\0\0"
    body += struct.pack(">HH", 2 + 4 * n, n) + b"".join(struct.pack(">I", 0x800000 | s) for s in sizes)
    return body


def mux(orig, new_es):
    """orig = parse(ORIG); new_es = Annex-B video with the same frame count and I frames at the GOP starts."""
    old_aus = access_units(orig["es"]); new_aus = access_units(new_es)
    assert len(old_aus) == len(new_aus), f"frame count differs: {len(old_aus)} vs {len(new_aus)}"
    gop_first = [next(i for i, a in enumerate(old_aus) if a[0] == g["es_off"]) for g in orig["gops"]]
    for gi, i in enumerate(gop_first):
        assert new_aus[i][2] == 0, f"new video: frame {i} (GOP {gi} start) is not an I frame"
    # audio placement: each audio pack followed a certain byte of the old video; put it after the byte at the
    # same relative place (same frame, same fraction of the frame) of the new video
    old_starts = [a[0] for a in old_aus]
    import bisect
    for a in orig["audio"]:
        f = max(0, bisect.bisect_left(old_starts, a["es_pos"]) - 1)
        os_, oe = old_aus[f][0], old_aus[f][1]; ns, ne = new_aus[f][0], new_aus[f][1]
        a["thr"] = ns + (a["es_pos"] - os_) * (ne - ns) / max(1, oe - os_)

    out = []                       # (kind, payload bytes without pack header)
    ai = 0; audio = orig["audio"]
    bounds = gop_first + [len(new_aus)]
    for gi in range(len(orig["gops"])):
        g = orig["gops"][gi]; f0, f1 = bounds[gi], bounds[gi + 1]
        aus = new_aus[f0:f1]; data = new_es[aus[0][0]:aus[-1][1]]
        sizes = [b - a for a, b, _ in aus]
        is_ref = [True] * len(aus)  # I/P only (checked: no B frames in these streams)
        # cut video into packs; remember for each frame end which pack (counted from GOP start, incl. audio)
        first_hdr = g["hdrdata"]                    # flags, hl, PTS, DTS, extension (copied)
        index_len = 6 + len(gop_index(sizes, is_ref, [0, 0, 0, 0]))
        sysh = g["sysh"]
        pos = 0; packs_g = []; first = True; frame_at = []
        while pos < len(data):
            # audio packs that came before this much video in the original
            while ai < len(audio) and audio[ai]["thr"] <= aus[0][0] + pos and not first:
                packs_g.append(("A", audio[ai])); ai += 1
            room = PACK - 14 - (len(sysh) + index_len if first else 0) - 6 - len(first_hdr if first else b"\x81\x00\x00")
            hdrdata = first_hdr if first else b"\x81\x00\x00"
            if not first:     # a frame 16, 32, ... starting in this packet gets a timestamp
                room0 = PACK - 14 - 6 - 13
                mid = [i for i in range(16, len(aus), 16) if pos <= aus[i][0] - aus[0][0] < pos + room0]
                if mid:
                    dts = g["dts"] + mid[0] * FRAME
                    hdrdata = b"\x81\xc0\x0a" + ts_bytes(dts + (g["pts"] - g["dts"]), 3) + ts_bytes(dts, 1)
                    room = PACK - 14 - 6 - len(hdrdata)
            chunk = data[pos:pos + room]
            if 0 < room - len(chunk) < 6 and len(chunk) > 6:   # a 1..5 byte gap can't hold a padding packet:
                chunk = chunk[:-6]                            # leave the last 6 bytes for the next packet
            pes = b"\0\0\1\xe0" + struct.pack(">H", len(hdrdata) + len(chunk)) + hdrdata + chunk
            packs_g.append(("V", pes, first, pos, pos + len(chunk)))
            pos += len(chunk); first = False
        while ai < len(audio) and audio[ai]["thr"] <= aus[0][0] + pos:
            packs_g.append(("A", audio[ai])); ai += 1
        # reference picture end positions (index of the pack holding its last byte, from the GOP's first pack = 0)
        ends = []; acc = 0
        for s in sizes[:4]:
            acc += s; n = 0
            for k, p in enumerate(packs_g):
                if p[0] == "V" and p[3] < acc <= p[4]: n = k; break
            ends.append(n)
        idx = gop_index(sizes, is_ref, ends)
        for k, p in enumerate(packs_g):
            if p[0] == "A": out.append(("A", p[1]["pack"])); continue
            body = (sysh + b"\0\0\1\xbf" + struct.pack(">H", len(idx)) + idx if p[2] else b"") + p[1]
            out.append(("V", body))
    while ai < len(audio): out.append(("A", audio[ai]["pack"])); ai += 1
    # assemble packs. SCR (27 MHz): an audio pack keeps its original SCR (it may have to move later if the
    # new video needs more packs before it); a video pack is the previous pack's SCR + one pack at the mux rate
    rate = orig["pack_tail"][0] << 14 | orig["pack_tail"][1] << 6 | orig["pack_tail"][2] >> 2   # 50 bytes/s
    step = PACK * 27000000 // (rate * 50)
    # video buffer model: frame i leaves the buffer at its DTS
    dts27 = []
    for gi, g in enumerate(orig["gops"]):
        dts27 += [(g["dts"] + i * FRAME) * 300 for i in range(bounds[gi + 1] - bounds[gi])]
    ends = [e for _, e, _ in new_aus]
    bmax = orig.get("bmax") or video_buffer_peak(orig)
    res = bytearray(orig["header"]); cur = None; sent = 0; late = []
    for k, (kind, body) in enumerate(out):
        if kind == "A":
            a = full_scr(body); cur = a if cur is None or a > cur + step else cur + step
            p = bytearray(body); p[4:10] = scr_bytes(cur // 300, cur % 300); res += p; continue
        n = _video_bytes(body)
        cur = orig["scr0_full"] if cur is None else cur + step
        # wait until enough frames have been decoded for this pack to fit in the buffer
        i = bisect.bisect_right(dts27, cur)
        while sent + n - (ends[i - 1] if i else 0) > bmax:
            cur = dts27[i]; i += 1
        sent += n
        # this pack must arrive before the frame it completes is decoded
        f = bisect.bisect_left(ends, sent)
        if f < len(dts27) and cur > dts27[f]: late.append((k, f, (cur - dts27[f]) / 27e6))
        v, ext = cur // 300, cur % 300
        p = b"\0\0\1\xba" + scr_bytes(v, ext) + orig["pack_tail"] + body
        if len(p) < PACK:
            pad = PACK - len(p)
            if pad < 6: raise ValueError("padding < 6")
            p += b"\0\0\1\xbe" + struct.pack(">H", pad - 6) + b"\xff" * (pad - 6)
        assert len(p) == PACK; res += p
    if late: raise ValueError(f"{len(late)} video packs would arrive after their decode time, first {late[0]}")
    npacks = len(out)
    res[12:16] = struct.pack(">I", npacks)
    return bytes(res), npacks


def _video_bytes(body):
    n = 0; j = 0
    while j < len(body) and body[j:j + 3] == b"\0\0\1":
        ln = struct.unpack(">H", body[j + 4:j + 6])[0]
        if body[j + 3] == 0xE0: n += ln - 3 - body[j + 8]
        j += 6 + ln
    return n


def video_buffer_peak(orig):
    """Largest amount of video waiting in the decoder buffer in the original (bytes)."""
    aus = access_units(orig["es"]); ends = [e for _, e, _ in aus]
    gf = [next(i for i, a in enumerate(aus) if a[0] == g["es_off"]) for g in orig["gops"]] + [len(aus)]
    dts = []
    for gi, g in enumerate(orig["gops"]): dts += [(g["dts"] + i * FRAME) * 300 for i in range(gf[gi + 1] - gf[gi])]
    sent = 0; peak = 0
    for _, p in orig["packs"]:
        n = _video_bytes(p[14 + (p[13] & 7):])
        if n:
            i = bisect.bisect_right(dts, full_scr(p)); sent += n; peak = max(peak, sent - (ends[i - 1] if i else 0))
    return peak


def _frame_of(aus, pos, f0):
    base = aus[0][0]
    for i, (a, b, _) in enumerate(aus):
        if a - base <= pos < b - base: return i
    return len(aus) - 1


def build(orig_path, es_path, out_path):
    o = parse(orig_path); new = open(es_path, "rb").read()
    data, n = mux(o, new)
    full = len(o["data"])
    if len(data) > full: raise ValueError(f"new movie too big by {len(data) - full} bytes: lower the bitrate")
    open(out_path, "wb").write(data + b"\0" * (full - len(data)))
    return n, o["size"]


def selftest(path):
    o = parse(path); data, n = mux(o, o["es"]); r = parse_bytes(data)
    print(f"packs: original {o['size']}, remux {n}")
    ok = 0
    for a, b in zip(o["packs"], r):
        pass
    # compare GOP index packets
    gi_o = [p for s, p in o["packs"] if 0xBF in s]; gi_n = [p for p in r if b"\0\0\1\xbf" in p[:64]]
    same = sum(_bf(a) == _bf(b) for a, b in zip(gi_o, gi_n)); print(f"GOP index packets identical: {same}/{len(gi_o)}")
    for a, b in zip(gi_o, gi_n):
        if _bf(a) != _bf(b): print("  orig", _bf(a)[:12].hex(), " new", _bf(b)[:12].hex()); break
    print("video ES identical:", parse_bytes_es(data) == o["es"])
    same = sum(a[1] == b for a, b in zip(o["packs"], r)); print(f"packs byte-identical: {same}/{o['size']}")
    print("whole file identical:", data == o["data"][:len(data)])


def _bf(p):
    i = p.index(b"\0\0\1\xbf"); ln = struct.unpack(">H", p[i + 4:i + 6])[0]; return p[i + 6:i + 6 + ln]


def parse_bytes(data):
    n = struct.unpack(">I", data[12:16])[0]; return [data[PACK * (k + 1):PACK * (k + 2)] for k in range(n)]


def parse_bytes_es(data):
    es = bytearray()
    for p in parse_bytes(data):
        j = 14 + (p[13] & 7)
        while j < PACK and p[j:j + 3] == b"\0\0\1":
            sid = p[j + 3]; ln = struct.unpack(">H", p[j + 4:j + 6])[0]
            if sid == 0xE0: hl = p[j + 8]; es += p[j + 9 + hl:j + 6 + ln]
            j += 6 + ln
    return bytes(es)


if __name__ == "__main__":
    if sys.argv[1] == "--selftest": selftest(sys.argv[2])
    else: print("packs new/original:", build(*sys.argv[1:4]))
