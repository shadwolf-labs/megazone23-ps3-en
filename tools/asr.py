"""Speech recognition with the shared faster-whisper-xxl (D:\\claude\\SubtitleEdit-Windows-x64, used by the
other projects; not copied). One job at a time.
  python -X utf8 tools/asr.py MODEL OUTDIR [--vad] file1.wav ...  -> OUTDIR/<name>.srt (Japanese)"""
import os, subprocess, sys
WHISPER = os.environ.get("WHISPER_DIR", r"D:\claude\SubtitleEdit-Windows-x64")
EXE = os.path.join(WHISPER, "SpeechToText", "Purfview-Faster-Whisper-XXL", "faster-whisper-xxl.exe")

def run(model, outdir, wavs, vad=False):
    os.makedirs(outdir, exist_ok=True)
    cmd = [EXE, *wavs, "--model", model, "--language", "Japanese", "--vad_filter", str(vad),
           "--output_format", "srt", "--output_dir", outdir, "--beep_off"]
    cmd += ["--device", "cpu", "--compute_type", "int8"] if os.environ.get("ASR_DEVICE") == "cpu" else \
           ["--compute_type", "float32"]
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf8", errors="replace")
    if r.returncode: print(r.stdout[-2000:], r.stderr[-2000:])
    return r.returncode

if __name__ == "__main__":
    a = sys.argv[3:]
    sys.exit(run(sys.argv[1], sys.argv[2], [x for x in a if x != "--vad"], "--vad" in a))
