"""One screenshot of a run that is going. usage: python -X utf8 tools/peek.py RUN LABEL [KEY ...]"""
import os, sys, types
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import run as R
g = R.Game.__new__(R.Game); g.out = os.path.join(R.ROOT, "captures", sys.argv[1]); g.h = None
g.p = types.SimpleNamespace(pid=int(open(os.path.join(g.out, "pid.txt")).read())); g.window(20); print(g.shot(sys.argv[2]), g.fps())
for kk in sys.argv[3:]: g.key(kk, 0.6)      # optional keys first
