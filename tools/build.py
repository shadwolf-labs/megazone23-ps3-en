"""Build a test disc image: test_NAME/MZ23_NAME.iso = the original decrypted .iso with DATA.IPH/IPK rewritten
in place (same size and sectors). Translated files come from the generators (tools/gen_*.py: build() ->
{archive name: bytes}) plus any file in work/mod/ (same path as in the archive) for quick tests, and the
program with the movie subtitles (same size).
usage: python -X utf8 tools/build.py NAME [--no-gen] [--burned-movies] [--mod FOLDER]
  Movies stay original; their subtitles are drawn by the game program (tools/eboot_subs.py).
  --burned-movies  the old way (v1.0/v1.0.1): re-encoded movies, original program
  --mod FOLDER  extra files for a test (same paths as in the archive), e.g. work/mod_tests/rev_movies"""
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

def build(name, use_gen=True, live=False, extra=None):
    out = os.path.join(ROOT, f"test_{name}")
    if os.path.exists(out): shutil.rmtree(out)
    os.makedirs(out)
    tmp = os.path.join(ROOT, "work", "build", name); os.makedirs(tmp, exist_ok=True)
    rep = collect(use_gen)
    if extra:
        for r, _, fs in os.walk(extra):
            for f in fs:
                p = os.path.join(r, f); rep[os.path.relpath(p, extra).replace(os.sep, "\\")] = open(p, "rb").read()
    iph, ipkf = os.path.join(tmp, "DATA.IPH"), os.path.join(tmp, "DATA.IPK")
    size = ipkpack.pack_inplace(rep, iph, ipkf)        # unchanged files stay in place (small patch)
    iso = os.path.join(out, f"MZ23_{name}.iso")
    shutil.copyfile(ORIGINAL, iso)
    disc = {"PS3_GAME/USRDIR/DATA_P/DATA.IPH": iph, "PS3_GAME/USRDIR/DATA_P/DATA.IPK": ipkf}
    # game name in the PS3 menu (user, 2026-12-12)
    import sfo
    disc["PS3_GAME/PARAM.SFO"] = sfo.set_text(open(os.path.join(ROOT, "work", "disc", "PS3_GAME", "PARAM.SFO"), "rb").read(),
                                              "TITLE", "Megazone 23: Aoi Garland")
    if live:
        import eboot_subs
        disc["PS3_GAME/USRDIR/EBOOT.BIN"] = eboot_subs.eboot_bin()
    elif use_gen:
        import gen_movies
        disc.update(gen_movies.build_disc())          # movies with burned-in subtitles (whole disc files)
    isopatch.replace(iso, disc)
    print(f"{iso}: {len(rep)} files replaced")
    return iso

if __name__ == "__main__":
    av = sys.argv
    build(av[1], "--no-gen" not in av, "--burned-movies" not in av, av[av.index("--mod") + 1] if "--mod" in av else None)
