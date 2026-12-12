"""Put the English story text into the scenario files. script/en/<scenario path>.json = {unit id: English}
(unit ids from tools/scriptx.py: the n-th Japanese text line of the file, "0000", "0001", ...). Each English
line is fitted with tools/textfit.py (word wrap by padding). Untranslated units keep their Japanese.
build() -> {archive name: bytes}; python -X utf8 tools/gen_script.py = report only."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import re
import scriptx, textfit
EDGE = re.compile(r'^((?:\s*\[[^\]]*\])*)(.*?)((?:\[[^\]]*\]\s*)*)$', re.S)
PUNCT_ONLY = re.compile(r'^[。、！？!?…・～ー」』）)\.\s]*$')

def edges(s):
    """-> (leading tags, core text, trailing tags)."""
    return EDGE.match(s).groups()
EN = os.path.join(ROOT, "script", "en")

# Files the game never loads (developer notes): keep the original bytes.
SKIP = {"scenario/battle/battle_macro_pg.ks"}

def en_files():
    for r, _, fs in os.walk(EN):
        for f in fs:
            if f.endswith(".json"):
                p = os.path.join(r, f)
                yield os.path.relpath(p, EN)[:-5].replace(os.sep, "/"), p

CHOICE_MAX = 430   # screen px of text in a choice bar (bar ~500 px; measured captures/t8/a116)

def choices(lines):
    """Story choices: [link ...]TEXT[endlink] in mainsequence.txt; script/en/choices.json {line number: English}."""
    p = os.path.join(EN, "choices.json")
    if not os.path.exists(p): return 0
    n = 0
    for ln, t in json.load(open(p, encoding="utf8")).items():
        i = int(ln) - 1
        assert textfit.width(t) <= CHOICE_MAX and not textfit.bad_chars(t), t
        new, k = re.subn(r'(\[link [^\]]*\])[^\[]*(\[endlink\])', lambda m: m.group(1) + t + m.group(2), lines[i], 1)
        assert k == 1, ln; lines[i] = new; n += 1
    return n

def movie_subs(text):
    """Timed subtitles during movies: after [playvideo storage="mvNN.avi"] insert waits and message-box lines
    from script/en/movies.json (start/end seconds), before the script's own [wv].
    NOT USED: tested in t9, [playvideo] blocks until the movie ends, so this text appears after the movie.
    Movie subtitles are burned into the movie files instead (tools/gen_movies.py). Enable with MOVIE_OVERLAY=1."""
    p = os.path.join(EN, "movies.json")
    if not os.path.exists(p) or not os.environ.get("MOVIE_OVERLAY"): return text, 0
    subs = json.load(open(p, encoding="utf8")); n = 0
    for mv, lines in subs.items():
        if mv.startswith("_"): continue
        tag = f'[playvideo storage="{mv}.avi"]'
        if tag not in text: continue
        seq, now = [], 0.0
        for a, b, s in lines:
            w, _ = textfit.wrap(s)
            seq += [f"[wait time={max(0, int((a - now) * 1000))} canskip=false]", "[cm]", w,
                    f"[wait time={int((b - a) * 1000)} canskip=false]", "[cm]"]
            now = b
        body = "".join("\r\n" + ("\t" + s if s.startswith("[") else s) for s in seq)
        text = text.replace(tag, tag + body); n += len(lines)
    return text, n

def build(report=False):
    out = {}; done = total = errors = 0
    for rel, p in sorted(en_files()):
        if rel in SKIP or not rel.startswith("scenario/"): continue
        en = json.load(open(p, encoding="utf8"))
        lines, units = scriptx.units(os.path.join(scriptx.IPK, rel))
        total += len(units)
        k = 0
        while k < len(units):
            i, sp, voice, ja = units[k]
            t = en.get(f"{k:04d}")
            if not t: k += 1; continue
            jl, jc, jt = edges(ja.strip())
            el, ec, et = edges(t.strip())
            # The script sometimes continues a sentence on the next line ("。[l][r]"): KAG joins the lines, so
            # wrap the joined English as one message and leave the next line only its tags.
            nxt = None
            if k + 1 < len(units):
                nl, nc, nt = edges(units[k + 1][3].strip())
                if not jt and PUNCT_ONLY.match(nc):
                    nxt = units[k + 1]; n_en = en.get(f"{k + 1:04d}", "")
                    _, nec, net = edges(n_en.strip())
                    ec = ec + nec
            try: s, _ = textfit.wrap(ec)
            except ValueError as e:
                errors += 1; print(f"  {rel} {k:04d}: {e}"); k += 1; continue
            lead = ja[:len(ja) - len(ja.lstrip())]
            lines[i] = lead + (el or jl) + s + (et or jt); done += 1
            if nxt:
                lines[nxt[0]] = lead + nl + nt; done += 1; k += 1
            k += 1
        if rel == "scenario/mainsequence.txt": done += choices(lines)
        body, nm = movie_subs("\r\n".join(lines)); done += nm
        out[rel.replace("/", "\\")] = body.encode("cp932")
    if report: print(f"script: {done}/{total} lines in English in {len(out)} files, {errors} not fitting")
    return out

if __name__ == "__main__":
    build(True)
