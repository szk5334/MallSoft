# Attributions

MallSort is made by Seth Thomas (MallSoft). This file credits everything in it that comes from someone else, and says how it was made.

## Storm (mallsort/music/storm)

The Storm soundscape is built from two field recordings from Freesound, both licensed under
[Creative Commons Attribution 4.0 International (CC BY 4.0)](https://creativecommons.org/licenses/by/4.0/):

- **"Thunderstorm 1"** by **icmusic**, https://freesound.org/s/37564/
  (the rain and thunder claps)
- **"Thunderstorm"** by **inchadney**, https://freesound.org/s/19037/
  (thunder claps)

**Changes made:** the software procedurally isolates, remixes and recombines parts of these WAV files. Thunder
claps are detected and cut out, the rain is filtered out from under them, and the rain between the claps is
reordered from quietest to heaviest and crossfaded; everything is re-encoded as Opus. While the game plays, the
claps and rain are recombined at random, so the storm never repeats. The original recordings are not included.

The full license text is in [mallsort/music/storm/LICENSE](mallsort/music/storm/LICENSE). The game also shows this credit, with
links, under the volume controls in Options.

## Music (mallsort/music: muzak, jazz, lofi, doppler)

The four playlists (Elevator, Jazz, LoFi and Doppler) were generated with Google Gemini and are released under
[CC0 1.0 Universal](https://creativecommons.org/publicdomain/zero/1.0/) (see [mallsort/music/LICENSE](mallsort/music/LICENSE)).

## Radio and PA voices (mallsort/music/atc, mallsort/music/pa)

The air traffic control chatter and the store PA announcements are scripts written for the game, spoken by
[Kokoro](https://huggingface.co/hexgrad/Kokoro-82M) (text-to-speech, Apache License 2.0). The model itself is
not included. The clips are not covered by the CC0 waiver above: all rights reserved (see LICENSE).

## Flower papers (mallsort/prints)

The 36 flower papers are cut from wallpaper scans in the collection of the
[Cooper Hewitt, Smithsonian Design Museum](https://www.cooperhewitt.org/), released into the public domain
through [Smithsonian Open Access](https://www.si.edu/openaccess) (CC0). Each is cropped, tinted and resized.

## Pictures and icons

Every picture of a product, fixture and icon is drawn by the game's code from vector paths. The paths were
traced from black-and-white silhouette sheets generated with OpenAI's ChatGPT. No image files of them ship
with the game.

## Colors

The color scheme is [Catppuccin](https://github.com/catppuccin/catppuccin) Mocha (MIT License).
