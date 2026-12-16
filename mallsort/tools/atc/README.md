# ATC chatter

This tool makes air-traffic-control radio chatter. It writes the exchanges, speaks them with the Kokoro-82M neural voice and flattens them the way controllers talk. Then it puts them on a VHF radio, with clicks, squelch tails, static, fading, dropouts and the occasional stepped-on whine, and mixes them over music.

Every call sign is made up.

## Setup (once)

```sh
pip install kokoro-onnx praat-parselmouth scipy numpy
# ffmpeg must be on your PATH (it measures loudness and writes mp3/webm)
sh fetch_models.sh        # downloads models/kokoro-v1.0.int8.onnx (92 MB) and models/voices-v1.0.bin (27 MB)
```

## Use

```sh
# 1. Write exchanges: random US and UK calls with readbacks, plus the odd ATIS, say-again, double click or stepped-on call
python3 atc.py script -n 40 -o lines.json            # --uk 0.35 sets the UK share; --seed picks another set

# 2. Speak them: one clean, flattened clip per line, plus clips/manifest.json
python3 atc.py speak lines.json -o clips             # --opus also writes 16 kbps .webm clips for the game

# 3. Put them on the radio, one after another
python3 atc.py radio clips -o chatter.mp3                          # ATC alone, at -28 LUFS
python3 atc.py radio clips -o mix.mp3 --music song.webm            # over music, at the game's balance, mix at -16 LUFS
python3 atc.py radio clips -o rough.mp3 --mix rough                # a worse night on the radio

# All three in one go
python3 atc.py sample -n 8 -o sample --music song.webm
python3 atc.py sample --lines examples/v6-sample.json -o v7 --music song.webm   # the sample Seth approved
```

Speaking takes a few seconds of CPU per line. The radio step is quick, so you can re-run `radio` with other settings without speaking again.

## Lines file

A lines file is a JSON list with one object per transmission. `script` writes them, and you can also write or edit them by hand:

| key | meaning |
|---|---|
| `who` | `ctl` (controller), `plt` (pilot), `atis` (airport information), or `clicks` (a double mic click, no voice) |
| `acc` | `us` or `uk`: picks the voice list, the speed range and the accent |
| `v` | the Kokoro voice, e.g. `am_onyx` |
| `t` | the words. Keep only the comma after the call sign (or before it in a readback); that's where controllers pause |
| `q` | optional radio quality: 0 is the clearest, 1 is unintelligible. Leave it out to draw one from the quality mix |
| `het` | optional `true`: another station steps on this one (the whine) |
| `new` | `true` on the first line of an exchange (a wait comes before it; a short gap comes before the rest) |
| `wait` / `gap` | optional seconds before this line, overriding the timing presets |

## Presets (presets.json)

- **voices**: the 10 flattest English Kokoro voices, measured by pitch spread. US: onyx, river, nova, michael, adam, alloy. UK: emma, isabella, daniel, george. Novelty and whispery voices are left out.
- **speed**: a speed range for each role and accent. This gives about 6.8 syllables/s for controllers, 6.4 for pilots and 5.8 for ATIS. That's the brisk end of measured US controller speech, whose median is about 6.1 (Klinger 2011). UK is set a little slower, since the UK's CAP 413 asks for an even rate under 100 wpm.
- **pitch**: aviation English has a narrow pitch range.
  - `keep` is the share of each voice's own pitch swing that stays: 0.55 for controllers, 0.65 for pilots, 0.45 for ATIS.
  - `drift` is a 1-semitone fall across each line.
  - `fall` is a 2.5-semitone drop over the last 0.35 s.
- **radio**: everything runs from q = 0 to q = 1.
  - q = 0 is the clearest sound: cutoff 1932 Hz, hiss 0.075, soft-clip drive 3.2.
  - By q = 1, the cutoff falls to 700 Hz, the hiss rises to 0.335 and the voice drops to 55%. Flutter starts above q 0.25, and dropouts and crackle above 0.6.
  - `burst` is how loud the key-up static and squelch tail are, as a multiple of the background hiss. It's 1.3, just above it.
  - `click` is the key-up and key-off click.
  - `heterodyne` is the stepped-on whine: 1150 Hz with a slow 40 Hz wobble.
- **quality_mixes**: how often each q range comes up.
  - `default`: mostly clear, about 1 in 20 unintelligible.
  - `clear`
  - `rough`
  - `unintelligible`
- **events**: the chance per exchange of a stepped-on call, a double click, a say-again or an ATIS broadcast.
- **timing**: the gap between a call and its readback, and the wait between exchanges. Samples use 2.4–3.4 s waits; the game would use about 22–46 s.
- **mix**: loudness for a sample over music. Music sits at the game's −30 LUFS and ATC alone at −28. The finished mix is brought to −16.

Copy presets.json, change it, and pass `--presets mine.json` to keep your own set.

## For the game

Stockroom pre-renders the speech and keeps the radio live. Its Radio (☰ → Options) plays an exchange every 22–46 s,
each transmission put on the radio afresh with these presets (view/atc.js is `Radio.transmission`, ported line for line).

```sh
python3 atc.py script -n 140 --seed 128 -o bank/lines.json     # about 300 spoken lines
python3 atc.py speak bank/lines.json -o bank/clips --opus        # about 7 s of CPU a line
python3 bank.py bank/lines.json bank/clips                      # -> ../../music/atc/NNN.webm, ../../src/data/atc.js
# then build, and check the game's radio against this one (the game's page served on :8765):
python3 compare.py out                                          # exact on shared random numbers; measured; out/*.mp3 by ear
```

Every call sign is made up: the airline names were checked against Wikipedia's list of airline codes (Mercury, Northern,
Meridian, Saltire, Harbor, Cascade, Kestrel and Tradewind are real ones and were taken out).
