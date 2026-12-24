# Megazone 23: Aoi Garland (PS3, Japan, BLJM-60037) - technical notes

Findings from the first look (2026-12-11); everything here was checked on the disc unless marked "guess".

## The image (read-only, never modified)
- `Megazone 23 - Aoi Garland (Japan).iso`: 2,760,441,856 bytes (1,347,872 sectors of 2048), BD-25.
  CRC32 4BD2C518, MD5 11466589bb8285244fd6d6e81a032d0b, SHA-1 891071ba9f1e3995e27b8cc126a3274d6bbfba70.
- **It is a decrypted copy of the Redump image.** Checked 2026-12-11: encrypted with the disc key
  (tools/ps3/disccrypt.py hash) it gives exactly Redump's CRC32/MD5/SHA-1. So we work on the decrypted copy and
  can still make the release against the Redump image. Redump disc 100774
  (http://redump.org/disc/100774/, version 01.02): same size, CRC32 2ea56ffa, MD5
  84b64645c21c9e3d43d3da9d90edf5bb, SHA-1 37019cc09110f03e236af9606d032fba5e5d2072, Disc Key
  4B9F872DE3A14CCDD228F348047CF7A5. Encryption: AES-128-CBC per 2048-byte sector, key = disc key, IV = 12 zero
  bytes + sector number (big-endian), only inside the encrypted region.
- PS3 region table (sector 0): plain 0-3103, "encrypted" 3104-1216767, plain 1216768-1347871.
  Sector 1 (0x800): "PlayStation3", BLJM-60037. ISO9660 volume label PS3VOLUME_MZ.

## Disc files
| LBA | Size | File |
|---|---|---|
| 481 | 976 | PS3_GAME/PARAM.SFO |
| 676052 | 2.9 MB | PS3_GAME/USRDIR/EBOOT.BIN (SELF, "SCE" header: signed/encrypted program) |
| 677459 | 861 KB | USRDIR/DATA_P/DATA.IPH (archive index) |
| 677880 + 1202167 | 1,073,739,776 + 29,894,700 | USRDIR/DATA_P/DATA.IPK (archive data, a two-extent ISO file) |
| 5083-659297 | 1.4 GB | USRDIR/DATA_P/PAMF/*.PAM: 4 logos + MV01-MV20 (PAMF movies, "PAMF0041") |
| 3104-4896 | | USRDIR/DATA_P/SAVE/MZ23_GAME, MZ23_SYS (save icons/pictures) |
| 1216768 | 256 MB | PS3_UPDATE/PS3UPDAT.PUP (system update shipped on the disc) |
Also ICON0.PNG, ICON1.PAM, PIC0-2.PNG, SND0.AT3, PS3LOGO.DAT in PS3_GAME.

## Archive DATA.IPH / DATA.IPK (tools/ipk.py, ipkpack.py, ipkbase.py)
- IPH: "IPK1", u32 0x10, u32 count (10,767), u32 = IPK file size; then count entries of 0x50 bytes:
  name[0x40] (cp932, backslashes), u32 flags (3 = zlib, 0 = stored), u32 stored size, u32 offset, u32 real
  size (all little-endian). Data in IPK aligned to 16, in index order. Game opens /dev_bdvd/.../data_p/data.ipk.
- Contents (5.2 GB unpacked): 5,631 DDS (DXT1/DXT5), 4,408 MSF sounds (sound\...), 205 .ks + 173 .txt KAG
  scripts (scenario\), 22 .tjs (system\), 193 csv (layout only, no visible Japanese), fonts
  (FOT-NewRodinPro-B.otf, FOT-KleePro-DB.otf, msgothic.ttc), shaders, 3d models.
- Rebuild of the unchanged index/archive is byte-identical. All zlib entries recompressed at level 9 save 14.5 MB
  (work/base = baseline) -> the translated archive is padded back to the original size and written over the
  original in the .iso: same sectors, no ISO9660/Joliet/UDF change (the disc carries all three).

## Engine: KiriKiri/KAG scripts, native text box
- Scenario = KAG3 scripts in Shift-JIS (scenario\first.ks macros, mainsequence.txt order, scene_0N\*.txt story,
  scene_0S side stories, battle\*.ks). Story line pattern: [Speaker macro] [voice storage=xx0000] [cm] TEXT [l][r].
  Speaker macros draw a clip of 2d\system\adv\adv_charaname.dds (320x32) at (0,424) = name plates are pictures.
- The system\*.tjs files look like the PC KAG3 ones, but the PS3 draws the message box natively: Config.tjs
  margins have no effect; in text, [r] / [locate] / [eval reline] / [font size] do not do what KAG does (the text
  before them vanishes; font size ignored).
- Native box (tests t1-t6, captures/): internal 960x540 (screen 1280x720 = x1.333), font NewRodin-B. Wraps
  letter by letter, 2 lines, text beyond 2 lines is dropped. Spaces are drawn (also at the start of line 2).
  Per-character advances measured (tools/data/adv_screen.json, screen px; tests captures/cal); a character stays
  on line 1 while the pen is <= R, R between 1011.5 and 1014.3 screen px from the text start (x 135).
- Word wrap = tools/textfit.py pads line 1 with spaces so the next word's first letter overflows (margins
  1.5 px each side). Checked in the game: scene 1_00 all lines wrap at word boundaries (captures/t6).
- Pad: RPCS3 keyboard pad; Cross = OK in this game; presses shorter than ~0.3 s are missed.
- Title menu already in English (NEW GAME / CONTINUE / LIBRARY / CONFIGURATION); boot warning (お願い) is Japanese.


## Program (EBOOT.BIN)
- Signed SELF; decrypted with `rpcs3.exe --decrypt` -> work/eboot/EBOOT.elf (2,878,952 bytes). PPU hash
  PPU-f27500cf144dc7ff1a4dc6f26a3b4a92f601b2b9; two SPU programs inside.
- Ghidra project out/ghidra/mz23.gpr (tools/re_ghidra.sh; run its two commands from PowerShell: paths with spaces
  break the .bat from Git Bash). Language PowerPC:BE:64:A2ALT-32addr, clienthax Ps3GhidraScripts (dl/ghidra_ps3:
  imports/exports named from NIDs, TOC set, syscalls). Our Ghidra copy devtools/ghidra_12.1.4_PUBLIC has the
  add-on's required change (r2 "unaffected" in ppc_64_32.cspec).

## RPCS3 (captures/rpcs3, private copy, build 0.0.44-20769)
- Firmware 4.93 installed (Sony's current PUP, dl/firmware; the disc's own PS3UPDAT.PUP is 1.90, too old).
- Boots the decrypted .iso directly: `rpcs3.exe --no-gui IMAGE.iso`, run on the hidden desktop
  "megazone_capture" (tools/capture/hidden_desktop.py). First boot compiles the game (~3 minutes at 116 fps on
  a loading screen), then runs at 30 fps.
- Screenshots: window captures (tools/capture/winshot.py) come out white (Vulkan). Use RPCS3's own F12 (posted
  to the game window as WM_KEYDOWN 0x7B): saves 1280x720 PNG to captures/rpcs3/screenshots/BLJM60037/.
- Dialogs: GuiConfigs/CurrentSettings.ini [main_window] infoBoxEnabledWelcome=false,
  infoBoxEnabledInstallPUP=false. Clicks by message: winshot.click(hwnd, x, y) on client coordinates; make the
  Python process DPI-aware (winshot does) or coordinates/screenshots are scaled.
- First screen seen (captures/boot/first_screen.png): a logo/copyright screen animating in.

## Movies (DATA_P/PAMF/*.PAM, separate ISO files)
- PAMF0041: 2048-byte header + MPEG-2 program stream. Header (big-endian): 0x0C data size in 2048-byte
  sectors; 0x58/0x78 start PTS (90000 = 1 s), 0x5C/0x7C end PTS; stream table: video 0xE0 (H.264 High@4.1
  1280x720 29.97, 0x88 level byte 0x29), audio private stream 0xBD sub-stream 0x40 = LPCM. No entry-point map.
  Packets: 0xE0 video, 0xBD audio, plus 0xBB/0xBE/0xBF (system header, padding, private 2 ~1 per second).
- Audio LPCM: 4-byte private header then 16-bit big-endian stereo 48 kHz (tools/ps3/pamf_audio.py).
  ffmpeg reads the video with `-f mpeg -skip_initial_bytes 2048` but does not see the audio.
- Played from scripts: [playvideo storage="mvNN.avi"] then [wv] (wait for the end). Which movie where:
  grep playvideo in scenario/. Speech (Whisper): MV10 (Hiroto), MV13/MV14 (enemy radio), MV16 (Saria).
  Songs: MV01, MV03, MV04, MV06 (ending song + Japanese staff credits scroll), MV07/MV20 (opening "Fake",
  English design text only). MV02 = footage of the 1985 OVA (no speech). The voice clips named in script
  comments for MV08 (hi1617-1620) are not in the movie.
- Text from the script can NOT be shown over a movie: [playvideo]+[wv] blocks, anything after it appears once
  the movie has ended (test t9). So subtitles are burned into the movie pictures.
- Pictures and message text already on screen are NOT shown over a playing movie either (test ovl, 2026-12-12:
  a character picture and a text line shown before [playvideo] vanish while the movie plays and come back
  after). Live subtitles would need new drawing code inside the program's movie player (EBOOT change).
- Pack layout (all packs exactly 2048 bytes, mux rate constant in the pack header): a GOP starts a pack with
  [0xBB system header][0xBF GOP index][0xE0 PES with PTS+DTS+extension]; GOP index = 01 E0, u16 x4 = index (from
  the GOP's first pack, 0-based, audio packs counted) of the pack holding the last byte of the 1st..4th picture,
  4 zero bytes, u16 2+4n, u16 n pictures, n x u32 (0x800000 | picture size from its access unit delimiter).
  Other video packs: one 0xE0 PES without timestamps, except the PES where GOP frame 16, 32.. starts gets its
  PTS/DTS (PTS = DTS + 6006). The last video pack of a GOP is filled up with a 0xBE padding PES. Audio packs
  are one 0xBD PES each. GOPs of ~22-30 frames, I and P frames only (no B), 4 slices per frame, 2 refs, NAL HRD.
- SCR: video packs advance by one pack at the mux rate (9216 ticks of 27 MHz); audio packs are paced by their
  own timing (about 1 s ahead of their PTS) and video waits behind them. tools/ps3/pamf_mux.py rebuilds a movie
  from new H.264 + the original audio packs (audio keeps its SCR; video packs are delayed only if the video
  buffer would exceed the original's peak; refuses if a frame would arrive after its decode time). Remuxing
  the original video reproduces the GOP index packets exactly. tools/ps3/pamf_burn.py = decode, draw
  .ass subtitles (and/or a moving picture), re-encode with x264 in the same shape, remux, pad to the original
  file size (written in place on the disc, file system unchanged). Checked in RPCS3 (t11, MV13 and MV10).
- MV06 credits: the roll scrolls 67 px per 30 frames from frame 913 (first line enters at the bottom; roll row
  Y is at screen y = Y - 67/30*(n-932)) and stops at frame 5541 (the (c)2007 line). work/movies/mv06/items.json
  = Japanese text boxes in roll coordinates (strip built from all frames); tools/mv06_credits.py draws black
  boxes + English (script/en/credits_mv06.json) on one tall picture that ffmpeg slides at the same speed.

## Picture and voice sweep (2026-12-12)
- Chapter cards 2d/system/adv/sector_title_NN.dds: macros st01..st09 in scenario/first.ks; 08 = English
  "MEGAZONE23 EVE." card, 09 = 「―軍司令部―」 (scenes 1_06c, 2_03, 3_02, 4_08).
- Scenery with story text: script/bg/bg_019_a/b (MDC TV banner), bg_023_a/b (ニュース速報 screen), script/event/ev019
  (ID card, tilted ~32 deg). script/battle/* (4,980 frames, 269 sequences), chara, bt_test, 3d textures: no text.
- The program plays 91 voice clips itself (Library character pages, 5 per character; list work/voice_eboot.txt);
  all other voices come from [voice storage=..] in the scripts (macro "voice" is empty: the engine plays it).
- xx0001/0002/0008 = laughter / applause / clapping sound effects played via [voice]; xx0003-0019 unused.
- MV04 (trailer, scene 3_03e) has burned-in Japanese captions at 6.9-8.7, 11.4-13.0, 30.0-33.5, 33.5-37.0
  (REAL logo subtitle), 37.1-39.6 s.

## Live movie subtitles (2026-12-24, tools/eboot_subs.py)
- Movies are played with Sony's cellSail; the game draws every frame itself: FUN_0005b798 gets the frame
  (cellSailGraphicsAdapterGetFrame) and calls FUN_000b8024 (used only for movies) = one textured quad, then an
  optional second quad with transparency (the save icon). Player object: pointer at 0x101f9c80; +0x04 name
  ("mv10.pam", std::string, length limit at +0x18), +0x538 state (7 = playing, 0xb = finished), +0x550 = 1 asks to
  skip (accepted after 1.5 s), +0x552 skip buttons, +0x658 u64 time in microseconds, +0x684 frame buffer.
- Our branch: 0xb8390 (cmpdi cr7,r22,0 -> bl 0x2525c0), the only original instruction changed. The routine and
  the packed pictures sit in the empty padding after program segments 0 and 1 (file size unchanged; 53,464 of
  55,872 and 22,530 of 55,040 bytes used). Free space for about 35 KB more of subtitles.
- Frame buffer: 32 MB of video memory reserved per movie, 4 x 0x384000 used (measured); the subtitle picture goes to
  +0x1f00000. Video heap during movies: 123 MB of 243 MB free.
- Drawing: FUN_0005553c(ctx, CellGcmTexture*) bind, 0x20c944 filter, 0x20ddb8 vertex constants (0 = position matrix,
  4 = texture matrix), 0x20cee0(ctx, 6, 0, 4) quad; ctx = *(0x100f9c48). Position is taken from the movie's own
  matrix, so it follows any output size (the disc supports 480p, 720p, 1080p).
- Container: tools/ps3/selfpack.py puts the changed program back into the original EBOOT.BIN container (same
  keys, same size; repacking the unchanged program gives the original file). The header signature is NOT renewed yet:
  RPCS3 ignores it, a real PS3 may not. RPCS3 refuses a disc whose EBOOT.BIN is a plain ELF ("encrypted").
- Test tools: tools/movmon.py (shots/keys/skip at exact movie times), subsync.py (compares shots with the movie
  frame + expected subtitle), vmem.py (video memory), patchsize.py (patch size per file, 2 s), peek.py.
