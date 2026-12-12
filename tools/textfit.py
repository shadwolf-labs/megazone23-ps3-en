"""Fit English into the game's message box (2 lines). The game wraps letter by letter (no word wrap), shows at
most 2 lines and drops the rest, and ignores [r]/[font] in text. So we pad line 1 with spaces so that the next
word starts line 2 (spaces that spill to line 2 would show as an indent, so padding must be exact).
Widths: tools/data/adv_screen.json, advances in 1280x720 screen pixels measured in RPCS3 (captures/cal).
A character fits on line 1 if the pen stays <= R; measured R is between 1011.5 and 1014.3. Margins below keep
us safe from that range and from measurement error.
  python -X utf8 -I tools/textfit.py check FILE.json ...   (script/en files: {id: english})
  python -X utf8 -I tools/textfit.py show "some English text" """
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ADV = json.load(open(os.path.join(HERE, "data", "adv_screen.json"), encoding="utf8"))
SP = ADV[" "]
FIT_MAX = 1010.0      # pen after the last character that must stay on a line (1011.5 measured - margin)
WRAP_MIN = 1015.8     # pen the first letter of line 2 must exceed if left on line 1 (1014.3 measured + margin)
# Characters the game draws that are not in the table (none should be used; checked below)
REPLACE = {"’": "'", "‘": "'", "“": '"', "”": '"', "—": "-", "–": "-",
           "…": "...", " ": " "}

def norm(t):
    for a, b in REPLACE.items(): t = t.replace(a, b)
    return t

import re
TAG = re.compile(r'\[[^\]]*\]')
EMB = 4 * ADV["0"]   # an [emb ...] value (a number) counted as 4 digits

def width(s):
    """Screen width; KAG tags draw nothing except [emb] (a value, counted as 4 digits)."""
    w = sum(EMB for m in TAG.finditer(s) if m.group(0).startswith("[emb"))
    return w + sum(ADV[c] for c in TAG.sub("", s))

def bad_chars(s):
    return sorted({c for c in TAG.sub("", s) if c not in ADV})

def split_words(t):
    """Split at spaces outside [tags]."""
    out, cur, depth = [], "", 0
    for c in t:
        if c == "[": depth += 1
        elif c == "]": depth = max(0, depth - 1)
        if c == " " and depth == 0: out.append(cur); cur = ""
        else: cur += c
    out.append(cur); return out

def wrap(text):
    """-> (string for the game, lines) or raises ValueError. One line if it fits; else break at a word boundary,
    pad with spaces. Tries the latest break first, then earlier ones."""
    t = norm(text).strip()
    bc = bad_chars(t)
    if bc: raise ValueError(f"characters the game can't show: {bc}")
    words = [w for w in split_words(t) if w]
    t = " ".join(words)
    if width(t) <= FIT_MAX: return t, [t]
    for i in range(len(words) - 1, 0, -1):
        l1 = " ".join(words[:i]); l2 = " ".join(words[i:])
        w1 = width(l1) + SP          # the space after line 1's last word
        if w1 > FIT_MAX: continue
        if width(l2) > FIT_MAX: break  # an earlier break only makes line 2 longer
        k = int((FIT_MAX - w1) // SP)
        pen = w1 + k * SP
        first = TAG.sub("", l2)[:1] or "0"
        if l2.startswith("[emb"): first = "0"
        if pen + ADV[first] > WRAP_MIN:
            return l1 + " " * (1 + k) + l2, [l1, l2]
    raise ValueError(f"too long for 2 lines ({width(t):.0f} px of ~{2 * FIT_MAX:.0f})")

def check_file(p):
    d = json.load(open(p, encoding="utf8")); bad = 0
    for k, v in d.items():
        if not v or k.startswith("_"): continue
        try: wrap(v)
        except ValueError as e: bad += 1; print(f"{p} {k}: {e}: {v}")
    return bad

if __name__ == "__main__":
    if sys.argv[1] == "show":
        s, ls = wrap(sys.argv[2]); print("\n".join(f"[{l}] {width(l):.0f}px" for l in ls)); print(repr(s))
    else:
        n = sum(check_file(p) for p in sys.argv[2:]); print("problems:", n); sys.exit(1 if n else 0)
