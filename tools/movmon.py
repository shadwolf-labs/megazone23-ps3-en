"""Watch the game's movie player from outside (reads the emulator's memory) and take screenshots
or press buttons at chosen movie times, in order. Presses START/Cross by itself until the first movie.
usage: python -X utf8 tools/movmon.py RUN DISC [--max S] MOVIE@TIME=shot[:label] MOVIE@TIME=key:NAME MOVIE@TIME=skip ...
Log: captures/RUN/log.txt (movie, time, player state, frames per second)."""
import ctypes, os, struct, sys, time
from ctypes import wintypes as W
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import run as R
BASE = 0x300000000                       # where RPCS3 places the console's memory
k = ctypes.WinDLL("kernel32", use_last_error=True)
k.OpenProcess.restype = W.HANDLE
k.ReadProcessMemory.argtypes = [W.HANDLE, ctypes.c_uint64, ctypes.c_void_p, ctypes.c_size_t, ctypes.c_void_p]


class Mem:
    def __init__(self, pid): self.h = k.OpenProcess(0x0438, False, pid)
    def read(self, va, n):
        b = ctypes.create_string_buffer(n)
        return b.raw if k.ReadProcessMemory(self.h, BASE + va, b, n, None) else None
    def poke(self, va, b):                              # test only: private emulator copy
        k.WriteProcessMemory.argtypes = [W.HANDLE, ctypes.c_uint64, ctypes.c_char_p, ctypes.c_size_t, ctypes.c_void_p]
        return k.WriteProcessMemory(self.h, BASE + va, b, len(b), None)
    def u32(self, va):
        b = self.read(va, 4); return struct.unpack(">I", b)[0] if b else None
    def player(self):
        """(name, time s, state, player address) or None"""
        p = self.u32(0x101F9C80)
        if not p: return None
        b = self.read(p, 0x890)
        if not b: return None
        cap = struct.unpack(">I", b[0x18:0x1C])[0]
        nm = b[4:20] if cap < 16 else (self.read(struct.unpack(">I", b[4:8])[0], 24) or b"")
        nm = nm.split(b"\0")[0].decode("latin1")
        return nm, struct.unpack(">q", b[0x658:0x660])[0] / 1e6, struct.unpack(">I", b[0x538:0x53C])[0], p


def main():
    a = sys.argv[1:]; run, disc = a[0], a[1]; mx = float(a[a.index("--max") + 1]) if "--max" in a else 420
    steps = []                                          # in order: (movie, time, action, argument)
    for x in a[2:]:
        if "@" in x: n, r = x.split("@"); t, act = r.split("="); act, _, arg = act.partition(":"); steps.append((n, float(t), act, arg))
    g = R.Game(disc, run); log = open(os.path.join(g.out, "log.txt"), "w"); t0 = time.time()
    def say(*x): s = "%6.1f " % (time.time() - t0) + " ".join(map(str, x)); print(s, flush=True); log.write(s + "\n"); log.flush()
    try:
        g.window(); say("window"); m = Mem(g.p.pid); last = (None, 0); lastp = time.time(); lt = 0; n = 0; plays = 0
        lp = lc = time.time(); lm = None; hist = {}
        while time.time() - t0 < mx and steps:
            now = time.time(); p = m.player()
            if now - lp > 0.15: say("monitor itself paused %.2f s" % (now - lp))
            lp = now
            if p and p[0][:2] == "mv":                  # movie clock against real time
                if lm and lm[0] == p[0] and p[1] > lm[1]:
                    if p[1] - lm[1] > 0.12 or now - lc > 0.25: say("clock step %.3f s after %.3f s, state %d, at %.3f" % (p[1] - lm[1], now - lc, p[2], p[1]))
                if not lm or lm[:2] != p[:2]: lm = p; lc = now
                hist[p[2]] = hist.get(p[2], 0) + 1
            nm = p[0].lower()[:4] if p and p[2] in (6, 7) else None
            if nm and nm[:2] == "mv":
                if nm != last[0] or p[1] < last[1] - 0.2: plays += 1; say("== play", plays, nm, "from %.2f" % p[1], "skip buttons %04x" % (m.u32(p[3] + 0x550) & 0xFFFF), g.fps()[:10])
                last = (nm, p[1]); s = steps[0]
                if nm == s[0] and s[1] <= p[1] < s[1] + 1.2:
                    steps.pop(0)
                    if s[2] == "key": g.key(s[3], 0.25)
                    elif s[2] == "skip": m.poke(p[3] + 0x550, b"\1")      # the game's own "skip this movie" request
                    else: g.shot(s[3] or f"{plays:02d}_{nm}_{s[1]:05.2f}")
                    say(s, "at %.3f" % p[1], "after", m.player()[:3], g.fps()[:10])
            elif not (p and p[0].lower()[:2] == "mv" and p[2] < 11) and time.time() - lastp > 2.5 and plays == 0:
                g.key(("start", "cross")[n % 2], 0.4); lastp = time.time(); n += 1
            if time.time() - lt > 30: say("state", nm, g.fps()[:10], "presses", n, "steps left", len(steps)); lt = time.time()
            time.sleep(0.01)
        say("finished, steps left:", steps)
    finally: g.stop()

if __name__ == "__main__": main()
