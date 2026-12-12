"""Movies with burned-in English subtitles: script/en/movies.json -> work/movies/subs/*.ass -> work/movies/burn/MVnn.PAM
(tools/ps3/pamf_burn.py). Rebuilt only when movies.json, the .ass or the burn tools changed.
build_disc() -> {disc path: file} for tools/build.py (same size as the original, written in place)."""
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools")); sys.path.insert(0, os.path.join(ROOT, "tools", "ps3"))
import movie_ass, pamf_burn, pamf_mux

PAMF = os.path.join(ROOT, "work", "disc", "PS3_GAME", "USRDIR", "DATA_P", "PAMF")
OUT = os.path.join(ROOT, "work", "movies", "burn")
SUBS = os.path.join(ROOT, "work", "movies", "subs")


def build_disc():
    if os.environ.get("NO_MOVIES"): return {}
    cwd = os.getcwd(); os.chdir(ROOT)
    try: movie_ass.main(SUBS)
    finally: os.chdir(cwd)
    tools_t = max(os.path.getmtime(m.__file__) for m in (movie_ass, pamf_burn, pamf_mux))
    res = {}
    for f in sorted(os.listdir(SUBS)):
        if not f.endswith(".ass"): continue
        name = f[:-4].upper(); ass = os.path.join(SUBS, f)
        src = os.path.join(PAMF, name + ".PAM"); dst = os.path.join(OUT, name + ".PAM")
        if not os.path.exists(dst) or os.path.getmtime(dst) < max(os.path.getmtime(ass), tools_t):
            os.makedirs(OUT, exist_ok=True)
            pamf_burn.burn(src, ass, dst, os.path.join(OUT, name + "_work"))
        res[f"PS3_GAME/USRDIR/DATA_P/PAMF/{name}.PAM"] = dst
    # ending movie: English staff credits scrolling over the Japanese ones
    cj = os.path.join(ROOT, "script", "en", "credits_mv06.json")
    # off by default since 2026-12-12 (user: credits stay Japanese, keeps the patch small); MV06_CREDITS=1 to burn them
    if os.path.exists(cj) and os.environ.get("MV06_CREDITS"):
        import mv06_credits
        dst = os.path.join(OUT, "MV06.PAM")
        newest = max(os.path.getmtime(cj), os.path.getmtime(mv06_credits.__file__), tools_t)
        if not os.path.exists(dst) or os.path.getmtime(dst) < newest:
            pamf_burn.burn(os.path.join(PAMF, "MV06.PAM"), None, dst, os.path.join(OUT, "MV06_work"),
                           overlay=mv06_credits.overlay_args())
        res["PS3_GAME/USRDIR/DATA_P/PAMF/MV06.PAM"] = dst
    return res


if __name__ == "__main__":
    for k, v in build_disc().items(): print(k, v)
