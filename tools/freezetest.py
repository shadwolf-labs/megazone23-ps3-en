"""Hands-off movie run: lets the movies play, never presses anything after the first one starts, and reports every
time the movie clock stands still for more than 0.5 s, with two screenshots 1.5 s apart (is the picture frozen?).
usage: python -X utf8 tools/freezetest.py RUN DISC MOVIES [MAXSECONDS]     (stops after that many movies)"""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import run as R
from movmon import Mem
run, disc, want = sys.argv[1], sys.argv[2], int(sys.argv[3]); mx = float(sys.argv[4]) if len(sys.argv) > 4 else 300
g = R.Game(disc, run); log = open(os.path.join(g.out, "log.txt"), "w"); t0 = time.time()
def say(*x): s = "%6.1f " % (time.time() - t0) + " ".join(map(str, x)); log.write(s + "\n"); log.flush()
try:
    g.window(); m = Mem(g.p.pid); plays = 0; name = None; clk = -1; ch = time.time(); lastp = 0; n = 0; froz = 0; shot = 0
    while time.time() - t0 < mx:
        now = time.time(); p = m.player(); nm = p[0][:4].lower() if p else ""
        if nm[:2] != "mv":
            if plays == 0 and now - lastp > 2.5: g.key(("start", "cross")[n % 2], 0.4); n += 1; lastp = time.time()
        else:
            if p[2] >= 8 or (nm == name and p[1] == 0 and clk > 0.2 and p[2] != 7): pass      # movie closing
            elif nm != name or p[1] < clk - 0.2:
                if name: say("   ended, last clock %.2f" % clk)
                if plays == want: break
                plays += 1; name = nm; clk = p[1]; ch = now; shot = 0; say("play", plays, nm)
            elif p[1] != clk:
                if now - ch > 0.5 and clk > 0.05: froz += 1; say("   FROZEN %.1f s: clock %.2f -> %.2f" % (now - ch, clk, p[1]))
                clk = p[1]; ch = now; shot = 0
            elif p[2] < 8 and now - ch > 1.5 and clk > 0.05 and shot < 2:
                g.shot(f"freeze{plays}_{shot}"); shot += 1; say("   still standing at %.2f, state %d" % (clk, p[2])); time.sleep(1.2 if shot == 1 else 0)
        time.sleep(0.01)
    say("finished: %d movies, %d freezes ended" % (plays, froz))
finally: g.stop()
