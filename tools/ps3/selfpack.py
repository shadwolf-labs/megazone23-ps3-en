"""Put a changed program (ELF) back into the container of the original SELF (EBOOT.BIN): same keys, same layout,
same size; only the changed bytes, segment sizes and checksums differ. Game-independent.
The PS3 application key is not stored here: it is looked up in the user's own RPCS3 (rpcs3.exe) by trying which
key opens the original file. pack(original SELF bytes, original ELF, new ELF, rpcs3.exe path) -> bytes"""
import hashlib, hmac, re, struct
from Cryptodome.Cipher import AES

SEC = ">QQIIIIIIII"     # offset, size, type, index, hashed, sha1 idx, encrypted, key idx, iv idx, compressed


def ctr(key, iv, data):
    return AES.new(key, AES.MODE_CTR, nonce=b"", initial_value=int.from_bytes(iv, "big")).encrypt(data)


def keyset(self_, exe):
    """(erk, riv, priv, pub, curve type?) of the key that opens this file."""
    r = open(exe, "rb").read(); mo = struct.unpack(">I", self_[12:16])[0]; mi = self_[mo + 0x20:mo + 0x60]
    s = [(m.start(), m.group().decode()) for m in re.finditer(rb"(?<![0-9A-Fa-f])[0-9A-Fa-f]{32,96}(?![0-9A-Fa-f])", r)]
    for i, (o, k) in enumerate(s):
        if len(k) != 64: continue
        for o2, v in s:
            if len(v) != 32: continue
            p = AES.new(bytes.fromhex(k), AES.MODE_CBC, bytes.fromhex(v)).decrypt(mi)
            if p[16:32] != bytes(16) or p[48:] != bytes(16): break      # wrong key (the iv only affects the first 16 bytes)
            # right iv: the metadata header then reads sensibly
            hd = struct.unpack(">QIIIIII", ctr(p[:16], p[32:48], self_[mo + 0x60:mo + 0x80]))
            if hd[0] < 0x10000 and 0 < hd[2] < 64 and 0 < hd[3] < 256:
                i = s.index((o2, v))
                rest = [x for q, x in s[i + 1:i + 4]]
                pub = next((x for x in rest if len(x) == 80), None); priv = next((x for x in rest if len(x) == 42), None)
                return bytes.fromhex(k), bytes.fromhex(v), p, pub, priv
    raise SystemExit("no key found")


class Self:
    def __init__(s, data, exe):
        s.d = bytearray(data); assert data[:4] == b"SCE\0"
        s.mo, s.hlen = struct.unpack(">I", data[12:16])[0], struct.unpack(">Q", data[16:24])[0]
        s.erk, s.riv, info, s.pub, s.priv = keyset(data, exe)
        s.key, s.iv = info[:16], info[32:48]
        s.h = s.mo + 0x60; s.meta = bytearray(ctr(s.key, s.iv, data[s.h:s.hlen]))
        s.siglen, s.u1, s.nsec, s.nkey, s.opt, s.u2, s.u3 = struct.unpack(">QIIIIII", s.meta[:32])
        s.secs = [list(struct.unpack(SEC, s.meta[32 + 48 * i:32 + 48 * i + 48])) for i in range(s.nsec)]
        s.ko = 32 + 48 * s.nsec
    def k(s, i): return bytes(s.meta[s.ko + 16 * i:s.ko + 16 * i + 16])
    def section(s, i):
        o, n, t, ix, hs, sh, en, kx, vx, cp = s.secs[i]; b = bytes(s.d[o:o + n])
        return ctr(s.k(kx), s.k(vx), b) if en == 3 else b
    def digest(s, i, plain):
        sh = s.secs[i][5]; hk = b"".join(s.k(sh + 2 + j) for j in range(4)); return hmac.new(hk, plain, hashlib.sha1).digest()
    def stored(s, i): sh = s.secs[i][5]; return (s.k(sh) + s.k(sh + 1))[:20]


def pack(orig, elf0, elf1, exe, log=print):
    """returns the new SELF; the header signature is NOT renewed (see sign())"""
    S = Self(orig, exe); d = S.d; assert len(elf0) == len(elf1)
    ph_e = struct.unpack(">Q", elf1[32:40])[0]; nph = struct.unpack(">H", elf1[56:58])[0]
    ext = struct.unpack(">9Q", orig[0x20:0x68]); elfh, phdr, secinfo, ctl, ctllen = ext[2], ext[3], ext[5], ext[7], ext[8]
    # plain copies of the ELF header and program headers
    assert d[elfh:elfh + 64] == elf0[:64] and d[phdr:phdr + 56 * nph] == elf0[ph_e:ph_e + 56 * nph]
    d[elfh:elfh + 64] = elf1[:64]; d[phdr:phdr + 56 * nph] = elf1[ph_e:ph_e + 56 * nph]
    for i in range(S.nsec):
        o, n, t, ix, hs, sh, en, kx, vx, cp = S.secs[i]; plain = S.section(i)
        if t == 1:                                         # section headers (not used by the console): keep as they are
            assert elf0[struct.unpack(">Q", elf0[40:48])[0]:] == elf1[struct.unpack(">Q", elf1[40:48])[0]:]; continue
        assert S.digest(i, plain) == S.stored(i), "section %d: checksum of the original does not match" % i
        if t == 2:                                         # program segment
            assert cp == 1, "compressed segment"           # 1 = not compressed
            off, fs = struct.unpack(">Q", elf1[ph_e + 56 * ix + 8:ph_e + 56 * ix + 16])[0], struct.unpack(">Q", elf1[ph_e + 56 * ix + 32:ph_e + 56 * ix + 40])[0]
            assert plain == elf0[off:off + n]; new = elf1[off:off + fs]
            si = secinfo + 32 * ix; so, sz = struct.unpack(">QQ", d[si:si + 16]); assert (so, sz) == (o, n)
            d[si + 8:si + 16] = struct.pack(">Q", fs)
        else:
            new = plain
        nxt = min([x[0] for x in S.secs if x[0] > o] + [len(d)]); assert o + len(new) <= nxt
        S.secs[i][1] = len(new); S.meta[32 + 48 * i:32 + 48 * i + 48] = struct.pack(SEC, *S.secs[i])
        h = S.digest(i, new); S.meta[S.ko + 16 * sh:S.ko + 16 * sh + 20] = h
        d[o:o + len(new)] = ctr(S.k(kx), S.k(vx), new) if en == 3 else new
        log("  section %d: type %d, segment %d, %d -> %d bytes%s" % (i, t, ix, n, len(new), "" if new != plain else " (same)"))
    # control info: checksum of the whole program (type 2, second 20 bytes)
    p = ctl
    while p < ctl + ctllen:
        ty, sz = struct.unpack(">II", d[p:p + 8])
        if ty == 2 and sz == 0x40:
            old = bytes(d[p + 0x24:p + 0x38]); log("  program checksum matches the original:", old == hashlib.sha1(elf0).digest())
            if old == hashlib.sha1(elf0).digest(): d[p + 0x24:p + 0x38] = hashlib.sha1(elf1).digest()
        p += sz
    d[S.h:S.hlen] = ctr(S.key, S.iv, bytes(S.meta)); S.d = d
    assert len(d) == len(orig); return S


if __name__ == "__main__":
    import os
    R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); E = os.path.join(R, "work", "eboot")
    o = open(os.path.join(E, "EBOOT.BIN"), "rb").read(); e = open(os.path.join(E, "EBOOT.elf"), "rb").read()
    S = pack(o, e, e, os.path.join(R, "captures", "rpcs3", "rpcs3.exe"))
    print("repacking the unchanged program gives the original file:", bytes(S.d) == o)
    print("signature length field", hex(S.siglen), "header end", hex(S.hlen), "sections", S.nsec, "keys", S.nkey, "opt", S.opt)
    sg = S.siglen; r = S.d[sg:sg + 21]; print("pub", S.pub and len(S.pub), "priv", S.priv and len(S.priv))
    print("after keys:", bytes(S.meta[S.ko + 16 * S.nkey:])[:0x60].hex())
