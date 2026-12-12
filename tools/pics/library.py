"""LIBRARY (extras menu) pictures, 2d/system/liblary/. pictures() -> {archive path: RGBA Image}.

Screens (layout CSVs in work/ipk/2d/system/liblary): character database (library_chara_*.csv), mecha viewer
(library_mecha_*.csv), music player (library_music_*.csv), scene viewer (library_scene_*.csv).
- library_01.dds: "Exiting the LIBRARY" (white, blue glow) - not cut by any CSV, redrawn in place.
- library_character_00/02/04.dds: name plates 768x96 (big heavy italic name over an underline; the small romaji
  line under it is erased - it would only repeat the English name; set SUBLINE = True to draw it again).
  Also an unused plain name list (right column of 00/02, a row in 04) - translated for completeness.
- library_character_01/03/04.dds: profile paragraphs, cells 768x384, up to 6 lines at a 64 px pitch, white
  italic with a soft dark shadow.
- library_charactor_menuname.dds / library_mechanic_00.dds: list entries 464x64, white with a green glow.
- library_music_00.dds: track list rows 64 high; only the Japanese titles are redrawn (the note glyph is kept).
Not changed: library_character/mechanic/music/scene.dds are full-screen design mockups not used by any CSV,
script or the EBOOT; library_scene_01/03.dds are movie/event thumbnails (scenery); the help bars on the real
screens come from 2d/system/button/button_set.dds (done in gen_pictures.buttons)."""
import os
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import numpy as np
import pictext

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
IPK = os.path.join(ROOT, "work", "ipk")
RODIN = os.path.join(IPK, "font", "FOT-NewRodinPro-B.otf")
WIN = "C:/Windows/Fonts/"
SEMI_I = WIN + "seguisbi.ttf"     # Segoe UI Semibold Italic (profiles)
REG = WIN + "seguisb.ttf"         # Segoe UI Semibold (music titles, widened)
LIGHT = WIN + "segoeuisl.ttf"     # Segoe UI Semilight (list entries)
D = "2d/system/liblary/"
SUBLINE = False

def load(name):
    return Image.open(os.path.join(IPK, *(D + name).split("/"))).convert("RGBA")

# ---------------------------------------------------------------- names (glossary)
# Order of the cells in library_character_00 (0..7) and _02 (8..15), then _04 (16, 17).
NAMES = ["Eve Tokimatsuri", "Hiroto Takanaka", "Mira Arai", "Ichiko Tachibana",
         "Ayaka Chitose", "Mami Nakagawa", "Masamune Oda", "Shogo Yahagi",
         "Yui Takanaka", "Mai Yumekano", "Coco", "B.D.",
         "Saria", "Old Man Oda", "TV Producer", "Cafe Master",
         "Ice Cream Seller", "Myu"]

# Profiles, same order. Japanese kept as a comment for checking.
PROFILES = [
    # カリスマ的な歌姫で、誰もが憧れるアイドル。最近では軍の広告塔の様な存在になりつつある。その正体は謎に包まれている。
    "A charismatic diva and the idol everyone looks up to. Lately she has become something like the "
    "military's poster girl. Her true identity is shrouded in mystery.",
    # 高中由唯の一人息子。由唯から青いガーランドを託される。優しく真っ直ぐな性格なので、自然と仲間が集ってくる。行動的で、後先を考えない。
    "Yui Takanaka's only son. Yui entrusts him with the blue Garland. Kind and straightforward, he "
    "naturally draws friends to him. A man of action who never thinks about the consequences.",
    # みんなに希望を与えるような歌手になることを夢見ている。幼い頃に両親を亡くしているが、明るく前向き。他人の幸せと自分の幸せを同じ重さではかれる優しさがある。
    "Dreams of becoming a singer who gives everyone hope. She lost her parents as a child, but stays "
    "cheerful and positive. Kind enough to value other people's happiness as much as her own.",
    # コスプレが大好きで、夢は服飾関係のデザイナー。不思議な性格で行動が読めないが、その明るさもあって憎めない。みんなのムードメーカー的存在。
    "Loves cosplay and dreams of becoming a fashion designer. Quirky and unpredictable, but so cheerful "
    "that no one can dislike her. She keeps everyone's spirits up.",
    # ADとしてテレビ局で働いている。サバサバした性格の行動派で、優柔不断やルーズな事を嫌う。いつも忙しそうにしている為、落ち着きが無いように見える。
    "Works at a TV station as an assistant director. Frank and quick to act, she hates indecision and "
    "sloppiness. Always busy, so she never seems to sit still.",
    # ガーランドのテストドライバーで、20年前に殺された中川真二の娘。バイクショップのココに養女として育てられた為、メカの腕は一流。みんなの中で一番落ち着いている。
    "Daughter of Shinji Nakagawa, the Garland's test driver, who was killed 20 years ago. Raised by Coco "
    "of the bike shop as his adopted daughter, she is a first-rate mechanic. The calmest of the group.",
    # 潔癖性なパソコンオタク。変わり者で、理論派。無愛想でとっつき難いが、悪ノリに付き合うなどのユーモアな一面もある。
    "A neat-freak computer geek. An oddball who thinks everything through logically. Curt and hard to "
    "approach, but he has a funny side and will go along with a silly joke.",
    # ゾーン1986でレジスタンスのリーダーとして活動している。一本気な性格はそのままだが、様々な経験をし、リーダーとしての自覚と風格を身につけている。
    "Leads the Resistance in Zone 1986. Still as single-minded as ever, but many hard experiences have "
    "given him a leader's sense of duty and presence.",
    # ヒロトの母親でクラブシンガー。過去に知った真実を歌にして、それを武器に軍と戦っている。その為、軍に狙われている。息子のヒロトを心から愛している。
    "Hiroto's mother, a club singer. She turned a truth she learned long ago into songs and fights the "
    "military with them. That is why the military is after her. She loves her son Hiroto dearly.",
    # 軍に強い影響力を持つ夢叶財閥の、総帥の娘。ヒロトにフイルムで現実を伝えるが、本心では関わって欲しくないと思っている。
    "Daughter of the head of the Yumekano conglomerate, which holds great sway over the military. She "
    "shows Hiroto the truth on film, but deep down she wishes he would stay out of it.",
    # 青いガーランドを組み立てた本人。口数は少なく頑固者だが、メンテナンス技術は超一流。真美の育ての親で、ヒロト達を様々な局面でサポートする。
    "The man who built the blue Garland. Stubborn and a man of few words, but a top-class mechanic. "
    "Mami's foster father, he backs up Hiroto and his friends at every turn.",
    # 軍事政権下にある現代の総司令官。20年前クーデターを起こし、以来、東京を支配してきた。世界を司るバハムートシステムを完全掌握することを目論んでいる
    "Supreme commander of today's military regime. He staged a coup 20 years ago and has ruled Tokyo "
    "ever since. He plans to seize full control of the Bahamut system that runs the world.",
    # 軍の白いハーガンに乗る女性士官。口は悪いが、優秀なパイロットで、軍に忠誠を誓っている。食べる事が趣味で、戦闘以外では、わりとおっちょこちょい。
    "An officer who pilots the military's white Hargun. Foul-mouthed but a skilled pilot, sworn to "
    "serve the military. She loves to eat, and outside of battle she is rather scatterbrained.",
    # 正宗の祖父で映写技師。古い映画館の持ち主で、普段は個人的な趣味の映画ばかり流している。
    "Masamune's grandfather and a film projectionist. He owns an old movie theater, where he mostly "
    "shows films to suit his own taste.",
    # 立場を利用して、タレントの卵にちょっかいを出したりしている。普段は偉そうにしているが、権力に弱く、意外に小心者。
    "Uses his position to make passes at young hopefuls. He usually acts high and mighty, but he "
    "bows to power and is surprisingly timid.",
    # 由唯が歌っている店のマスター。面倒見が良く、影ながらヒロトを応援している。由唯とは付き合いが長く、ファンであり良き理解者。
    "Owner of the cafe where Yui sings. Caring by nature, he quietly supports Hiroto from the "
    "sidelines. An old friend of Yui's, he is both her fan and her confidant.",
    # ヒロトにアイスを売りつける、陽気な女の子。いつもハイテンションで、夢は世界中の人々にアイスを売りつける事らしい。
    "A cheerful girl who keeps pushing ice cream on Hiroto. Always full of energy, her dream is "
    "apparently to sell ice cream to everyone in the world.",
    # みらの飼っている愛猫。両親が残した忘れ形見で、いつもみらの肩にくっついている。
    "Mira's beloved pet cat, a keepsake left to her by her parents. Always clinging to Mira's shoulder.",
]

MECHA = [["Garland", "Blue Garland", "Hargun", "Hargun Kai", "Type-7 Hargun", "Flagga"],
         ["Armored Carrier", "Type-7 Kai", "Saria's Mech", "Zavrau Tau", "Hargun (Bike Mode)",
          "Type-7 Hargun (Bike Mode)"]]

# Music list: (column, row) -> title. Rows are 64 px bands starting at y 224; columns at x 0 / 976.
MUSIC = {(0, 1): "To Meet the Next Me",            # 次の僕に会うために
         (0, 4): "I Love You More Than Anyone",    # 誰よりも君がすき
         (0, 5): "Your White Moon",                # あなたの白い月
         (1, 0): "Agent of Order",                 # 秩序の代行者
         (1, 1): "Friends",                        # 仲間
         (1, 7): "Pride of the Victor"}            # 勝者の誇り

# ---------------------------------------------------------------- helpers
def slant(lay, k):
    """Shear a text layer to the right (italic). Keeps the baseline position: info bx = x of the text start
    on the baseline, by = baseline y."""
    W, H = lay.size; dw = int(np.ceil(k * H))
    out = lay.transform((W + dw, H), Image.AFFINE, (1, k, -k * H, 0, 1, 0), Image.BICUBIC)
    pad = lay.info["pad"]; by = pad + lay.info["asc"]
    out.info.update(lay.info); out.info["bx"] = pad + k * (H - by); out.info["by"] = by
    return out

def shadowed(lay, off, color, blur=0.0, strength=1.0, grow=0):
    """Text layer with a (soft) drop shadow behind it, offset by off=(dx, dy). Keeps bx/by."""
    a = lay.getchannel("A")
    if grow: a = a.filter(ImageFilter.MaxFilter(2 * grow + 1))
    if blur: a = a.filter(ImageFilter.GaussianBlur(blur))
    if strength != 1.0: a = a.point(lambda v: min(255, int(v * strength)))
    dx, dy = off; m = int(np.ceil(blur * 2)) + grow
    W, H = lay.width + abs(dx) + 2 * m, lay.height + abs(dy) + 2 * m
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sh = Image.new("RGBA", lay.size, tuple(color) + (0,)); sh.putalpha(a)
    ox, oy = m + max(0, -dx), m + max(0, -dy)
    out.alpha_composite(sh, (ox + dx, oy + dy)); out.alpha_composite(lay, (ox, oy))
    out.info.update(lay.info)
    out.info["bx"] = lay.info.get("bx", lay.info["pad"]) + ox
    out.info["by"] = lay.info.get("by", lay.info["pad"] + lay.info["asc"]) + oy
    return out

def place(im, lay, x, y, clip):
    """Paste lay with its text start on the baseline at (x, y), cut to the box clip (x0, y0, x1, y1)."""
    px, py = int(round(x - lay.info["bx"])), int(round(y - lay.info["by"]))
    tmp = Image.new("RGBA", im.size, (0, 0, 0, 0))
    tmp.paste(lay, (px, py))
    x0, y0, x1, y1 = clip
    im.alpha_composite(tmp.crop(clip), (x0, y0))
    return ink(tmp, clip)

def ink(im, box, thr=8):
    a = np.asarray(im)[box[1]:box[3], box[0]:box[2], 3]
    ys, xs = np.where(a > thr)
    if not len(xs): return None
    return xs.min() + box[0], ys.min() + box[1], xs.max() + 1 + box[0], ys.max() + 1 + box[1]

def width(text, fpath, size):
    return ImageFont.truetype(fpath, size).getlength(text)

def fit(text, fpath, size, max_w, narrow=0.8, **kw):
    """Layer at `size`, letters narrowed down to `narrow` to fit max_w, then smaller sizes."""
    for sz in range(size, 9, -1):
        w = width(text, fpath, sz) + 2 * kw.get("stroke", 0)
        if w <= max_w: return pictext.text_layer(text, fpath, sz, **kw)
        if w * narrow <= max_w: return pictext.text_layer(text, fpath, sz, stretch=max_w / w, **kw)
    return pictext.text_layer(text, fpath, 10, **kw)

def wrap(text, fpath, size, max_w):
    words = text.split(); lines = []; cur = ""
    f = ImageFont.truetype(fpath, size)
    for w in words:
        t = (cur + " " + w).strip()
        if f.getlength(t) <= max_w or not cur: cur = t
        else: lines.append(cur); cur = w
    if cur: lines.append(cur)
    return lines

def erase(a, box):
    x0, y0, x1, y1 = box; a[y0:y1, x0:x1] = 0

# ---------------------------------------------------------------- library_01: exit message
def exit_message():
    im = load("library_01.dds"); a = np.asarray(im).copy()
    erase(a, (1316, 1086, 2048, 1186)); im = Image.fromarray(a)
    lay = pictext.text_layer("Exiting the LIBRARY", RODIN, 56, glow=(4, (0, 113, 255), 2.0), max_w=620)
    pictext.put(im, lay, 1649, 1157, "ms")
    return im

# ---------------------------------------------------------------- name plates
def plate_cells():
    cells = []
    for f in ("library_character_00.dds", "library_character_02.dds"):
        for col in range(2):
            for r in range(4): cells.append((f, 768 * col, 1504 + 96 * r))
    cells += [("library_character_04.dds", 0, 752), ("library_character_04.dds", 0, 848)]
    return cells

def plate_name(text):
    lay = pictext.text_layer(text, RODIN, 44, fill=(255, 253, 244, 255), stroke=1,
                             stroke_fill=(255, 253, 244, 255), max_w=640)
    lay = slant(lay, 0.22)
    # dark olive rim + khaki shadow down-right, as the original lettering
    lay = shadowed(lay, (0, 0), (66, 65, 33), grow=1)
    return shadowed(lay, (3, 3), (120, 114, 60), blur=0.6, strength=1.2)

def plate_sub(text):
    lay = pictext.text_layer(text, WIN + "verdanaz.ttf", 19, fill=(255, 255, 255, 255), stretch=1.25)
    lay.info["bx"] = lay.info["pad"] * 1.25; lay.info["by"] = lay.info["pad"] + lay.info["asc"]
    return shadowed(lay, (2, 2), (66, 65, 33), blur=0.5, strength=1.3)

def plates(out):
    for k, (f, x0, y0) in enumerate(plate_cells()):
        im = out.setdefault(f, load(f)); a = np.asarray(im).copy()
        erase(a, (x0, y0, x0 + 768, y0 + 55))                  # big Japanese name above the underline
        for y in range(y0 + 55, y0 + 63):                      # underline rows: rebuild from a clean column
            a[y, x0 + 30:x0 + 744] = a[y, x0 + 744]
        erase(a, (x0, y0 + 63, x0 + 768, y0 + 96))             # small romaji line
        im = Image.fromarray(a)
        place(im, plate_name(NAMES[k]), x0 + 26, y0 + 45, (x0, y0, x0 + 768, y0 + 96))
        if SUBLINE:
            lay = plate_sub(NAMES[k]); w = lay.width
            place(im, lay, x0 + 760 - (w - 2 * lay.info["bx"]), y0 + 86, (x0, y0, x0 + 768, y0 + 96))
        out[f] = im

# ---------------------------------------------------------------- profiles
def prof_cells():
    cells = []
    for f in ("library_character_01.dds", "library_character_03.dds"):
        for col in range(2):
            for r in range(4): cells.append((f, 768 * col, 384 * r))
    cells += [("library_character_04.dds", 1024, 0), ("library_character_04.dds", 1024, 384)]
    return cells

PX, PW = 60, 676          # text start in the cell and the widest line (cell 768 wide)

def profile_lines(text):
    for size in range(34, 22, -1):
        lines = wrap(text, SEMI_I, size, PW)
        if len(lines) <= 6: return size, lines
    raise ValueError("profile too long: " + text)

def profiles(out):
    for k, (f, x0, y0) in enumerate(prof_cells()):
        im = out.setdefault(f, load(f)); a = np.asarray(im).copy()
        erase(a, (x0, y0, x0 + 768, y0 + 384)); im = Image.fromarray(a)
        size, lines = profile_lines(PROFILES[k])
        for i, line in enumerate(lines):
            lay = pictext.text_layer(line, SEMI_I, size, fill=(246, 246, 245, 255))
            lay.info["bx"] = lay.info["pad"]; lay.info["by"] = lay.info["pad"] + lay.info["asc"]
            lay = shadowed(lay, (3, 3), (34, 34, 26), blur=1.6, strength=1.6, grow=1)
            place(im, lay, x0 + PX, y0 + 48 + 64 * i, (x0, y0 + 64 * i, x0 + 768, y0 + 64 * (i + 1)))
        out[f] = im

# ---------------------------------------------------------------- lists (character menu, mecha)
def list_entry(text, max_w):
    lay = fit(text, LIGHT, 44, max_w, narrow=0.78, fill=(252, 255, 251, 255), glow=(1, (64, 224, 3), 2.2))
    lay.info["bx"] = lay.info["pad"] * lay.info["stretch"]; lay.info["by"] = lay.info["pad"] + lay.info["asc"]
    return lay

def draw_list(im, cells):
    """cells: [(x0, y0, w, text)] each 64 high; text starts at x0 + 43, baseline y0 + 46."""
    a = np.asarray(im).copy()
    for x0, y0, w, s in cells: erase(a, (x0, y0, x0 + w, y0 + 64))
    im = Image.fromarray(a)
    for x0, y0, w, s in cells:
        place(im, list_entry(s, w - 43 - 8), x0 + 43, y0 + 46, (x0, y0, x0 + w, y0 + 64))
    return im

def menuname():
    im = load("library_charactor_menuname.dds")
    cells = [(464 * (k // 9), 64 * (k % 9), 464, n) for k, n in enumerate(NAMES)]
    return draw_list(im, cells)

def mechanic():
    im = load("library_mechanic_00.dds")
    cells = [(0, 64 * r, 464, n) for r, n in enumerate(MECHA[0])]
    cells += [(480, 64 * r, 464, n) for r, n in enumerate(MECHA[1])]
    return draw_list(im, cells)

def plain_lists(out):
    """Unused plain name lists (no glow): right column of character_00/02, one row of character_04."""
    def put_plain(im, x, base, s, clip):
        lay = fit(s, LIGHT, 40, clip[2] - x - 4, narrow=0.78, fill=(253, 253, 253, 255), stroke=0)
        lay.info["bx"] = lay.info["pad"] * lay.info["stretch"]; lay.info["by"] = lay.info["pad"] + lay.info["asc"]
        lay = shadowed(lay, (0, 0), (68, 67, 68), grow=1, strength=0.6)
        place(im, lay, x, base, clip)
    for j, f in enumerate(("library_character_00.dds", "library_character_02.dds")):
        im = out[f]; a = np.asarray(im).copy(); erase(a, (1560, 1506, 2048, 2048)); im = Image.fromarray(a)
        for r in range(8):
            put_plain(im, 1576, 1548 + 64 * r, NAMES[8 * j + r], (1560, 1506 + 64 * r, 2048, 1570 + 64 * r))
        out[f] = im
    f = "library_character_04.dds"; im = out[f]; a = np.asarray(im).copy()
    erase(a, (0, 948, 1024, 1004)); im = Image.fromarray(a)
    put_plain(im, 40, 990, NAMES[16], (0, 948, 500, 1004))
    put_plain(im, 550, 990, NAMES[17], (500, 948, 1024, 1004))
    out[f] = im

# ---------------------------------------------------------------- music
def music():
    im = load("library_music_00.dds"); a = np.asarray(im).copy()
    lays = []
    for (col, row), title in MUSIC.items():
        cx0 = 976 * col; cx1 = cx0 + 960; y0 = 224 + 64 * row
        band = a[y0:y0 + 64, cx0:cx1, 3] > 20
        xs = np.where(band.any(0))[0]
        # the note glyph is the first ink run; the title starts after the first gap
        gap = next(i for i in range(len(xs) - 1) if xs[i + 1] - xs[i] > 4)
        note_end = cx0 + xs[gap] + 1; tx = cx0 + xs[gap + 1]
        erase(a, (note_end + 2, y0, cx1, y0 + 64))
        lays.append((tx, y0, cx1, title))
    im = Image.fromarray(a)
    for tx, y0, cx1, title in lays:
        lay = music_layer(title, cx1 - 10 - tx)
        place(im, lay, tx, y0 + 49, (tx - 6, y0, cx1, y0 + 64))
    return im

MUS_SIZE, MUS_WIDE = 40, 1.25     # Segoe UI Semibold widened to match the game's wide English titles

def music_layer(title, max_w):
    kw = dict(fill=(255, 255, 255, 255), stroke=1, stroke_fill=(150, 150, 150, 255), spacing=2)
    for sz in range(MUS_SIZE, 20, -1):
        w = width(title, REG, sz) + 2 + 2 * len(title)
        st = min(MUS_WIDE, max_w / w)
        if st >= 1.0: break
    lay = pictext.text_layer(title, REG, sz, stretch=st, **kw)
    lay.info["bx"] = lay.info["pad"] * st; lay.info["by"] = lay.info["pad"] + lay.info["asc"]
    return lay

# ---------------------------------------------------------------- entry
def pictures():
    out = {}
    out["library_01.dds"] = exit_message()
    plates(out); profiles(out); plain_lists(out)
    out["library_charactor_menuname.dds"] = menuname()
    out["library_mechanic_00.dds"] = mechanic()
    out["library_music_00.dds"] = music()
    return {D + k: v for k, v in out.items()}
