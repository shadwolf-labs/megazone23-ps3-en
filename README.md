# Megazone 23: Aoi Garland (PlayStation 3) — English Translation

An English fan translation of *Megazone 23: Aoi Garland* (メガゾーン２３ 青いガーランド, Sega 2007, BLJM-60037) for
the Sony PlayStation 3, by **shadwolf-labs**. A story game set in the world of the *Megazone 23* anime: an
illustrated adventure with voiced scenes, anime movies and Garland battles.

**Current version: 1.0.2** (movie subtitles are now drawn by the game over the original, untouched movies; the patch is
11.5 MB instead of 125 MB). Download it from [Releases](../../releases/latest).

## Screenshots

![Title screen](screenshots/title.png)
![Story](screenshots/story.png)
![Story](screenshots/story2.png)
![Configuration](screenshots/config.png)

## Translated

- The title screen and "Translation by shadwolf-labs"; the game's name in the PS3 menu
- The whole story: every line of dialogue and narration, name plates, place names, choices
- Menus and screens: configuration, save/load, the Library, the battle and cockpit displays, help lines
- Chapter cards, and story text painted into pictures (a banner, a street screen, an ID card)
- Movies: subtitles for all spoken dialogue, shown over the original movies; English captions on the trailer

Names follow the anime's English releases where they exist (Shogo Yahagi, Eve Tokimatsuri, B.D., Garland,
Bahamut ...). Song lyrics are not subtitled.

## Patching

The patch applies to the **decrypted** image of the Redump disc ([redump.org disc 100774](http://redump.org/disc/100774/)).

1. Decrypt your Redump `.iso` with its disc key (for example with PS3Dec):
   disc key `4B9F872DE3A14CCDD228F348047CF7A5`.

   | Redump image (encrypted) | Size | CRC32 | MD5 |
   |---|---|---|---|
   | `Megazone 23 - Aoi Garland (Japan).iso` | 2,760,441,856 | 2EA56FFA | 84b64645c21c9e3d43d3da9d90edf5bb |

   Decrypted, it must be:

   | CRC32 | MD5 | SHA-1 |
   |---|---|---|
   | 4BD2C518 | 11466589bb8285244fd6d6e81a032d0b | 891071ba9f1e3995e27b8cc126a3274d6bbfba70 |

2. Apply `Megazone.23.Aoi.Garland.English.v1.0.2.xdelta` to the decrypted image with
   [Delta Patcher](https://github.com/marco-calautti/DeltaPatcher) or another xdelta patcher. The patch refuses
   a file that is not the right image. Patched (same size):

   | CRC32 | MD5 | SHA-1 |
   |---|---|---|
   | C7EE218C | 0abc74b86fb5a6036c051faaa17a3d67 | 9b71831f7b77c3bcd6baf2403228c0d3506f41aa |

Play the patched image the usual way on a PlayStation 3 with custom firmware or HEN, or in RPCS3. The
movies are the original ones and the disc layout stays the original's; the game's data files and its program
(EBOOT.BIN, which now draws the movie subtitles) change.

The subtitled movies were tested on a real PlayStation 3 with custom firmware and in RPCS3. **HEN is untested**: if
v1.0.2 does not start on your console, use [v1.0.1](../../releases/tag/v1.0.1), which keeps the original program.

## Known limitations

- Shop signs and adverts in the street scenes, logos, and the title logo stay as drawn.
- The Library's character voice samples play without on-screen text (the same lines are subtitled in the story).
- The ending movie's staff credits stay Japanese (they are part of the movie picture).

Reports are welcome in [Issues](../../issues).

## Building from source

The tools in [`tools/`](tools/) rebuild the translation from your own copy of the game (Python 3, Pillow,
numpy, PyCryptodome; ffmpeg for the subtitles; RPCS3 to decrypt the program). No game data is included in this repository. Put the decrypted `.iso` in the
project folder and extract it into `work/` as described in [`NOTES.md`](NOTES.md);
`python -X utf8 tools/build.py NAME` builds `test_NAME/MZ23_NAME.iso`, and
`python -X utf8 tools/release.py v1.0.2 --disc test_NAME/MZ23_NAME.iso` makes the patch in `work/release/`.

## Credits

Translation and hacking: shadwolf-labs.
