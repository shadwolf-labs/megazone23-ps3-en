"""Story script (KAG .txt/.ks in scenario/): extract the Japanese lines the player sees.
A unit = one text line (not a comment, label or tag line) containing Japanese, with its speaker (the last
name-plate macro seen) and voice id. Debug-only files are skipped (DEBUG).
  python -X utf8 tools/scriptx.py   -> work/script_ja/<file>.json + summary"""
import json, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IPK = os.path.join(ROOT, "work", "ipk")
OUT = os.path.join(ROOT, "work", "script_ja")
JP = re.compile(r'[぀-ヿ一-鿿！-～　-〿]')
DEBUG = {"addition_check.ks", "check_viw.ks", "cokpit_test.ks", "scenario_all_check.ks", "test.ks",
         "templete.txt", "first.ks_old", "コピー (2) ～ systemflag.ks", "aaa_dev.ks", "debag.ks",
         "battle_macro_pg_dev.ks"}
SPEAKERS = None

def speakers():
    """Name-plate macros (they draw adv_charaname.dds) from first.ks."""
    global SPEAKERS
    if SPEAKERS is None:
        t = open(os.path.join(IPK, "scenario", "first.ks"), "rb").read().decode("cp932")
        SPEAKERS = set(re.findall(r'\[macro name=([^\]\s]+)\]\s*\r\n\[image layer=3 [^\r\n]*adv_charaname', t))
        SPEAKERS.add("名札なし")
    return SPEAKERS

def is_text(s):
    s = s.strip()
    if not s or s[0] in ";*@[": return False
    return bool(JP.search(re.sub(r'\[[^\]]*\]', '', s)))

def units(path):
    """[(line index, speaker, voice, text)] for one file."""
    lines = open(path, "rb").read().decode("cp932").split("\r\n")
    sp = speakers(); cur = None; voice = None; out = []
    for i, l in enumerate(lines):
        s = l.strip()
        m = re.fullmatch(r'\[([^\]\s=]+)\]', s)
        if m and m.group(1) in sp: cur = m.group(1); voice = None; continue
        m = re.match(r'\[voice storage=(\w+)', s)
        if m: voice = m.group(1); continue
        if is_text(l): out.append((i, cur, voice, l))
    return lines, out

def story_files():
    base = os.path.join(IPK, "scenario")
    for r, _, fs in os.walk(base):
        for f in sorted(fs):
            if f in DEBUG or not f.endswith((".txt", ".ks")): continue
            yield os.path.relpath(os.path.join(r, f), IPK).replace(os.sep, "/")

def main():
    os.makedirs(OUT, exist_ok=True); tot = n = 0
    for rel in story_files():
        _, us = units(os.path.join(IPK, rel))
        if not us: continue
        recs = [dict(id=f"{k:04d}", line=i + 1, speaker=s, voice=v, ja=t) for k, (i, s, v, t) in enumerate(us)]
        p = os.path.join(OUT, rel + ".json"); os.makedirs(os.path.dirname(p), exist_ok=True)
        json.dump(recs, open(p, "w", encoding="utf8"), ensure_ascii=False, indent=0)
        c = sum(len(JP.findall(r["ja"])) for r in recs); tot += c; n += len(recs)
        print(f"{len(recs):5d} {c:6d} {rel}")
    print(n, "lines", tot, "characters")

if __name__ == "__main__":
    main()
