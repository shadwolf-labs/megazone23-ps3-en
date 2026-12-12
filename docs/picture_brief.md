# Picture brief (helpers redrawing game pictures in English)

Project: C:\Users\Tim\Downloads\claude\Megazone 23 PS3 - English fan translation of the PS3 game Megazone 23:
Aoi Garland (owned by the user). Read CLAUDE.md (rules), docs/GLOSSARY.md (names/terms: use exactly these),
and look at tools/gen_pictures.py (finished examples: name plates, area plates, pause menu, pop-up messages,
controls help) and tools/pictext.py (text drawing helpers).

## Your job
Redraw the pictures of your area with English instead of Japanese, in a new module `tools/pics/<area>.py`
(only that file; do not edit other tools). The module defines `pictures()` returning
{archive path with forward slashes, e.g. "2d/system/cockpit/cockpit_02.dds": PIL RGBA Image of the SAME size}.
tools/gen_pictures.py picks it up automatically and saves the DDS in the original format.
Originals: work/ipk/<archive path> (DXT1/DXT5 DDS, Pillow opens them). Contact sheets: work/sheets/ui_*.png.

## How the game uses pictures
Screens are laid out by CSV files next to the pictures (work/ipk/2d/system/<area>/*.csv). A line like
`texex+,0,0,DESTX,DESTY,W,H,1,A,R,G,B,SRCX,SRCY,W,H,2d/system/.../file.dds,...` draws the rectangle
(SRCX,SRCY,W,H) of the picture at screen position (DESTX,DESTY) in 1920x1080 space. So each word/label is cut
from its own rectangle: your English must stay INSIDE the same rectangle (collect them from the CSVs; draw them
on a copy to check). Several entries may share or overlap rectangles. Some pictures are also used from the KAG
scripts (work/ipk/scenario, Shift-JIS) with clipleft/cliptop/clipwidth/clipheight.

## Style rules
- Match the original look: same colours, outline/glow, alignment (left/centred as the original), similar
  letter height. Game font: work/ipk/font/FOT-NewRodinPro-B.otf (the original UI font); Latin-only labels
  may already exist in the picture in English (e.g. "ROUTE SELECT") - keep those.
- Erase Japanese cleanly: transparent areas -> transparent; on a coloured/gradient bar rebuild the background
  (copy a clean column/row of the same bar, or take a median of several cells as in gen_pictures.area_blank).
- If English does not fit, narrow the letters (pictext.text_layer(..., stretch=0.7..1)) or shrink a little,
  or use a shorter wording; never draw outside the rectangle. Keep repeated variants (normal/highlighted
  colours) identical except for the colour.
- Plain ASCII only. Pictures that are scenery (shop signs, backgrounds) are left alone.
- Translate descriptive sentences naturally and concisely; game terms from the glossary (battle words table).

## Check your work
`python -X utf8 tools/gen_pictures.py` writes previews of every picture to work/pic_en/<name>.png: look at
them (Read the PNG) and compare with the original, zoomed in. Also draw the CSV rectangles over your result to
prove the text stays inside. Do not build disc images or run the emulator (the main session does that).

## Report
When done: list the pictures done, any picture left Japanese and why, new terms, doubts.
