"""Burn subtitles into a PS3 PAMF movie: decode its video, draw an .ass subtitle file on it, re-encode H.264 in the
same shape as the original (same frames, I frames at the same GOP starts, no B frames, High@4.1, 4 slices,
2 refs, HRD timing SEI, BT.709), then remux with the original audio (pamf_mux) at the original file size.

  python -X utf8 -I tools/ps3/pamf_burn.py ORIG.PAM SUBS.ass OUT.PAM [workdir]
Needs ffmpeg with libx264 and libass on PATH."""
import os, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pamf_mux as M


def ff_path(p):
    """Path inside an ffmpeg filter argument: forward slashes, ':' escaped."""
    return os.path.abspath(p).replace("\\", "/").replace(":", "\\:")


def burn(orig_path, ass_path, out_path, work, overlay=None, crf=None):
    """overlay = (png path, x expression, y expression): a picture laid over the video before the subtitles,
    moved per frame (ffmpeg overlay expressions, n = frame number), e.g. a scrolling credits roll."""
    os.makedirs(work, exist_ok=True)
    o = M.parse(orig_path)
    aus = M.access_units(o["es"])
    gop_first = [next(i for i, a in enumerate(aus) if a[0] == g["es_off"]) for g in o["gops"]]
    nframes = len(aus)
    src = os.path.join(work, "orig.h264"); open(src, "wb").write(o["es"])
    dur = nframes * 1001 / 30000
    budget = len(o["data"]) - M.PACK                       # bytes available for packs
    audio_bytes = len(o["audio"]) * M.PACK
    # video bitrate target: what the original video used, minus a margin for pack overhead
    vbytes = budget - audio_bytes
    kbps = int(vbytes * 8 / dur / 1000 * 0.90)
    # I frames exactly at the original GOP starts: a list of times, each just before its frame (a long
    # -force_key_frames expr: fails to parse for movies with many GOPs; x264's qpfile is ignored by ffmpeg)
    force = ",".join(f"{max(0, i * 1001 / 30000 - 0.002):.4f}" for i in gop_first)
    out_es = os.path.join(work, "new.h264")
    for attempt in range(4):
        x264 = ("ref=2:bframes=0:slices=4:aud=1:nal-hrd=vbr:pic-struct=1:keyint=9999:min-keyint=9999:scenecut=0:"
                f"vbv-maxrate={min(kbps * 2, 38000)}:vbv-bufsize={min(kbps * 2, 38000)}:"
                "colorprim=bt709:transfer=bt709:colormatrix=bt709:sar=1/1")
        inputs = ["-r", "30000/1001", "-f", "h264", "-i", src]
        chain = "[0:v]"
        if overlay:
            inputs += ["-i", overlay[0]]
            chain += f"[1:v]overlay=x='{overlay[1]}':y='{overlay[2]}':eval=frame:eof_action=repeat"
        else: chain += "null"
        if ass_path: chain += f",subtitles='{ff_path(ass_path)}'"
        cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y"] + inputs + [
               "-filter_complex", chain + "[v]", "-map", "[v]", "-frames:v", str(nframes),
               "-c:v", "libx264", "-profile:v", "high", "-level:v", "4.1", "-pix_fmt", "yuv420p",
               "-preset", "slow"] + (["-crf", str(crf)] if crf else ["-b:v", f"{kbps}k"]) + ["-force_key_frames", force,
               "-x264-params", x264, "-r", "30000/1001", "-f", "h264", out_es]
        subprocess.run(cmd, check=True)
        try:
            data, n = M.mux(o, open(out_es, "rb").read())
        except ValueError as e:
            print(f"  {kbps} kbps: {e}"); kbps = int(kbps * 0.85); crf = None; continue
        if len(data) <= len(o["data"]):
            open(out_path, "wb").write(data + b"\0" * (len(o["data"]) - len(data)))
            print(f"  {os.path.basename(out_path)}: {nframes} frames, {'crf %s' % crf if crf else '%d kbps' % kbps}, packs {n}/{o['size']}")
            return True
        print(f"  {kbps} kbps: too big by {len(data) - len(o['data'])} bytes"); kbps = int(kbps * 0.9); crf = None
    raise SystemExit("could not fit the movie")


if __name__ == "__main__":
    a = sys.argv[1:]
    burn(a[0], a[1], a[2], a[3] if len(a) > 3 else os.path.splitext(a[2])[0] + "_work")
