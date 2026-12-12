"""Build a test disc image: test_NAME/MZ23_NAME.iso = the original decrypted .iso with DATA.IPH/IPK rewritten
in place (same size and sectors). Translated files come from the generators (tools/gen_*.py: build() ->
{archive name: bytes}) plus any file in work/mod/ (same path as in the archive) for quick tests, and the
movies with burned-in subtitles (tools/gen_movies.py, whole disc files, same size).
usage: python -X utf8 tools/build.py NAME [--no-gen]"""
import importlib, os, shutil, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools")); sys.path.insert(0, os.path.join(ROOT, "tools", "ps3"))
import ipk, ipkpack, isopatch
ORIGINAL = os.path.join(ROOT, "Megazone 23 - Aoi Garland (Japan).iso")
GENERATORS = ["gen_script", "gen_pictures"]

def collect(use_gen=True):
    rep = {}
    if use_gen:
        for g in GENERATORS:
            try: m = importlib.import_module(g)
            except ModuleNotFoundError: continue
            rep.update(m.build())
    mod = os.path.join(ROOT, "work", "mod")
    for r, _, fs in os.walk(mod):
        for f in fs:
            p = os.path.join(r, f)
            rep[os.path.relpath(p, mod).replace(os.sep, "\\")] = open(p, "rb").read()
    return rep

def build(name, use_gen=True):
    out = os.path.join(ROOT, f"test_{name}")
    if os.path.exists(out): shutil.rmtree(out)
    os.makedirs(out)
    tmp = os.path.join(ROOT, "work", "build"); os.makedirs(tmp, exist_ok=True)
    rep = collect(use_gen)
    iph, ipkf = os.path.join(tmp, "DATA.IPH"), os.path.join(tmp, "DATA.IPK")
    size = ipkpack.pack_inplace(rep, iph, ipkf)        # unchanged files stay in place (small patch)
    iso = os.path.join(out, f"MZ23_{name}.iso")
    shutil.copyfile(ORIGINAL, iso)
    disc = {"PS3_GAME/USRDIR/DATA_P/DATA.IPH": iph, "PS3_GAME/USRDIR/DATA_P/DATA.IPK": ipkf}
    # game name in the PS3 menu (user, 2026-12-12)
    import sfo
    disc["PS3_GAME/PARAM.SFO"] = sfo.set_text(open(os.path.join(ROOT, "work", "disc", "PS3_GAME", "PARAM.SFO"), "rb").read(),
                                              "TITLE", "Megazone 23: Aoi Garland")
    if use_gen:
        import gen_movies
        disc.update(gen_movies.build_disc())          # movies with burned-in subtitles (whole disc files)
    isopatch.replace(iso, disc)
    print(f"{iso}: {len(rep)} files replaced")
    return iso

if __name__ == "__main__":
    build(sys.argv[1], "--no-gen" not in sys.argv)
