# Decisions taken while working unattended (Megazone 23 PS3)

The earlier projects' decisions (Gatchaman PS2, Harlock PS2, Yamato PS2 game 4, Cosmowarrior Zero) carry over
unless listed here. Each says how to reverse it.

1. **No git until the translation is finished**, as the newest projects (Cosmowarrior Zero, Tatsunoko Fight).
   Reverse: git init now.
2. **Tools (approved by the user 2026-12-11)**: RPCS3 build 0.0.44-20769 (SHA-256 checked) in captures/rpcs3;
   PS3 firmware 4.93 from Sony's update server (dl/firmware); Python `cryptography` 51 and `py7zr`; clienthax
   Ps3GhidraScripts (dl/ghidra_ps3, commit ea29835). Reverse: delete those folders / pip uninstall.
3. **Own Ghidra copy in devtools/** (copied from ..\Space Griffon\tools\ext), because the PS3 add-on needs one
   change inside Ghidra (r2 in ppc_64_32.cspec); the shared copy stays untouched. JDK used from Space Griffon.
   Reverse: delete devtools/.
4. **Work from the decrypted .iso** (proved identical to Redump once encrypted). Reverse: n/a.
5. **Test builds are .iso images** (test_NAME/MZ23_NAME.iso = original + archive rewritten in place). RPCS3's
   folder boot fails (the game asks for lower-case data_p/data.ipk). Reverse: n/a.
6. **Names and terms (docs/GLOSSARY.md)** chosen without the user: anime English names (Shogo Yahagi, Eve
   Tokimatsuri, Yui Takanaka, B.D., Garland, Bahamut), our romanization for the game's own cast (Hiroto, Ichiko,
   Mira, Ayaka, Mami, Masamune, Saria, Coco, Myu, Old Man Oda), "Hargun" for ハーガン, "Level 86" for ８６層,
   no honorifics. Reverse: edit the glossary and replace in script/en.
7. **Story text translated by 8 helper agents** (docs/translation_brief.md, batches in work/batches.json), each
   file checked with tools/textfit.py. Scene 1_00 translated by me as the style example. Reverse: edit
   script/en/*.json.
8. **Word wrap by space padding** (tools/textfit.py), because the game's own wrap splits words and [r] does not
   work. Lines that can't fit 2 lines are rejected by the checker and must be shortened. Reverse: none needed.
9. **Consistency choices after the helpers' batches** (2026-12-12): ヒロぽん = Hiro-pon, おだっち = Odacchi,
   総司令 = Supreme Commander, アトラ(ビジョン) = Atla (Vision), as the billboard picture spells it - the game spoofs real names (アルタ -> アトラ, a
   "HONDE SUZAKI" bike shop), so the spoof is kept. "cafe" without accent (the font has no é). 夢叶舞 = Mai
   Yumekano (reading guessed). Masamune is "Oda" when friends use his surname (separate from "Old Man Oda").
   Reverse: search/replace in script/en.
10. **Wrong name plates in the original scripts are kept** (several scenes show e.g. Hiroto's plate on Mira's
   lines; the helpers translated by voice). Changing plates is a fix of the original, not translation; the
   user can decide (progress.md). Reverse: n/a.
11. **Pictures**: English drawn in the game's own font (NewRodin Pro B) in the original colours; rectangles
   used by the layout CSVs are respected (text narrowed where needed). Chapter cards: "Sector.N" kept, title in
   widened Arial. Title screen: copyright moved up 18 px, "Translation by shadwolf-labs" under it.
   Scenery signs left as they are. Reverse: remove entries in tools/gen_pictures.py / tools/pics/.
12. **Developer-only files left Japanese** (battle_macro_pg.ks: programmer notes, never loaded).
13. **Movie subtitles are burned into the movie files** (2026-12-12): text drawn by the script only shows after a
   movie ends (test t9). MV10/13/14/16 are re-encoded with white subtitles (outline + shadow, bottom centre,
   Arial 40 at 720p) and remuxed with the original audio, same file size, same place on the disc
   (tools/gen_movies.py). Reverse: NO_MOVIES=1 when building leaves all movies original.
14. **MV06 ending credits in English on black boxes** (as in Yamato): each Japanese credit line gets a black box
   with the English in the game's font, scrolling with the roll. Logos, the (c) line, Latin names ("iv") and
   「MEGAZONE23」 are left as they are. Person names in Western order, Hepburn without macrons; uncertain
   readings are marked "note" in script/en/credits_mv06.json. Reverse: NO_CREDITS=1, or delete that file.

15. **Full sweep for Japanese text (2026-12-12, after the user asked)**: every picture in the archive (5,631),
   every movie (a frame every 2 s), the disc's own pictures and all script files were checked. Results:
   - Fixed: chapter card 09 「―軍司令部―」 was still Japanese ("- Military Command -" had been put on card 08,
     which is the English "MEGAZONE23 EVE." card; card 08 is now original again).
   - Story text painted into scenery is translated (tools/pics/scenery.py): construction banner "MDC TV / Site of
     New Headquarters" (bg_019 a/b), street screen "BREAKING NEWS" (bg_023 a/b), Ayaka's staff ID card (ev019).
   - Ordinary shop signs and adverts in street scenes stay as drawn (scenery, like the anime's Tokyo), as do
     the road sign in the 1985 OVA footage (MV02), company logos at boot, and the title logo.
   - Unused developer pictures stay Japanese (2d/Test2 "under development", bt_test/damege, library mock-ups
     library_character/mechanic/music/scene.dds: never loaded by the scripts or the program).
   - MV04 (the trailer shown in scene 3_03e) has 5 Japanese captions burned in: covered by black boxes with
     English (script/en/movies.json "mv04"). The faint, blurred Japanese words drifting behind the captions are
     decoration and stay. Reverse: delete "mv04" from movies.json.
   Reverse for the pictures: delete tools/pics/scenery.py.
16. **Voice check (2026-12-12)**: every [voice] in the scripts is followed by its English text (ellipsis-only
   lines are sighs/pauses). The three clips played without text (xx0001/0002/0008) are sound effects (laughter,
   applause, clapping) per the script comments and speech recognition: no subtitle. Short battle movies
   (MV08/09/11/12/15/17/18/19): two recognition runs gave only typical noise hallucinations that disagree, so
   they are taken as having no speech (not listened to). Library voice samples: see progress.md (user decision).
17. **Archive packed in place for a small patch (2026-12-12)**: tools/ipkpack.pack_inplace keeps every unchanged
   file at its original offset with its original bytes; changed files go back into their own slot when they fit,
   the rest (86) into free space left in other slots (no file needed recompressing). Patch 402 MB instead of
   1.5 GB (the old packer recompressed the whole 1.1 GB archive). Every file was read back and compared; tested
   in RPCS3 (story, pictures, movies, config). Reverse: build.py back to ipkpack.pack(..., pad_to=...).
18. **Text speed labels "Slow / Mid / Fast / Max"** (were Slow / Normal / Fast / Instant): the selection
   brackets are a fixed picture with 83 px inside; "Normal" and "Instant" were cut off. Reverse: VALUES in
   tools/pics/config.py.
19. **Release = xdelta against the decrypted image** (user, 2026-12-12, option a). tools/release.py, tools/vcdiff.py
   (from the Harlock PS2 project, made streaming/numpy-fast). Patch + README.txt in work/release/.
20. **Ending credits (MV06) left Japanese** (user, 2026-12-12): the English credits meant re-encoding the whole
   3-minute movie (277 MB of the 402 MB patch). Patch now 125 MB. Live subtitles over movies are impossible
   without new program code (test ovl). The English credit list stays in script/en/credits_mv06.json.
   Reverse: build with MV06_CREDITS=1 (tools/gen_movies.py).
21. **PS3 menu name in English** (user, 2026-12-12): PARAM.SFO TITLE = "Megazone 23: Aoi Garland" (tools/ps3/sfo.py,
   set in tools/build.py). v1.0.1. Reverse: remove the PARAM.SFO lines in build.py.
22. **Movie subtitles drawn by the game program instead of burned in** (user, 2026-12-24; replaces 13): movies are the
   original files, EBOOT.BIN is changed (tools/eboot_subs.py). Reverse: `build.py NAME --burned-movies`.
