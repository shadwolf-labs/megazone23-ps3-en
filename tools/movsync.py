"""Find where voice clips are spoken in a movie's soundtrack (normalised cross-correlation at 8 kHz).
  python -X utf8 tools/movsync.py MOVIE.wav VOICEID... -> start time, end time, match score per clip
Voice clips are decoded from work/ipk/sound/voice/<id>.msf (extracted on demand) with ffmpeg."""
import os, subprocess, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
SR = 8000

def pcm(path):
    r = subprocess.run(["ffmpeg", "-v", "quiet", "-i", path, "-ac", "1", "-ar", str(SR), "-f", "s16le", "-"],
                       capture_output=True, check=True)
    return np.frombuffer(r.stdout, np.int16).astype(np.float32)

def voice(vid):
    p = os.path.join(ROOT, "work", "voice", "sound", "voice", vid + ".msf")
    if not os.path.exists(p):
        subprocess.run([sys.executable, "-X", "utf8", "-I", os.path.join(HERE, "ipk.py"), "extract",
                        os.path.join(ROOT, "work", "voice"), f"sound\\voice\\{vid}.msf"], check=True,
                       capture_output=True)
    return pcm(p)

def locate(movie, clip):
    n = len(movie) + len(clip); N = 1 << (n - 1).bit_length()
    c = np.fft.irfft(np.fft.rfft(movie, N) * np.conj(np.fft.rfft(clip, N)), N)[:len(movie) - len(clip) + 1]
    # normalise by local movie energy
    cs = np.concatenate([[0.0], np.cumsum(movie.astype(np.float64) ** 2)])
    loc = np.maximum(cs[len(clip):] - cs[:-len(clip)], 0)
    loc = np.maximum(loc, 0.02 * loc.max())       # silence can't score high
    e = np.sqrt(loc) * np.sqrt((clip ** 2).sum()) + 1e-9
    s = c / e; k = int(np.argmax(s))
    return k / SR, (k + len(clip)) / SR, float(s[k])

if __name__ == "__main__":
    m = pcm(sys.argv[1])
    for v in sys.argv[2:]:
        a, b, s = locate(m, voice(v)); print(f"{v} {a:7.2f} {b:7.2f} {s:.2f}")
