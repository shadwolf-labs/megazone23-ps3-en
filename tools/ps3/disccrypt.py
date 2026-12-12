"""PS3 disc sector encryption (AES-128-CBC per 2048-byte sector, IV = sector number, big-endian, in the last
4 bytes). Only the sectors inside the disc's encrypted regions (region table in sector 0) are touched.
  python -X utf8 tools/ps3/disccrypt.py hash IMAGE.iso KEYHEX      -> checksums of the ENCRYPTED form (Redump check)
  python -X utf8 tools/ps3/disccrypt.py encrypt|decrypt IN OUT KEYHEX
KEYHEX = the Redump "Disc Key" (32 hex digits)."""
import hashlib, os, struct, sys, zlib
sys.path.insert(0, os.path.dirname(__file__))
from iso_extract import regions
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

def crypt_chunk(key, first_sector, data, enc):
    out = bytearray(len(data))
    for i in range(0, len(data), 2048):
        iv = bytes(12) + struct.pack(">I", first_sector + i // 2048)
        c = Cipher(algorithms.AES(key), modes.CBC(iv))
        x = c.encryptor() if enc else c.decryptor()
        out[i:i + 2048] = x.update(data[i:i + 2048]) + x.finalize()
    return bytes(out)

def stream(path, key, enc):
    """Yield the image's bytes in chunks, with encrypted regions (en|de)crypted."""
    CH = 4096  # sectors a chunk
    with open(path, "rb") as f:
        rg = regions(f); total = os.path.getsize(path) // 2048; s = 0; f.seek(0)
        while s < total:
            n = min(CH, total - s)
            for a, b in rg:  # don't let a chunk straddle a region edge
                if s < a < s + n: n = a - s
                if s < b < s + n: n = b - s
            d = f.read(n * 2048)
            if any(a <= s < b for a, b in rg): d = crypt_chunk(key, s, d, enc)
            yield d; s += n

def main():
    cmd = sys.argv[1]
    if cmd == "hash":
        key = bytes.fromhex(sys.argv[3]); m, h, c = hashlib.md5(), hashlib.sha1(), 0
        for d in stream(sys.argv[2], key, True): m.update(d); h.update(d); c = zlib.crc32(d, c)
        print(f"CRC32 {c:08x}\nMD5 {m.hexdigest()}\nSHA-1 {h.hexdigest()}")
    else:
        key = bytes.fromhex(sys.argv[4])
        with open(sys.argv[3], "wb") as o:
            for d in stream(sys.argv[2], key, cmd == "encrypt"): o.write(d)

if __name__ == "__main__":
    main()
