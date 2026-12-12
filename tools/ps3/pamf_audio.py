"""Extract the LPCM audio of a PS3 PAMF movie (.pam) to a WAV file.
PAMF = 2048-byte header + MPEG-2 program stream; audio in private stream 1 (0xBD), sub-stream 0x40 = LPCM:
4-byte private header, then 16-bit big-endian stereo PCM, 48 kHz (checked on Megazone 23 MV08: length matches).
  python -X utf8 -I tools/ps3/pamf_audio.py MOVIE.pam OUT.wav"""
import struct, sys, wave

def lpcm(path):
    d = open(path, "rb").read(); out = bytearray(); i = 0x800
    while i < len(d) - 6:
        if d[i:i + 3] != b"\0\0\1": i += 1; continue
        sid = d[i + 3]
        if sid == 0xBA: i += 14 + (d[i + 13] & 7); continue
        if sid == 0xB9: break
        ln = struct.unpack(">H", d[i + 4:i + 6])[0]
        if sid == 0xBD:
            hl = d[i + 8]; p = d[i + 9 + hl:i + 6 + ln]
            if p[0] == 0x40: out += p[4:]
        i += 6 + ln
    return bytes(out)

def to_wav(path, out):
    be = lpcm(path); n = len(be) // 2 * 2
    le = bytearray(n); le[0::2] = be[1:n:2]; le[1::2] = be[0:n:2]
    with wave.open(out, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(48000); w.writeframes(bytes(le))
    return n / 4 / 48000

if __name__ == "__main__":
    print(f"{to_wav(sys.argv[1], sys.argv[2]):.2f} s")
