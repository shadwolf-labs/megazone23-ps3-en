"""Scripted, invisible RPCS3 runs (hidden desktop "megazone_capture"; never takes focus).
usage: python -X utf8 tools/run.py RUNNAME GAME STEP [STEP ...]
  GAME  = a test folder (test_NAME) or an .iso
  steps: wait:S              wait S seconds
         key:K[:HOLD[:N]]    press key K (name below) for HOLD s (default 0.6; shorter presses are missed), N times (0.5 s apart)
         shot:LABEL          RPCS3 screenshot (F12) -> captures/RUNNAME/LABEL.png
         shots:LABEL:N:S     N screenshots S seconds apart
         keep                leave RPCS3 running at the end (pid in captures/RUNNAME/pid.txt)
Pad = RPCS3 default keyboard pad (Cross = OK in this game): Cross X, Circle C, Square Z, Triangle V, Start Enter, Select Space,
d-pad arrows, L1 Q, R1 E, L2 R, R2 T. Names: cross circle square triangle start select up down left right l1 r1 l2 r2."""
import ctypes, glob, os, shutil, sys, time
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools", "capture"))
from hidden_desktop import HiddenProcess, on_desktop
import winshot
u = ctypes.windll.user32
EXE = os.path.join(ROOT, "captures", "rpcs3", "rpcs3.exe")
SHOTS = os.path.join(ROOT, "captures", "rpcs3", "screenshots", "BLJM60037")
VK = dict(cross=0x58, circle=0x43, square=0x5A, triangle=0x56, start=0x0D, select=0x20, up=0x26, down=0x28,
          left=0x25, right=0x27, l1=0x51, r1=0x45, l2=0x52, r2=0x54, f12=0x7B)
EXTENDED = {0x25, 0x26, 0x27, 0x28}

def lparam(vk, up):
    sc = u.MapVirtualKeyW(vk, 0)
    lp = 1 | (sc << 16) | ((1 << 24) if vk in EXTENDED else 0)
    return lp | ((3 << 30) if up else 0)

def stop_ours():
    """Stop RPCS3 copies started by earlier runs (pids in captures/*/pid.txt); never touches other programs."""
    import subprocess
    for f in glob.glob(os.path.join(ROOT, "captures", "*", "pid.txt")):
        pid = open(f).read().strip()
        r = subprocess.run(["tasklist", "/FI", f"PID eq {pid}"], capture_output=True, text=True)
        if "rpcs3" in r.stdout.lower():
            subprocess.run(["taskkill", "/PID", pid, "/F"], capture_output=True)
        os.remove(f)

class Game:
    def __init__(self, game, run):
        stop_ours()
        self.out = os.path.join(ROOT, "captures", run); os.makedirs(self.out, exist_ok=True)
        self.p = HiddenProcess([EXE, "--no-gui", os.path.abspath(game)], cwd=os.path.dirname(EXE))
        open(os.path.join(self.out, "pid.txt"), "w").write(str(self.p.pid))
        self.h = None

    def window(self, timeout=600):
        t = time.time()
        while time.time() - t < timeout:
            for h, _, title, vis, _r in on_desktop(lambda: winshot.windows(self.p.pid)):
                if vis and title.startswith("FPS"): self.h = h; return h
            time.sleep(2)
        raise RuntimeError("no game window")

    def key(self, name, hold=0.6):
        vk = VK[name]; h = self.h or self.window()
        on_desktop(lambda: u.PostMessageW(h, 0x100, vk, lparam(vk, False)))
        time.sleep(hold)
        on_desktop(lambda: u.PostMessageW(h, 0x101, vk, lparam(vk, True)))

    def shot(self, label):
        before = set(glob.glob(os.path.join(SHOTS, "*.png")))
        self.key("f12", 0.05)
        for _ in range(50):
            time.sleep(0.2)
            new = set(glob.glob(os.path.join(SHOTS, "*.png"))) - before
            if new:
                time.sleep(0.3); dst = os.path.join(self.out, label + ".png")
                shutil.move(new.pop(), dst); return dst
        print("screenshot failed:", label)

    def fps(self):
        n = u.GetWindowTextLengthW(self.h); b = ctypes.create_unicode_buffer(n + 1)
        on_desktop(lambda: u.GetWindowTextW(self.h, b, n + 1)); return b.value

    def stop(self): self.p.kill()

def main():
    run, game, steps = sys.argv[1], sys.argv[2], sys.argv[3:]
    g = Game(game, run); g.window(); keep = False
    for s in steps:
        a = s.split(":")
        if a[0] == "wait": time.sleep(float(a[1]))
        elif a[0] == "key":
            hold = float(a[2]) if len(a) > 2 else 0.6; n = int(a[3]) if len(a) > 3 else 1
            for i in range(n): g.key(a[1], hold); time.sleep(0.5)
        elif a[0] == "shot": print(g.shot(a[1]))
        elif a[0] == "shots":
            for i in range(int(a[2])): print(g.shot(f"{a[1]}_{i:02d}")); time.sleep(float(a[3]))
        elif a[0] == "keep": keep = True
        print(time.strftime("%H:%M:%S"), s, flush=True)
    if not keep: g.stop()

if __name__ == "__main__":
    main()
