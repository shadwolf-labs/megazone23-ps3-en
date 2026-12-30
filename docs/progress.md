# Progress (Megazone 23 PS3)

## 2026-12-11 - project set up, first look at the disc
**Finished**
- Read the earlier projects' guides; CLAUDE.md, NOTES.md, docs/ and REVIEW_LOG.md written the same way.
- Disc surveyed: file list, PS3 encryption regions, Redump entry found (disc 100774, with its disc key).

**Learned**
- Our .iso is already decrypted (checksum differs from Redump; contents readable). Good for work.
- Game data: one archive (DATA.IPH index with file names + DATA.IPK zlib data, DDS pictures), 20 PAMF movies,
  the program EBOOT.BIN (signed, must be decrypted to study).

**Next**
- Get the tools (user approval first): RPCS3 (emulator, also decrypts EBOOT.BIN), PS3 firmware, an AES library
  for Python (Redump check), Ghidra PS3 loader. Then: archive extractor, picture survey, text survey, movies.

**Only the user can decide** (docs/PLAN.md "Still open")

## 2026-12-11 (2) - PS3 tools in place
**Finished**
- User: repo github.com/shadwolf-labs/megazone23-ps3-en; tool downloads approved.
- Redump check: our decrypted .iso, re-encrypted with Redump's disc key, matches Redump exactly
  (tools/ps3/disccrypt.py). tools/ps3/iso_extract.py: all disc files in work/disc.
- RPCS3 private copy with firmware 4.93; the game boots invisibly and F12 screenshots work (captures/boot).
- EBOOT.BIN decrypted (RPCS3) and analysed in Ghidra with the PS3 scripts (out/ghidra/mz23.gpr).

**Learned / didn't work**
- The disc's own firmware (1.90) is too old for RPCS3.
- RPCS3's pictures can't be captured from its window (white); its F12 screenshot works.
- Ghidra's .bat can't be run from Git Bash in a folder with spaces: use PowerShell.

**Next**
- RPCS3 automation (tools/run.py for PS3): buttons by messages, F12 screenshots, memory reads (RPCS3 IPC/PINE
  or GDB server: to check), save states.
- Archive DATA.IPH/IPK: extractor (zlib), DDS -> PNG, picture and text survey (where the script lives).
- Movies (PAMF): demux, look for burned-in text; speech recognition on movies and voices (find the Whisper
  setup the other projects used).

## 2026-12-12 - English in the game, script translation running
**Finished**
- Archive tools: extract (tools/ipk.py), rebuild (ipkpack.py), level-9 baseline (ipkbase.py) so the archive keeps
  its size; test builds = patched .iso (tools/build.py, ~3 s). tools/run.py: invisible RPCS3 runs, key presses
  (default keyboard pad), F12 screenshots.
- Proof: English story text shows in the game (captures/t6: whole first scene, word-wrapped).
- Message box measured (font advances, wrap limit); tools/textfit.py wraps and checks English.
- Story script extracted (tools/scriptx.py: 5,096 lines, 96,000 characters); glossary and translation brief
  written; 8 helper agents translating (work/batches.json).
- 2d\ pictures extracted; contact sheets work/sheets/ui_*.png.

**Learned / didn't work**
- KAG's [r], [locate], [eval reline], [font] and Config.tjs margins don't work in this PS3 build (native text box).
- RPCS3 folder boot can't find the archive (case); RPCS3 can hang at the logos now and then: just retry.
- Leaving an RPCS3 running ("keep") blocks the next run: run.py now stops earlier copies it started.

**Next**
- Pictures: name plates, area names, sector titles, pause/save/config/battle/cockpit/library pictures, title
  credit; DDS writer (DXT1/DXT5).
- Battle text box: check width; movies MV01-20: speech; boot warning screen.

## 2026-12-12 (night) - whole script in English, pictures, movies started
**Finished**
- All story text translated (8 helpers, 4,625 lines in 208 files + 114 story choices), every line checked to fit
  the 2-line box (tools/textfit.py); consistency pass (Hiro-pon, Odacchi, Supreme Commander, Atla, Attack
  Points). tools/gen_script.py also handles sentences split over two script lines and the choices.
- Pictures (tools/gen_pictures.py + tools/pics/*.py): name plates, area plates, chapter cards, boot notice,
  pause menu, pop-up messages, controls help, title credit "Translation by shadwolf-labs" (mine); battle +
  config, library (helpers); cockpit (helper still running).
- Proof in the emulator: captures/t7 (English name plates), captures/t8 (auto-play from the start through the
  opening, scene 1_01 and into the cockpit: English text and plates throughout).
- Movies: soundtrack extractor for PS3 PAMF (tools/ps3/pamf_audio.py, LPCM). Whisper (shared install in
  D:\claude\SubtitleEdit-Windows-x64): speech in MV10, MV13, MV14, MV16; songs in MV03, MV04, MV06, MV07.

**Learned / didn't work**
- Matching voice clips against the movie soundtrack (tools/movsync.py) found nothing: the movie voices are
  separate recordings/mixes. Whisper timings are used instead.
- The choice menu draws each [link] as its own bar (~500 screen px), not in the message box.

**For the user to decide (when back)**
- Wrong name plates in the original (several scenes show Hiroto's plate on other people's lines). Kept as is.
- Names: Mai Yumekano (夢叶舞 reading), "Vahla Noir"/"Enou" (ヴァラノワール/エンオウ, a game Ichiko cosplays),
  "Ai-Ai Bee Cafe" (あいあい＠び～カフェ), Saria's Mech, library romaji line removed under the big names.
- Title logo kept in Japanese (it is the logo); say if you want "Blue Garland" added.

**Next**
- Test whether text can be shown over a playing movie (test build t9) -> movie subtitles for MV10/13/14/16.
- Cockpit pictures; full check run t10; review states for the user.

## 2026-12-12 (later) - movie subtitles, ending credits, cockpit pictures, spreadsheet
**Finished**
- Movie subtitles burned into the movies (text from the script can't show over a movie: test t9 showed it
  appears only after the movie ends). New game-independent tools: tools/ps3/pamf_mux.py (rebuilds a PS3 PAMF
  movie around new video, keeps the original sound packets; remuxing the original reproduces its index
  packets exactly) and tools/ps3/pamf_burn.py (draw subtitles, re-encode in the same shape, same file size).
  MV10, MV13, MV14, MV16 done. Proof: captures/t11 (RPCS3 plays MV13 then MV10 with the English subtitles
  and the game carries on to the next movie). Sound in sync: assumed, not yet heard (screenshots only).
- Ending credits (MV06): roll measured (67 px per 30 frames), all 291 Japanese text boxes found, translated by
  a helper (script/en/credits_mv06.json), drawn as English on black boxes that scroll with the roll
  (tools/mv06_credits.py; previews work/movies/mv06/en_*.png). Proof: captures/t13 (RPCS3 plays the whole
  190 s ending with the English credits scrolling in step, no Japanese left visible, then the game goes on).
- Proof of the full build: captures/t12 (all pictures, no test shortcuts; 300 auto-presses from New Game):
  English text, name plates, area plate "Roppongi", and the cockpit screen fully English (menu, AREA,
  route list, SYSTEM "Destination / Are you sure?", information ticker).
- Test discs t1-t11 deleted (replaced by t12 = full game, t13 = ending credits test with a shortcut).
- Cockpit pictures (helper): menu buttons, AREA plates, place lists, route map, Machine Monitor, command
  names and help lines (tools/pics/cockpit.py). New words in docs/GLOSSARY.md.
- script/MZ23_script.xlsx (tools/export_xlsx.py): 5,096 story lines with Japanese and English, choices,
  movie subtitles, credits.
- Test overrides moved from work/mod to work/mod_tests (not in builds any more).

**For the user to decide (when back)**
- Credits: 29 name readings marked uncertain in the Credits sheet of the spreadsheet (column Note), e.g.
  成家義哉 Yoshiya Naruie, K.羽音 K. Hane; song titles "I Love You More Than Anyone" (誰よりも君がすき) and
  "Your White Moon" (あなたの白い月); 製作 "Produced by" / 制作 "Production"; "Arr." for 編曲 (space).
- Cockpit: each menu button shows the English twice (big label + the game's small English subtitle, e.g.
  "Route Select" over "ROUTE SELECT"); 待機タイプ "Standby Type" or "Defense Type"; one help line shortened
  to fit ("Fires large-caliber gunpowder piercing rounds.").

**Learned / didn't work**
- A long ffmpeg -force_key_frames "expr:" formula fails for movies with many GOPs, and x264's qpfile is
  ignored when run from ffmpeg; a plain list of times (just before each GOP start) works.

**Next**
- Check in the emulator the parts auto-play hasn't reached: a battle (message window width, command plates),
  library, configuration, save/load, boot notice (it did not appear on this boot; probably shown only in
  some situations). Title screen credit "Translation by shadwolf-labs" confirmed (captures/t12/b20.png).
- Company logos at boot (Compile Heart, EN Planning) carry small Japanese company names: kept, they are logos. Needs save states or deeper auto-play.
- Listen to one subtitled movie to confirm the sound is still in sync (screenshots can't prove it).

## 2026-12-12 (morning) - full sweep for Japanese text and voice (user asked)
**Finished**
- User decisions: credit readings, song titles and "Standby Type" kept as I had them; cockpit buttons keep
  the English twice.
- Swept all 5,631 archive pictures (contact sheets work/sheets/all, work/sheets/left), all movies (a frame
  every 2 s, work/movscan), disc icons, the program (no Japanese text in it) and every script file.
- Found and fixed: chapter card "- Military Command -" was on the wrong file (card 09 stayed Japanese).
- New English pictures: construction banner, "BREAKING NEWS" street screen, Ayaka's ID card
  (tools/pics/scenery.py). MV04 trailer: 5 Japanese captions covered with English on black boxes.
- Proof: captures/t14 (shortcut test: card, banner, screen, ID card, MV04 captions all English in RPCS3, then
  the game carries on); captures/t15 (full build: boots, title credit, story in English).
- Test discs: t12 deleted (replaced by t15 = full game). Kept: t13 (ending credits test), t14 (picture test).

**Learned / didn't work**
- The first inpaint pass on the ID card left grey smears along her thumb: the fill must not take colour from
  the thumb's outline (fill(..., nosrc=)).
- Changing tools/movie_ass.py makes every movie rebuild (tool timestamps); its timestamp was set back because the
  change (optional layer number) does not alter the other movies' subtitles.

**For the user to decide (when back)**
- Library voice samples: the Library's character pages play 5 voice lines per character (91 in all) with no
  text on screen. These lines are subtitled where they occur in the story; the Library itself has no place for
  text. Options: (a) leave as is (recommended for now: it is a bonus gallery and every line is subtitled in the
  story); (b) I try adding a caption panel to each character page (layout files only, untested whether the
  game's layout system allows a per-voice caption; may need several test discs).
- Shop signs in the street backgrounds (e.g. 中山, 激安, bike shop posters) are left in Japanese as scenery.

**Next**
- Emulator checks auto-play hasn't reached: a battle, library, configuration, save/load, boot notice.
- Listen to one subtitled movie for sound sync.

## 2026-12-12 (later) - v1.0 release preparation
**Finished**
- User: movies reviewed ("great"), Library voice samples stay without text, patch format (a) = xdelta against
  the decrypted image; they will test on a real PS3 later.
- Archive now packed in place (unchanged files keep their place): patch 402 MB instead of 1.5 GB.
- Text speed labels shortened to Slow / Mid / Fast / Max ("Normal"/"Instant" were cut by the brackets).
- test_v1.0/MZ23_v1.0.iso = release disc (checked in RPCS3: boot, title, story, config screens; captures/v10,
  v10m, v10c, rd1, rd2). Patch + README.txt in work/release/, verified by applying it to the original.
- README.md with 4 screenshots, .gitignore, first local git commit (not pushed).
- Test discs t13, t14, t15, rev_movies deleted (replaced by v1.0).

**Learned**
- RPCS3's "Screenshot saved" pop-up shows in the next shot if taken within ~5 s: space README shots 7+ s apart.
- The Library menu item is locked on a fresh save, so it can't be checked without a cleared save.

**For the user**
- Go-ahead to push to GitHub and publish the v1.0 release (patch is 402 MB; GitHub allows up to 2 GB per file).
- The game's name in the PS3 system menu (PARAM.SFO) is still Japanese: keep, or change to English?

**Next**
- Battle, save/load and Library screens not yet seen in the emulator (pictures translated, unverified).

## 2026-12-12 - patch size: can movie subtitles be live instead of burned in?
- User finds the 402 MB patch too big and does not want lower-quality movies.
- Test ovl (captures/ovl): nothing the game draws stays on screen while a movie plays, so the script can't
  overlay subtitles. Live subtitles = adding drawing code to the program's movie player (big, uncertain).
- Fix kept: tools/ps3/pamf_mux.py no longer fails when a packet would leave a 1-5 byte gap; pamf_burn has an
  optional crf= (not used).
- Waiting on the user: (a) re-encode only the subtitled seconds (rest of each movie byte-identical), credits
  movie still ~277 MB; (b) same, credits left Japanese (~20-30 MB patch); (c) try the program change.
- User (2026-12-12): keep the 125 MB patch (full re-encode of MV04/10/13/14/16, credits original); no partial
  re-encode. work/release/ holds the 125 MB v1.0 patch + README.txt; test_v1.0 = matching disc.
- Still for the user: go-ahead to push to GitHub and publish v1.0 (or after their real-PS3 test); PS3 menu
  name (PARAM.SFO) Japanese or English.

## 2026-12-12 - v1.0 published (user: "publish now")
- Pushed to github.com/shadwolf-labs/megazone23-ps3-en (main) and released v1.0 with the 125 MB patch +
  README.txt; the uploaded patch was downloaded again and is byte-identical.
- Next: user's real-PS3 test of test_v1.0/MZ23_v1.0.iso (battle, save/load, Library, movies); fixes -> v1.0.1.
- Open: PS3 menu name (PARAM.SFO) Japanese or English.
- v1.0.1 (2026-12-12): PS3 menu name English (checked: RPCS3 log "Title: Megazone 23: Aoi Garland", game boots).
  Patch work/release/...v1.0.1.xdelta, disc test_v1.0.1 (test_v1.0 deleted). Published as Latest (user), upload verified.
- Next: user tests test_v1.0.1 on a real PS3; fixes -> v1.0.2.

## 2026-12-12 - cleanup (user asked)
- Deleted (13 GB): old test discs test_base/test_cal, temporary build files, credits-movie work files (frames,
  burned MV06 - rebuildable with MV06_CREDITS=1; items.json + overlay.png kept), movie encode intermediates and
  audio, survey sheets/frames/previews, decoded voice clips, the v1.0 patch (on GitHub), old test screenshots
  (kept: t14, ovl, v10*, rd1/rd2, v101 as proof).
- Kept: original .iso, test_v1.0.1, work/disc + ipk + base + movies/burn + script_ja + eboot (needed to build),
  captures/rpcs3, dl/ and devtools/ (installers, Ghidra: re-download would need asking).
- Checked: a fresh build after cleanup is byte-identical to v1.0.1 (MD5 5eeaa8d9...).

## 2026-12-24 - live subtitles over the original movies (user asked: no re-encoded movies)
**Finished**
- The game program now draws the movie subtitles itself (tools/eboot_subs.py, details in NOTES.md); all movies stay
  identical to the original disc. Patch 14.3 MB instead of 125 MB (measured, not released). Build: `build.py NAME` (now the default).
- Checked in RPCS3: MV04/10/13/14/16 (captures/ls1, ls2, ck_ls1: right frame, place and text, tools/subsync.py);
  skip and replay in mid-subtitle; 480p and 1080p (subtitles right in all shots taken; some later shots missed).
- Movie picture stood still for seconds in some runs with screenshots; also once with the original program
  (captures/ck_ls0). Hands-off runs f1_ls0 (original) and f2_ls1 (ours): 7 movies each, same timing, no freeze.
- User tested test_ps3test on a real PS3 with CFW (2026-12-24): starts, "everything's fine and looks good".
**Not checked**
- HEN, other CFW versions. The program's header signature is not renewed. If it does not start: re-sign
  (needs the curve data or a signing tool: ask the user before downloading).
**Next**
- v1.0.2 published 2026-12-24 (user: "publish now"); disc test_v1.0.2. Next: user reports on battles, save/load, Library.
- Older test discs deleted (user asked); the original .iso and test_v1.0.2 kept.

## 2026-12-24 (later) - catch-up, state checked (nothing in the game changed)
- GitHub v1.0.2 now has the small patch (11,463,303 bytes, SHA-256 7687d9d0..., same as in "Small patches").
  work/release/ still holds the older 14.3 MB v1.0.2 patch (and v1.0.1): out of date, don't upload.
- tools/release.py still uses the old vcdiff.py matching: make it call tools/smallpatch.py before the next release.
- Local git is one commit behind GitHub (README edit): pull before the next push. CLAUDE.md and tools/smallpatch.py
  are not committed yet. No open issues on GitHub.
- Next: unchanged - user's reports on battles, save/load, Library (not yet seen running in English).
