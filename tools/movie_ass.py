"""script/en/movies.json -> work/movies/subs/mvNN.ass (burned into the PAMF movies by tools/ps3/pamf_burn.py).
Times are seconds from the start of the movie."""
import json, os, sys

HEAD = """[Script Info]
ScriptType: v4.00+
PlayResX: 1280
PlayResY: 720
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Sub,Arial,40,&H00FFFFFF,&H00FFFFFF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,3,1,2,60,60,36,1
Style: Box,Arial,40,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,-1,0,0,0,100,100,0,0,3,8,0,2,60,60,36,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""


def ts(s):
    cs = int(round(s * 100)); return f"{cs // 360000}:{cs // 6000 % 60:02d}:{cs // 100 % 60:02d}.{cs % 100:02d}"


def main(out="work/movies/subs"):
    os.makedirs(out, exist_ok=True)
    movies = json.load(open("script/en/movies.json", encoding="utf8"))
    for name, lines in movies.items():
        if name.startswith("_"): continue
        ev = []
        for item in lines:
            a, b, text = item[:3]; style = item[3] if len(item) > 3 else "Sub"
            layer = item[4] if len(item) > 4 else 0
            ev.append(f"Dialogue: {layer},{ts(a)},{ts(b)},{style},,0,0,0,,{text}")
        body = HEAD + "\n".join(ev) + "\n"; path = os.path.join(out, f"{name}.ass")
        if not os.path.exists(path) or open(path, encoding="utf8").read() != body:
            open(path, "w", encoding="utf8").write(body); print(name, len(ev), "updated")


if __name__ == "__main__":
    main(*sys.argv[1:])
