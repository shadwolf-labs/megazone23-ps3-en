"""Very small PowerPC (PPU) assembler for patches: only the instructions we use. Game-independent.
a = Asm(address); a.li(3, 1); a.label("x"); a.bc("beq", "x"); a.bl(0x5553c); code = a.code()
Registers are plain numbers. Check results with capstone (tools/eboot_subs.py does)."""
import struct


class Asm:
    def __init__(self, base): self.base, self.w, self.lab, self.fix = base, [], {}, []
    def pc(self): return self.base + 4 * len(self.w)
    def raw(self, x): self.w.append(x & 0xffffffff)
    def label(self, n): assert n not in self.lab; self.lab[n] = self.pc()
    # D-form
    def _d(self, op, a, b, d):
        assert -0x8000 <= d <= 0xffff; self.raw(op << 26 | a << 21 | b << 16 | d & 0xffff)
    def addi(s, d, a, i): assert -0x8000 <= i < 0x8000; s._d(14, d, a, i)
    def li(s, d, i): s.addi(d, 0, i)
    def lis(s, d, i): s._d(15, d, 0, i)
    def ori(s, a, r, i): s._d(24, r, a, i)
    def oris(s, a, r, i): s._d(25, r, a, i)
    def lwz(s, d, o, a): s._d(32, d, a, o)
    def lbz(s, d, o, a): s._d(34, d, a, o)
    def stw(s, d, o, a): s._d(36, d, a, o)
    def lhz(s, d, o, a): s._d(40, d, a, o)
    def sth(s, d, o, a): s._d(44, d, a, o)
    def lfs(s, d, o, a): s._d(48, d, a, o)
    def stfs(s, d, o, a): s._d(52, d, a, o)
    def cmpwi(s, a, i): s._d(11, 0, a, i)
    def cmplwi(s, a, i): s._d(10, 0, a, i)
    def cmpdi(s, cr, a, i): s._d(11, cr << 2 | 1, a, i)
    # DS-form
    def ld(s, d, o, a): assert o % 4 == 0; s._d(58, d, a, o)
    def std(s, d, o, a): assert o % 4 == 0; s._d(62, d, a, o)
    def stdu(s, d, o, a): assert o % 4 == 0; s.raw(62 << 26 | d << 21 | a << 16 | (o & 0xfffc) | 1)
    # X-form
    def _x(s, d, a, b, xo): s.raw(31 << 26 | d << 21 | a << 16 | b << 11 | xo << 1)
    def add(s, d, a, b): s._x(d, a, b, 266)
    def mullw(s, d, a, b): s._x(d, a, b, 235)
    def mr(s, a, r): s._x(r, a, r, 444)
    def cmpw(s, a, b): s._x(0, a, b, 0)
    def cmplw(s, a, b): s._x(0, a, b, 32)
    def cmpld(s, a, b): s._x(1, a, b, 32)
    def sync(s): s._x(0, 0, 0, 598)
    def mflr(s, d): s.raw(0x7c0802a6 | d << 21)
    def mtlr(s, d): s.raw(0x7c0803a6 | d << 21)
    def mtctr(s, d): s.raw(0x7c0903a6 | d << 21)
    def blr(s): s.raw(0x4e800020)
    def nop(s): s.raw(0x60000000)
    def rlwinm(s, a, r, sh, mb, me): s.raw(21 << 26 | r << 21 | a << 16 | sh << 11 | mb << 6 | me << 1)
    def srwi(s, a, r, n): s.rlwinm(a, r, 32 - n, n, 31)
    def slwi(s, a, r, n): s.rlwinm(a, r, n, 0, 31 - n)
    def fmuls(s, d, a, c): s.raw(59 << 26 | d << 21 | a << 16 | c << 6 | 25 << 1)
    def fmadds(s, d, a, c, b): s.raw(59 << 26 | d << 21 | a << 16 | b << 11 | c << 6 | 29 << 1)
    # branches (target = label or address), cr0
    BC = dict(blt=(12, 0), bgt=(12, 1), beq=(12, 2), bge=(4, 0), ble=(4, 1), bne=(4, 2), bdnz=(16, 0))
    def bc(s, k, t): s.fix.append((len(s.w), t, "bc")); bo, bi = s.BC[k]; s.raw(16 << 26 | bo << 21 | bi << 16)
    def b(s, t): s.fix.append((len(s.w), t, "b")); s.raw(18 << 26)
    def bl(s, t): s.fix.append((len(s.w), t, "b")); s.raw(18 << 26 | 1)
    def la32(s, d, v): s.lis(d, v >> 16); s.ori(d, d, v & 0xffff)      # 32-bit address, upper half zero
    def code(s):
        for i, t, k in s.fix:
            off = (s.lab[t] if isinstance(t, str) else t) - (s.base + 4 * i); assert off % 4 == 0
            if k == "bc": assert -0x8000 <= off < 0x8000; s.w[i] |= off & 0xfffc
            else: assert -0x2000000 <= off < 0x2000000; s.w[i] |= off & 0x3fffffc
        s.fix = []; return struct.pack(">%dI" % len(s.w), *s.w)
