"""Check live-subtitle screenshots (captures/RUN/*mvNN_TT.TT.png + log.txt) against the untouched movie: which movie
frame is on screen, and is the subtitle the one that belongs to that frame, in the right place?
usage: python -X utf8 tools/subsync.py RUN"""
import glob, json, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import eboot_subs as E
ROOT = E.ROOT; PAMF = os.path.join(ROOT, "work", "disc", "PS3_GAME", "USRDIR", "DATA_P", "PAMF")
movies = json.load(open(os.path.join(ROOT, "script", "en", "movies.json"), encoding="utf8"))

def frames(nm, t, n=24):
    """n movie frames from the one at t - 0.1 s on, 1280x720 RGB (decoded from the start: exact numbering)."""
    f0 = max(0, int((t - 0.1) * 30000 / 1001)); W, H = 1280, 720
    p = subprocess.run(["ffmpeg", "-v", "error", "-f", "mpeg", "-skip_initial_bytes", "2048", "-i", os.path.join(PAMF, nm.upper() + ".PAM"),
                        "-vf", f"select=between(n\\,{f0}\\,{f0 + n - 1}),scale={W}:{H}:in_color_matrix=bt709:out_color_matrix=bt709", "-fps_mode", "passthrough",
                        "-frames:v", str(n), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True)
    a = np.frombuffer(p.stdout, np.uint8); return f0, a.reshape(-1, H, W, 3)

def check(f):
    nm, t = re.search(r"(mv\d\d)_(\d\d\.\d\d)", f).groups(); t = float(t)
    s = np.asarray(Image.open(f).convert("RGB")).astype(int); f0, fr = frames(nm, t)
    # compare where neither subtitles nor the emulator's pop-up can be
    reg = (slice(60, 250), slice(700, 1280)); err = [np.abs(s[reg] - x[reg].astype(int)).mean() for x in fr]
    k = int(np.argmin(err)); ft = (f0 + k) * 1001 / 30000
    lines = [l for l in movies.get(nm, []) if l[0] <= ft < l[1]]; msg = "no subtitle due"; q = None
    base = fr[k].astype(float)
    if lines:
        o = E.render(os.path.join(E.SUBS, nm + ".ass"), ft).astype(float); al = o[..., 3:] / 255
        want = base * (1 - al) + np.clip((o[..., :3] - 16) * 255 / 219, 0, 255) * al; m = o[..., 3] > 0; msg = "subtitle due"
    else: want = base; m = np.zeros((720, 1280), bool); m[560:] = True
    d = np.abs(s - want).mean(-1); d0 = np.abs(s - base).mean(-1)
    return "%-26s frame %4d = %6.3f s (match %.1f)  %-16s difference there: %5.1f with it, %5.1f without" % (
        os.path.basename(f), f0 + k, ft, err[k], msg, d[m].mean(), d0[m].mean())

if __name__ == "__main__":
    fs = sorted(glob.glob(os.path.join(ROOT, "captures", sys.argv[1], "*mv??_??.??.png")))
    with ThreadPoolExecutor(4) as ex:
        for r in ex.map(check, fs): print(r)
