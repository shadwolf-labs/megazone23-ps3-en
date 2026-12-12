# Translation brief (Megazone 23: Aoi Garland, PS3) - for helper translators

You translate the game's Japanese story script into natural, idiomatic English for a fan translation of a game
the user owns. Work only inside this project folder.

## The game
A 2007 adventure/robot-action game set in the Megazone 23 world: Tokyo in the 1980s/2000s is a simulated city
inside a generation ship, controlled by the computer Bahamut; Eve Tokimatsuri is a virtual idol. The hero is
Hiroto Takanaka (20), son of the singer Yui Takanaka, who comes to pilot the blue Garland (a transforming
motorcycle mecha). Friends and allies include Ichiko, Mira, Ayaka, Mami, Masamune, Old Man Oda, Coco, Saria;
B.D. and Shogo are from the anime. The scripts contain Japanese comments (lines starting with `;`) that describe
the scene, the background and who speaks: read them for context.

## Input and output
- Japanese lines: `work/script_ja/<scenario path>.json` - a list of {id, line, speaker, voice, ja}. `speaker` is
  the name plate shown (null = no plate: narration, radio, or a speaker given by the context/voice id prefix:
  hi = Hiroto, ic = Ichiko, mi = Mira, ay = Ayaka, ma = Mami, ui = Yui, ...). The original scene file is
  `work/ipk/<scenario path>` (Shift-JIS): read it for the comments and order.
- Write `script/en/<scenario path>.json`: a JSON object {"0000": "English", "0001": "...", ...} with an entry
  for EVERY id of that file (UTF-8, `ensure_ascii` off is fine). Optional key `"_notes"`: {id: "doubt or
  remark"} for anything the user should check (unclear meaning, name readings, jokes).
- Look at `script/en/scenario/scene_01/1_00.txt.json` (done) for the style.

## Hard rules
- **Fit**: every line must fit the game's 2-line message box. Check each file you write with
  `python -X utf8 -I tools/textfit.py check script/en/<path>.json` and shorten/rephrase until it reports
  `problems: 0`. Roughly 2 x 60 characters at most; long Japanese lines need tight English.
- **Characters**: plain ASCII only, straight quotes ' and ". Ellipsis = three dots `...` (the Japanese `…` / `……`
  / `・・・`). No em dashes (use `--` or rephrase), no curly quotes, no `[` `]` except to keep tags.
- **Tags**: if a Japanese line contains KAG tags like `[emb exp="..."]` (a number or value), keep the tag
  exactly as is in the English at the natural place. Do not add tags.
- **Songs**: do not translate song lyrics. If a line is sung lyrics, put "" (empty) and say so in `_notes`.
- **Names and terms**: exactly as in `docs/GLOSSARY.md`. A name or term not in it: pick the most natural
  English (official English spelling if one exists), use it consistently, and list it in `_notes` of the file
  where it first appears with "NEW TERM: <Japanese> = <English>".
- No honorifics (-san, -chan, -kun, -sama) unless they carry meaning; use first names as the Japanese does
  ("Hiroto"), "Mom" for 母さん, "Gramps"/"Old Man Oda" for 小田じい as fits.
- Keep each character's voice: casual young speech for Hiroto and friends, polite where they are polite, rough
  for soldiers, maid-cafe cutesy where it is. Translate meaning, not word order; keep jokes working in English.
- Sound effects / interjections (うわっ, えっ, ふふ): short English equivalents ("Whoa!", "Huh?", "Heh").
- Japanese full-width numbers become normal digits; 20歳 = "20" or "twenty" as reads best.

## Finish
When all your files are written and every check shows `problems: 0`, reply with: the files done, the number of
lines, all NEW TERMs, and any doubts. Do not edit any other file (not the glossary, not the tools).
