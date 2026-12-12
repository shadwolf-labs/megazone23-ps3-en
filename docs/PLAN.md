# Plan (Megazone 23 PS3) - same milestones as the earlier projects

| # | Milestone | State |
|---|---|---|
| 0 | A good disc image (Redump match) | done 2026-12-11: decrypted copy, identical to Redump 100774 once encrypted |
| 1 | Tools set up: RPCS3 private copy + firmware, EBOOT decrypted + Ghidra, Redump check | done 2026-12-11 (automation, archive, movies still to do) |
| 2 | First English on screen (proof) | done |
| 3 | Test-build builder: archive rebuilt, files grown/moved, image rebuilt | done |
| 4 | Text and picture words: title screen + "Translation by shadwolf-labs", menus, adventure text, pictures | done |
| 5 | Speech: movies MV01-MV20, in-game voice: speech recognition, then subtitles | done |
| 6 | Check every screen in RPCS3 | mostly: story, movies, title, config; not yet battle, save/load, Library |
| 7 | User reviews (two scenes per viewing), fixes | movies reviewed 2026-12-12; user tests on real PS3 |
| 8 | Patch v1.0, GitHub release (ask first) | patch + README ready, local git commit; push/release waits for the user |

## Decisions made by the user
1. Repo: https://github.com/shadwolf-labs/megazone23-ps3-en (2026-12-11). Push only when they say so.
2. Tools approved for download: RPCS3, PS3 firmware, cryptography, Ghidra PS3 add-on (2026-12-11).
3. Release format (2026-12-12): option (a), an xdelta patch against the decrypted disc image (players decrypt
   their Redump copy first). The user will test the final disc on a real PS3.

## Still open (for the user)
- Whole game?; name set (anime's English names: Shogo Yahagi, Eve Tokimatsuri, Garland...).
- If the program (EBOOT.BIN) must change, it has to be re-signed for real hardware (CFW/HEN accept that).
