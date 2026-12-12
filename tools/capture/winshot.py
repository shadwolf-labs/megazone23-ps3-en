"""List the windows on the hidden desktop and save a screenshot of each visible one (PrintWindow).
usage: python -X utf8 tools/capture/winshot.py OUTDIR [PID]"""
import ctypes, ctypes.wintypes as wt, sys, os
sys.path.insert(0, os.path.dirname(__file__))
from hidden_desktop import on_desktop, desktop_handle
from PIL import Image
user32 = ctypes.windll.user32; gdi32 = ctypes.windll.gdi32
user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))  # real pixels, not scaled

def windows(pid=None):
    out = []
    @ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
    def cb(h, _):
        p = wt.DWORD(); user32.GetWindowThreadProcessId(h, ctypes.byref(p))
        if pid and p.value != pid: return True
        n = user32.GetWindowTextLengthW(h); b = ctypes.create_unicode_buffer(n + 1)
        user32.GetWindowTextW(h, b, n + 1)
        r = wt.RECT(); user32.GetWindowRect(h, ctypes.byref(r))
        out.append((h, p.value, b.value, bool(user32.IsWindowVisible(h)), (r.left, r.top, r.right, r.bottom)))
        return True
    user32.EnumDesktopWindows(desktop_handle(), cb, 0)
    return out

def shot(h, path):
    r = wt.RECT(); user32.GetWindowRect(h, ctypes.byref(r))
    w, ht = r.right - r.left, r.bottom - r.top
    if w <= 0 or ht <= 0: return False
    hdc = user32.GetWindowDC(h); mdc = gdi32.CreateCompatibleDC(hdc)
    bmp = gdi32.CreateCompatibleBitmap(hdc, w, ht); gdi32.SelectObject(mdc, bmp)
    user32.PrintWindow(h, mdc, 2)
    buf = ctypes.create_string_buffer(w * ht * 4)
    class BIH(ctypes.Structure):
        _fields_ = [("biSize", wt.DWORD), ("biWidth", wt.LONG), ("biHeight", wt.LONG), ("biPlanes", wt.WORD),
                    ("biBitCount", wt.WORD), ("biCompression", wt.DWORD), ("biSizeImage", wt.DWORD),
                    ("a", wt.LONG), ("b", wt.LONG), ("c", wt.DWORD), ("d", wt.DWORD)]
    bi = BIH(); bi.biSize = ctypes.sizeof(BIH); bi.biWidth = w; bi.biHeight = -ht; bi.biPlanes = 1; bi.biBitCount = 32
    gdi32.GetDIBits(mdc, bmp, 0, ht, buf, ctypes.byref(bi), 0)
    Image.frombuffer("RGBA", (w, ht), buf, "raw", "BGRA", 0, 1).convert("RGB").save(path)
    gdi32.DeleteObject(bmp); gdi32.DeleteDC(mdc); user32.ReleaseDC(h, hdc)
    return True

if __name__ == "__main__":
    out = sys.argv[1]; pid = int(sys.argv[2]) if len(sys.argv) > 2 else None
    os.makedirs(out, exist_ok=True)
    def go():
        for i, (h, p, t, vis, rect) in enumerate(windows(pid)):
            if not vis: continue
            path = os.path.join(out, f"win{i:02d}.png"); shot(h, path)
            print(hex(h), p, repr(t), rect, path)
    on_desktop(go)

def click(h, x, y):
    """Left click at client coordinates (x, y) of window h, by messages (no focus, no real mouse)."""
    lp = (y << 16) | (x & 0xFFFF)
    user32.PostMessageW(h, 0x0200, 0, lp)      # WM_MOUSEMOVE
    user32.PostMessageW(h, 0x0201, 1, lp)      # WM_LBUTTONDOWN
    user32.PostMessageW(h, 0x0202, 0, lp)      # WM_LBUTTONUP

def client_shot(h, path):
    """Screenshot of the client area only (so picture pixels = click coordinates)."""
    from PIL import Image
    shot(h, path)
    r = wt.RECT(); user32.GetWindowRect(h, ctypes.byref(r))
    p = wt.POINT(0, 0); user32.ClientToScreen(h, ctypes.byref(p))
    c = wt.RECT(); user32.GetClientRect(h, ctypes.byref(c))
    ox, oy = p.x - r.left, p.y - r.top
    Image.open(path).crop((ox, oy, ox + c.right, oy + c.bottom)).save(path)
