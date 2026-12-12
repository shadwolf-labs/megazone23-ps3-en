# Megazone 23: Aoi Garland (PlayStation 3) — English Translation

An English fan translation of *Megazone 23: Aoi Garland* (メガゾーン２３ 青いガーランド, Sega 2007, BLJM-60037) for
the Sony PlayStation 3, by **shadwolf-labs**. A story game set in the world of the *Megazone 23* anime: an
illustrated adventure with voiced scenes, anime movies and Garland battles.

**Current version: 1.0.1** (the game's name in the PS3 menu is now English). Download it from [Releases](../../releases/latest).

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
- Movies: subtitles for all spoken dialogue, burned into the movies; English captions on the trailer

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

2. Apply `Megazone.23.Aoi.Garland.English.v1.0.1.xdelta` to the decrypted image with
   [Delta Patcher](https://github.com/marco-calautti/DeltaPatcher) or another xdelta patcher. The patch refuses
   a file that is not the right image. Patched (same size):

   | CRC32 | MD5 | SHA-1 |
   |---|---|---|
   | F3145ED5 | 5eeaa8d9059aba88710e7a664d336e39 | 70332ba5daa4de8f32636b8fe93cf92952c0b851 |

Play the patched image the usual way on a PlayStation 3 with custom firmware or HEN, or in RPCS3. Only the
game's data files and movies change; the game program is untouched and the disc layout stays the original's.

## Known limitations

- Shop signs and adverts in the street scenes, logos, and the title logo stay as drawn.
- The Library's character voice samples play without on-screen text (the same lines are subtitled in the story).
- The ending movie's staff credits stay Japanese (translating them would make the patch about 280 MB larger).

Reports are welcome in [Issues](../../issues).

## Building from source

The tools in [`tools/`](tools/) rebuild the translation from your own copy of the game (Python 3, Pillow,
numpy; ffmpeg for the movies). No game data is included in this repository. Put the decrypted `.iso` in the
project folder and extract it into `work/` as described in [`NOTES.md`](NOTES.md);
`python -X utf8 tools/build.py NAME` builds `test_NAME/MZ23_NAME.iso`, and
`python -X utf8 tools/release.py v1.0.1 --disc test_NAME/MZ23_NAME.iso` makes the patch in `work/release/`.

## Credits

Translation and hacking: shadwolf-labs.
