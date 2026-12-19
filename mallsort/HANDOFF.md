# MallSort (handoff; stripped by the deploy workflow)

A Wilmot's Warehouse–style sorting game on one phone screen, for one player. It's built two ways from one source: the
website (an installable web app that plays offline once visited; the claude.ai artifact is a copy of its files) and one
self-contained `MallSort.html` that plays from a file. The game as it is, with every number, is the claude.ai project
doc `claude/stockroom-spec.md`; where work stands is `claude/stockroom-handoff.md`.

## The source is `src`

The files in `ORDER` (`tools/build.py`) are joined inside one function scope, so every top-level name is shared; a file
may use a later file's functions, but not its constants while it loads. They load as the design reads: data, core,
rules (what the game is; no drawing), robots, view (what you see, hear and touch), main. Comments say what the code
does and, where it isn't obvious, why; history goes in the project docs and git, never in the code.

```
src/shell.html       the page: markup, with /*STYLE*/ and /*SCRIPT*/
src/style.css        all the styles: Windows 95 in Catppuccin Mocha's colors (the scheme as :root variables)
src/sw.js            the website's service worker (the offline copy); the build fills in BUILD and the files it keeps
src/app/             the app icons (a 3 × 3 patch of the floor), drawn by tools/icon.py with the game's tile painter
src/data/            pictures.js (GLN names, GL paths, GLC grid cells) and icons.js (ICONS, RACK_SVG, FIX_SVG): data,
                     traced by tools/pictures/; music.js: the playlists (PLAYLISTS: id, name, each song's gain from
                     tools/music-gains.py); their songs are music/<id>/01.webm …; atc.js: the radio's exchanges,
                     values and loudness, made by tools/atc/bank.py; its clips are music/atc/001.webm …; pa.js:
                     the PA's announcements (live page or recorded message) and loudness, made by tools/pa/bank.py;
                     its clips are music/pa/001.webm …

core/base.js         helpers, $ (the shell's elements looked up once), keyed writes (setText, setHTML, setCls), calm()
                     (reduced motion), this phone's storage
core/rng.js          Math.random helpers (rnd, shuffle, wpickBy) and the seeded generator (rng, shuffleBy)
core/sound.js        the audio context (suspended when quiet or hidden), the volumes, beep and the sound effects
rules/catalogue.js   colors (PAL, COLS), pictures and their unlock tiers (PTIER), piece codes (dec, colOf, picOf, read
                     from tables), the catalogue (makeCat), the lines known (knownProds, revealBatch)
rules/floor.js       the grid (W, FN, N, the view, RACKM), touching (nbrs), robot squares (botSq, sqMask), caps, reach and
                     the fade (reach, digLook, digFade, digDue)
rules/state.js       G (save version 57: every field made in fresh()), HS (the counter), RS (the rush), the spot writes
                     (setPile, setCnt, clearSpot), stock (stockCounts), saves (save, saveChanged, load; old keys deleted)
rules/box.js         the box: toBox, toBoxNow, the Box condenser (boxLand, sortDock)
rules/market.js      prices, popularity, drift, supply, the truck (autoOrder, truckSize, BOX_PAR), deliveries
                     (landDelivery), the early truck, the sloppy start
rules/orders.js      the counter's tiers, how many come (demand: demandPlan, custDemand), what's for sale and promised,
                     wild lines, customers (newCust), serving (serveAt, complete), running short (shortCheck)
rules/day.js         stars (earn, earnFrom, spend), the clocks (putLen, rushLen, Timers off), the delivery (openOrder →
                     orderMid → orderOn), the rush (startRush, stepRush, the lunch peak, surprises, the clearance rack
                     selling), closing (endRush, afterSummary)
rules/lines.js       discontinued lines (isGone, retire, goneShow), the line cap, the draft, the leaving picks, Reissue
rules/seasons.js     the calendar (seaAt, seaTurn), seasons (seaDraw), display tables (tblTakes, tblLockScan, tblPay), the
                     truck in a season, the Grapevine and the yellow ticket
rules/museum.js      the museum (musValue, the offers' market, colSell) and the album's record (stickers, tiers, pages)
rules/powerups.js    every card (CARDS, CARD, lvl, UV, takeCard), levels (gainXP, levelCost), the power-up's deal
                     (levelUp, lvCards), Promotions (promoDue), smart dealing's pressures, the cards' clocks (cardStep)
rules/store.js       what the store sells (STORE), prices (stoPrice, capacity, storeReprice), when each can act
                     (stoState, nowWhy), buyItem
rules/charges.js     what acts when bought (CHARGE, chargeDo): Flash sale, Freeze, Sweep, the Night Crew, Rush delivery,
                     Clearout, Happy hour; Fire sale
rules/fixtures.js    tiles (shelf rack, unload square, display table): applying, lifting, counting
rules/marks.js       beacons and ✕ (bcnSet, holdSet, bcnFor, bcnGather), the armed tool (ARM: bcn, hold, rehome,
                     repack; arm, armTap, relayTap)
rules/moves.js       hands (cap, handFull, toFront), taps and holds (floorTap, floorHold), put-downs, the box's tray,
                     shoving and pulling (digShove, digPull, snakeStep), like piles merging (pileInto)
rules/tidy.js        tidiness (tidyLook), the score (TIDY_PARTS, TIDY_PAY, TIDY_POINTS; tidyScore, tidyBank), the moments
                     (MOMENT, moment, the connected floor's show)
rules/relayout.js    the Night Crew (nightCrew, ncLay), Repack a bay, Rehome a color, their prices
rules/hint.js        the soft hint (HINT, hintStep, hintLine)
robots/robots.js     every floor robot: brains (B, B3, XB), levels, hiring and squares, walking (bfsFrom, botWalk, lifts),
                     sharing work (nearerBot, botDist), the wall budget, putting down (putNear), dragging a sleeping one
robots/clunk.js      Clunk (BOTL by level): unpacking, strays, where a load goes (roomBy, botPlanDeliver), slips
robots/clink.js      Clink (CL_LV by level): his moves (clinkMoves, clinkRelocations, clinkSplits), the search
                     (clinkBest, scored on clWorth and clinkGather), the tables, Clink 5's racks (rackPlan, clinkShove)
robots/clank.js      Clank, the box robot (CK): sorting the box by swapping
robots/beacons.js    the robots' own beacons (bcnTend)
robots/path.js       the Robots path (RB_STEPS, rbNext, rbBuy, rbWords: each robot card's words)
view/ui.js           cards (ov, closeOv), replay, shake, pulse
view/tiles.js        painting tiles (paintItem, paintFix), patterns, tickets, tiers, the tile caches (repaint)
view/look.js         Mocha's colors for the canvas (MOCHA, TH), the flower papers
view/icons.js        icons in the page (ic, icFx) and on the canvas (drawIc)
view/layout.js       the canvases (the moving and robots' ones as tall as what they show: sizeLayers), the layout (fit),
                     the grid on screen (w2s, s2w, spotXY), the floor's short animations (POP, SQ, FL, SHK)
view/input.js        touches on the floor (taps, holds), a drag (digStart, digDrag), the pile hanging over the edge (HANG)
view/wide.js         the wider floor: its width (syncW, growFloor), the view and its glide, the scroll bar (#mm)
view/panel.js        the orders list, the box tray, the magnifier, the patience bars, the hint in the box
view/fx.js           what flies and stamps (stars, things, rows leaving, CLOSED, ★ counting up)
view/bar.js          the bar, the hand, the main button, the tool row (✦ ✕, timers, 🤖), the season mark; each written
                     only when what it shows changes (BAR)
view/feel.js         feel(event): each event's sound and look; dust, squash, perfect services, 🔥
view/music.js        the music (the songs of the playlists that are on, shuffled together, a file a song), Storm
                     (a rain bed and thunder claps, shuffled) and Noise (made live)
view/atc.js          ATC: air-traffic chatter, clean clips put on a VHF radio live (tools/atc/atc.py's chain, ported)
view/pa.js           the PA: the store's announcements, clean clips put through its paging system live
view/radio.js        MallCore Radio on Android: ☰ → MallCore Radio, the link on ws://127.0.0.1:47807, Options' two radio switches
view/confetti.js     the confetti canvas
view/floor.js        drawing the floor in layers (below); the moving canvas cleared only where it drew (MVB)
view/bots.js         drawing the robots on their canvas (LOOK: drawn when how they look changes) and Clank in the box
view/cards.js        How to play, the menu, Options, the summary, the power-up card, the season and museum cards, the
                     line-picking cards (draft, leaving, Reissue), a tile's card
view/store.js        the 🛒 store's drawer, tiles, reading and buying
view/gif.js          the GIF writers: every frame in hand (medianCut, gifEncode) and a frame at a time (gifStart, gifAdd,
                     gifEnd)
view/album.js        the album card, the page-done moment and its GIF
view/photo.js        photo mode, the 📷 chip, the GIF maker
view/warm.js         getting ready ahead of time: in idle moments, whatever play would otherwise build the first time
                     (the PA's chime, room and next clip, Storm's thunder players, the papers decoded, each line's tiles)
main/app.js          FILE (the single file or the website), BUILD, Install and Download, the service worker
main/loop.js         the step (update) and sleeping (nextDue, busy, sleep)
main/start.js        a new shop, the start-up, Back to the rush
main/hooks.js        window.__wh for the tests and tools; touching it wakes the game, as a touch would
```

## What the build writes
`python3 tools/build.py [--site DIR]` (DIR: by default this folder, `mallsort/`):
- `dist/MallSort.html`: the single file (FILE true), the 36 papers built in at 120 × 168, its script and styles minified
  with `npx esbuild@0.24.0`; the build prints its size by part.
- In DIR: `index.html` (loads `game.js?v=BUILD`), `game.js`, `MallSort.html` (☰ → Download the game), `app/*.png`,
  `manifest.webmanifest` and `sw.js` (it keeps the page, the script, the icons, the papers in `prints/`, and each music
  track and radio clip the first time it plays). None of these are committed.
- The Pages workflow (`.github/workflows/pages.yml`) builds on every push to `main` and publishes them with `prints/` and
  `music/` at `szk5334.github.io/MallSoft/mallsort/`.

## Workflow
1. Clone the repo; work in `mallsort/`.
2. Edit `src`; bump `BUILD` in `src/main/app.js` with every change. Build with `python3 tools/build.py`.
3. Serve `mallsort/` on port 8765 with a server that answers range requests (`npx http-server . -p 8765 -c-1 -s`): the
   suites load `http://localhost:8765/index.html` (`SR_URL` for another page; `SR_ROOT` serves files without a
   server, slowly for the music). Run the suites a change touches, one at a time; all of them for a major change.
4. Measure: `tools/bench.py URL` (a hash two builds that play alike share), `tools/twin.py A B` (two builds side by
   side, step by step), `tools/refshots.py URL OUT` (screenshots, photos and GIFs on a virtual clock: two builds that
   draw alike give identical bytes), `tools/audit.py URL OUT [SECONDS] [STATE]` (the battery audit).

**Without a push** (the fallback): a tarball of the changed files, paths from the repo's root, uploaded to `inbox/` on
`main`, is unpacked as plain files, committed and deployed by the Inbox workflow (`inbox/README.md`).

## The playlists (Music in Options)
- **A playlist** is a folder of songs, `music/<id>/01.webm` … (Opus 48 kbps WebM), and an entry in `src/data/music.js`. Each song is made from its source by: the
  silence at each end trimmed (−50 dB), a plain gain to −16 LUFS, lowered further wherever the encoded file's true peak
  would pass −2.0 dBTP; then `tools/music-gains.py` gives each song's in-game gain (to −30 LUFS).
- **Options → Playlists**: a chip for each; `MUS_OFF` (`stockroom.musoff`) keeps the ones turned off, so a playlist added
  later starts on. At least one stays on; a phone with all off (or only unknown ids) plays them all. `setPlaylist`
  empties the bag, re-cues the waiting copy, and hands a song from a playlist just turned off over to the next at once.
- **Four playlists**: Muzak, Jazz, LoFi, Doppler (P1–P4 in Seth's zips), 54 songs each: nine blocks of six (slow, mid,
  upbeat, mid, slow, upbeat by place). The sixths came last (Bonus.zip, named 46–54 on Seth's machine) and every song
  was renumbered into its block on 16 Dec 2026 (old n → `6·⌊(n−1)/5⌋ + (n−1)%5 + 1`; block b's sixth → `6b`). The
  zips' file names carry each song's title
  (`P4_19_4-4_Frond_Shadows_on_Marble.mp3`; Muzak's `01_1-1_Fifth_Floor_Escalator.mp3`): `titles` in data/music.js
  for all four; the player escapes them for markup (`escHTML`: "Walnut & Brass Clock"). A song not in yet would be
  `null` in `gain` and `bpm`; the game, build.py's TRACKS and the shuffle leave it out.
- **Options → Rated** (Liked, Undecided, Disliked): the Media Player's thumbs (below).
- **Options → Tempo**: chips Slow, Mid, Upbeat, like the playlists' (`TEMPO_OFF`, `stockroom.tempooff`; at least one
  on; `setTempo`). A song's group is measured: `tiers` in data/music.js, from **`tools/music-tiers.py`** (the beat
  tracker's bpm and an autocorrelation reading, each folded to 70–140; slow < 88.5, mid < 97.8, upbeat above; 115+
  either fast or double-time slow; a song moves from its block place only when both readings agree; three unclear ones
  stay: Muzak 08 and 10, Jazz 14; all 36 sixths measured upbeat). The groups' middles: slow about 85, mid 92, upbeat 104 BPM. `tempoOf` reads it; past
  the string (55 on, until measured) upbeat. It also gives each song's **bpm** for the shuffle: the reading that fits
  its group, the finer first (a 115+ reading in the slow group halved, so some read 60). The readings are kept in
  `tools/music-readings.json` (`--readings`); new songs are measured and added. Rerun it for new songs. `songOn` is both filters; a change goes
  through `musReshuffle` (a new bag, the waiting copy re-cued, a song now off handed over at once).
- **The shuffle follows the tempo**: each song's BPM (`bpm` in data/music.js, from `tools/music-tiers.py`, which takes
  the better of two readings; `tools/music-bpm.py`'s beat tracker is one of them). `musicNext` draws the next song at random from those left in the bag within
  `BPM_NEAR` (±6%) of the song before, half and double time counting as the same (`bpmGap`, in octaves, folded); with
  none that close, the nearest in tempo. The bag holds every song once a time through, less the song that ended the
  last time through (it sits that one out).

## The soundscapes (Soundscape in Options)
- **Two contexts** (core/sound.js): `SC` for the sound effects (`latencyHint: 'interactive'`, `SFXG`, `sfxEnd`) and `AC`
  for the music, Storm, ATC, the PA and Noise (`'playback'`, `sndEnd`). Each sleeps on its own (`sfxQuietIn`,
  `musQuietIn`; `audioQuietIn` the sooner). `volGain` uses the gain's own context's clock.
- **No AudioWorklets anywhere.** Once a context loads one, Chrome renders all of it on the worklet's thread, which isn't
  real-time. On Seth's Android phone every sound then pumped on a steady beat: first with the shortest buffers (v134),
  then with Noise and Vapor on together, and still with Vapor after Noise left its worklet (B14). A test greps the built
  game.js for `.audioWorklet` and `AudioWorkletNode(`.
- The music bus `MUSI` goes through the chosen soundscape's chain to `MUSO`, then the volume (`MUSG`) and `MUSF`, a
  low-pass at `MUS_TOP` 9 kHz with the Butterworth Q (Web Audio takes a low-pass's Q in dB: `BUTTER_Q` = 20·log10(√½) ≈
  −3.01; 0.707 gives a +0.7 dB bump). The low-pass is under every soundscape, Clean included. Storm and the radio go
  round it all.
- `data/scapes.js` (made by `tools/soundscapes.py`, never by hand): `SCAPES`, each {id, name, gain, rate?, chain, room?,
  roomDb?}. `scapeChain(S, ctx, dest)` (core/sound.js) builds a chain: its stages in order (mono, hp, lp, peak, drive,
  tape), then straight on and into its room, both through its gain. Built the first time it's chosen, kept in
  `SCAPE_N` and reused; the one left rests. `setScape` reroutes `MUSI` and sets the songs' speed (`musRate`: Vapor's 0.85,
  `preservesPitch` off, `defaultPlaybackRate` too, since a new src resets the rate to it).
- The drive works on the song at its file level: `SCAPE_LEVEL` (0.036 = a song's gain ~0.2 × `MUS_VOL`
  0.18) is divided out before the WaveShaper and put back after; its curve spans ±2 so peaks past full scale still bend.
- core/room.js, all native nodes:
  - `tapeNode(ctx, wow, flut, chorus)` returns `{ input, out }`. It is a DelayNode at `WARBLE_BASE`, with each sine of `WARBLE` an
    OscillatorNode (a PeriodicWave for its phase, `sineInto`) through a gain into `delayTime`. Vapor's chorus is a
    second DelayNode, swung by one more sine, reading the tape with the ears crossed. It costs the same as the old
    worklet.
  - A room is a ConvolverNode (`roomNodeOf`; mono input = both ears mixed; `normalize` off) playing `roomIR`: the
    feedback delay network's echo of a click, `ROOM_END` (1.3) × the room's time long, made in the worker
    (`audioJob('room')`) once a context (`roomBuf`), handed to the convolver in an idle callback (setting a buffer is
    the costly part). Until it's ready the music stays where it was (straight through at the start: `SCAPE_AT` '',
    `C.ok`, `C.ready`).
  - **Why not native nodes for the network:** Chrome adds a block (128 samples) to a delay inside a loop, and reads
    some loop connections a block late depending on node order, so a Hadamard mix grows without end (a 2-line one at
    0.95 does).
  - **Cost:** the convolvers cost more than the worklet rooms did (whole Chromium, real time, one song: Mall 3.7% →
    10.9%, Vapor 4.1% → 12.7%, Lobby 3.6% → 5.7%, Forecast 4.1% → 5.3%). Cutting the tails at −45 dB (`ROOM_END`
    0.75) gives Mall 7.2%, Vapor 9.0%.
- The tool's model matches the game 73–100 dB down. The rooms take both ears mixed (as the samples since 22:56 do;
  the earlier samples fed each ear its own room).
- The game matches the worklets it replaced 76–88 dB down on a song (Mall 77.5, Forecast 77.1, Lobby 87.7, Vapor
  76.1).

## Keep all music offline (Options, the installed app)
- main/app.js `DL`, `dlTracks` (sw.js's TRACKS, rebuilt in the page: the songs, the storm's files, the radio's clips),
  `dlStart` (three at a time, each `fetch` with an `x-keep` header, which sw.js passes straight to the network, then
  `cache.put` into `mallsort-music`; `navigator.storage.persist()` first; three failures stop it), `dlStop`, `dlCheck`
  (how many are left, about how many MB), `dlShow` (Options' `#dlRow`). Shown only where `standalone()` (or `DL.force`,
  for the tests). tests/music.py keeps all 435 and plays four from the copy offline.

## MallCore Radio (☰ → MallCore Radio, Android only)
- **The button** takes the Media Player's place on Android (`radioPhone()`; never in the single file). It opens
  `intent://open#Intent;scheme=mallcoreradio;package=com.mallsoft.radio;end`; still in front after 2.5 s → the "Get
  MallCore Radio" card (the latest radio release). Options: Radio on start (`stockroom.radiolaunch`, the first tap opens
  `mallcoreradio://play`, the radio's invisible starter) and Pause radio when I leave (`stockroom.radiopause`, on).
- **The link** (`RADIO`): connects only once the button has been used (`stockroom.radioseen`), at start and on every
  return. Sends hello {pauseOnLeave}, here (every 2 s in front), away {toRadio}, pauseOnLeave, play, pause, next; gets
  state {playing, title, artist, byGame, canPlay, leftPause}. The radio's side is `radio/.../Link.kt`, which decides
  pauses and lets only the game's own website (and localhost:8765) connect.
- **The remote** (`rmOpen`, once linked): ☰ → MallCore Radio shows the radio in the Media Player's window: song, a
  scrubber (seeks on release; position asked every 1 s while open), 👍 ⏮ ⏯ ⏭ 👎, a Music slider (the radio's own Music
  fader, 0–10 by halves) and Open MallCore Radio.
- **The fallback** (`radioFall`): while the radio plays for the game, the game fetches the radio's song once
  (`radioWarm`) and keeps its position, and gets the last 15 s of the radio's ambience every 20 s (binary, 16-bit stereo
  24 kHz → `RADIO.amb`). The link dropping with the game in front: the song carries on in the game from the same spot,
  and the ambience copy fades out over 15 s. A drop while out of sight (`RADIO.away`) just brings the game's own back.
- **Steering** (`radioWarmth`): while the game is played it sends its warmth (0–1) with each "here": a tap within 3 s
  raises it over 40 s; after 10 s with no tap it eases back over 20 s. The radio's engine (`Engine::steerMusic`) does
  the breathing swell (±1.2 dB, 11 s), the brightening (+2.5 dB above 3 kHz at full warmth) and a pad in the song's
  key (`keys` in data/music.js, tools/music-keys.py) that breathes with the swell.
- **Chimes in key** (rules/tidy.js `keyRoot`, `keyStep`, `chord`): every chime, pick-up and put-down on the song's
  major pentatonic (minor → relative major) from the fifth octave, at the soundscape's speed (the radio's song and
  scape while it plays for the game); G4 with no song. Steady taps (`FLOW`) lift reward chimes a step every 6, up to 4;
  every 3–5 min of steady play one reward chime is the twist (octave up, two more notes, three soft high bells).
- **`radioHas()`** (`RADIO.on`, or `RADIO.wait`: up to 1.5 s while a connect is under way) keeps the game's sound quiet.
- **`RADIO.on`** (the radio has played since the link opened) keeps the game's music, Storm, ATC, PA and Noise quiet
  (their `on` checks); the link closing brings them back.

## The Media Player (☰ → Media Player)
- **Full screen** (`mpBar`, `body.mpopen`): the top bar keeps only ☰ and `#mpTitle`; `#ov` fills under it (`--hudh`).
- **Its own Music volume** (`MUSVP`, `stockroom.vmusp`, 5 to start; Mix's `#vMp`): `MP.on` reads it while open.
- **Storm, ATC and Noise step by halves below 3** (`VOL_FINE`, `volStep`, `volReadF`; `optVol(…, fine)`), in Options
  and Mix alike.
- view/player.js (after view/photo.js). A full-height card (`ov`, class `mpl`), so the shop waits; `ov` and `hideOv`
  call `mpLeave` while it's open (☰, Back, another card). `MPL` (in view/music.js): `open`, `hold` (⏯ or the phone's
  pause: the music where it is, Storm, ATC and Noise; every `on()` and kick checks it).
- While open: the music plays at `VOL_DEF` on `MUSG` whatever `MUSV` (the phone's volume sets it), and `MP.on` is true;
  closing gives `MUSG` back `MUSV` (0 stops it). **Out of sight the sound plays on only while it's open**: the
  visibility handlers in view/music.js, view/atc.js and core/sound.js return early on `MPL.open`, and `lpKick`,
  `noiseKick` and `atcOn` let a hidden page play then. `navigator.mediaSession` (metadata, play/pause/next/previous) is
  set only while it's open (`mpSession`) and cleared on leaving.
- What's playing: `musNow` (from `lpNext` and `lpKick` for MP) keeps `MP.hist`, the media session and the player's top.
  `songName` (title, else Block b · Song s, blocks of six). ⏮: within `MP_BACK` 3 s the song before (`MP.hist`), else
  its start. A tap on a track: `mpPick` (the waiting copy takes it and `lpNext`).
- **Ratings** (view/music.js): `RATE` (`stockroom.rate`, song → 1 or −1; thumbs from before the renumber move to the new
  numbers once, `rateRenum` under `stockroom.ratev` = '6'), `RATE_OFF` (`stockroom.rateoff`, Disliked off
  when the key is unset), `setRating`, `setRated`; `songOn` filters by playlist, tempo and rating; `songsOn` lets the
  ratings be when nothing matches; a liked song goes in the bag twice (`musicCue` never draws the song just played).
  Options shows **Rated** too: Options and the player's Mix share `soundRows`/`soundWire` (view/cards.js).
- **Dimming**: a wake lock while open (`mpWakeLock`, again on coming back into sight); `MP_DIM` 30 s with no touch,
  `#mpDim` (fixed, z 60, black) shows the clock (`MPC`, `stockroom.clock`: `digital`, seven-segment SVG with a blinking
  colon, or `cream`) and the song's name; the marquee pauses (`body.mpdim`); its click wakes it (its pointerdown is
  swallowed). The clock redraws each minute; 12 or 24 hours by `Intl.DateTimeFormat`'s `hour12`.
- The player's icons (play, pause, next, prev, thumbup, thumbdown) are added to `ICONS` in view/player.js, drawn by
  hand.
- tests/player.py (31).


- **The source**: two field recordings from Freesound, both CC BY 4.0, credited under the volumes in Options (with
  links): "Thunderstorm 1" by icmusic (https://freesound.org/s/37564/, 17 min: the rain and 15 claps) and
  "Thunderstorm" by inchadney (https://freesound.org/s/19037/, 6 min, binaural: 12 claps). The originals aren't kept in
  the repo; download them again to rebuild.
- **`tools/storm.py IC.wav INCH.wav OUTDIR --js src/data/storm.js [--sample S]`** makes everything: it finds the thunder
  (the lows under 200 Hz 12 dB over their minute's floor; a clap needs 8 dB of body at 60–250 Hz, so an infrasound
  thump isn't one), cuts each clap from 1.5 s before to 5 s after, takes the rain out from under it (a Wiener-style
  gain from the rain just before, floored at −20 dB) and low-passes it at 3.5 kHz, and sets it 9 LUFS over the bed at
  its loudest 400 ms. The bed is icmusic's stretches between the thunder (2 s clear, 25 s or more), quietest to
  heaviest, each crossing into the next over 6 s, at −22.7 LUFS (the old Rain's). Both files sit lower for headroom (the
  bed 6 dB, the claps 8: a raindrop thumps the mic at 178 s) and the game puts it back (`STORM.lufs`, `STORM.clapGain`);
  Opus 48 kbps, true peak checked ≤ −2 dBTP. `--sample` renders the game's shuffle (the 6-minute sample Seth approved).
  The files: `music/storm/bed.webm` (5 min 20 s, 1.7 MB), `music/storm/thunder.webm` (27 claps a second apart, 9 min,
  3.2 MB).
- **In the game** (view/music.js): the mood (`stormMood`, 0 calm to 1 wild) is two slow sines, 7 and 17 min, from
  random phases drawn when it first plays (not at load: that would move the bench's draws). The bed is a loop player
  with `end` (its copies take turns, like the songs): `stormCue` picks a spot by the mood (± 40 s) and plays it 50–110 s
  (`STORM_HOP`), then the other copy takes over over 8 s (`x`). The claps: `stormTick` runs on the bed's timeupdates
  (`tick`), so the thunder stops when the bed does; gaps drawn exponentially around 110 s (calm) to 30 s (wild), never
  under 12; each clap from a bag (the last of one time through sits the next out), at a distance `near` =
  random^(2.5 − 2·mood): gain −12·(1 − near) dB, a low-pass at 700·(8000/700)^near Hz, a pan up to ±0.5·near, a speed
  0.82–1.06 with the pitch. Two `<audio>` copies of thunder.webm (THN) play them; with both busy a clap is skipped. A
  copy counts its clap's end only once its time has been inside the clap (a reused copy reports its old place until
  the seek lands). Hidden, or Storm at 0: the claps fade out over 0.3 s.
- The volume: `stockroom.vstorm`, falling back to the old `stockroom.vrain`. `AMB_VOL.storm` = MUS_VOL ×
  10^((−28.9 − STORM.lufs) / 20).

## Noise (Noise in Options)
- Played from loops, on native nodes (no worklet): core/room.js's `noiseLoop(fs, secs, seed)` makes one ear's loop, white
  noise (xorshift) through six one-pole low-passes (8 Hz to 8.2 kHz) whose weighted sum tilts −4.5 dB an octave to
  within 0.05 dB (`tools/noise-fit.py` fits the weights and measures the loudness: −38.45 LUFS, so `NOISE_VOL` 0.5403
  puts it at the music's level for 5). The filters settle 1 s first; the loop's first 0.5 s fade at equal power from
  what came after its end into its own start, so it has no seam. Each ear its own loop, `NZ_SECS` 19.7 and 23.3 s, so
  the two never come round in step; seeds from `NZ_R` (clock-seeded), not Math.random.
- The loops are made off the main thread: `audioJob(name, args)` runs `AUDIO_JOBS` in a worker made from their text (a
  Blob URL; the single file too), or in the page after a moment where there's no worker. `noiseBufs(ctx)` turns them
  into one-ear AudioBuffers, `noisePlay(ctx, bufs, dest, fade, vol)` loops them into a merger and the fade.
- Then a 20 Hz high-pass and the music's 9 kHz low-pass (Butterworth), the volume (`stockroom.vnoise`, 0 to start),
  the speakers. Hidden, the players stop and the loops are kept (`NZ.bufs`); at 0 the loops go too. While on, it keeps
  the sound awake (`lpBusy`).
- Why no worklet: with Noise on beside Vapor's tape, both worklets on `AC`, Seth's phone pumped on a steady beat (B14 in
  the claude.ai bug log).

## The radio (ATC in Options)
- **The clips** are made offline by `tools/atc/` (Seth's ATC tool: `atc.py`, `presets.json`; the Kokoro model from
  `fetch_models.sh`, not kept): `atc.py script`, `atc.py speak --opus`, then `bank.py LINES CLIPS` copies the clips to
  `music/atc/` and writes `src/data/atc.js`.
- **The radio is live**: view/atc.js is atc.py's `Radio.transmission` line for line (the random draws in the same
  order), at its 24 kHz, the chain as Web Audio nodes (highpass, two lowpasses, a WaveShaper for the soft clip). Given
  the same random numbers the two give the same samples: `tools/atc/compare.py` checks every case, the music suite two.
  Change a value in presets.json and run bank.py again; change the arithmetic in both, and run compare.py.
- **Its loudness**: `ATC_LUFS` (bank.py: every clip, decoded from its Opus, through atc.py's radio) sets `ATC_VOL` so the
  chatter at 5 is as loud as the music at 5 (−30 LUFS).
- **The sound sleeps between exchanges**: an exchange sets `sndEnd`, and `audioIdle` runs 2 s after it.

## The PA (PA in Options)
- **The clips** are made offline by `tools/pa/` (README there): `pa.py script` (140 made-up announcements: 112 live pages
  in Kokoro's American voices, 28 recorded messages in one store voice), `pa.py speak --opus` (Kokoro, the ATC tool's
  model; `--part 0/2` and `1/2` share the work between two processes), then `bank.py LINES CLIPS --lufs N` copies them
  to `music/pa/` and writes `src/data/pa.js` (`PA_LIVE`, `PA_LUFS`).
- **Everything else is live** (view/pa.js; the design and the research behind it: the claude.ai project doc
  `claude/stockroom-pa-design.md`): the ding-dong (`PA_CHIME`, made once a context, `paChime`); a live page decoded at
  8 kHz and put on the phone line in plain JS (`paLine`: the talker's level, the store behind them, now and then
  feedback, the hang-up's clunk, 8-bit μ-law); then native nodes made for the announcement (`paSched`): the phone band,
  the paging limiter (a DynamicsCompressor), the hum (a PeriodicWave at 60 Hz), 3–5 ceiling speakers off a 70V grid
  (each a delay, cone, off-axis low-pass, level and pan by its distance) and the store's room (a ConvolverNode over
  `paRoom`, made once a context, unit energy). No worklet. The nodes are let go once the room has rung out.
- **Its loudness**: `PA_LUFS` is `tools/pa/sample.py measure` (40 announcements back to back from the game's own code,
  offline); `PA_VOL` puts it at 5 as loud as the music at 5. `sample.py run` renders samples the same way.
- **Made ahead** (view/warm.js): the chime, the room (`paRoom`, seeded by `PA_ROOM_SEED`: the same store every time)
  and its convolver (`paConv`, made once a context, kept), and the next announcement (`paPrepare`: drawn from the bag
  and decoded). The PA's own chance is `PA_R`, seeded from the clock, so none of it draws on Math.random.
- **When**: every `PA_WAIT` (120–300 s) after the room rings out, the first `PA_FIRST` (30–90 s) after a tap; a bag
  shuffles them. `stockroom.vpa`, 3 to start. Every soundscape; no ducking; on `AC`, straight to the speakers.

## Getting ready ahead of time (view/warm.js)
- `warmSoon()` runs as the loop goes to sleep (main/loop.js `sleep`), at most every `WARM_GAP` s; `warmNext()` names
  the next thing to make, `warmRun` makes them in an idle callback until its time is nearly up. With nothing left it
  does nothing. The first announcement's hitch on Seth's phone (Dec 16) is why it exists.
- Made: the PA's chime, room, convolver and next clip (while the PA is on); Storm's thunder players (`thunderInit`,
  while Storm plays); every bay's and panel's paper, decoded (`im.decode()`); each line's floor tile (`tileImg` at
  `S × DPR`) and picture (`iconURL` at 144) for the lines known, the draft's deal and the seasons' lines.
- Not made ahead: the soundscapes' rooms (made in the worker when a soundscape is first chosen).
- Nothing in it draws on Math.random.

## Rules of the code
- **Saves:** `stockroom.v14`, save version 57 (`SAVE_V`), one per phone. `fresh()` makes every field; a load takes a save
  of this version or starts a new shop. **No save compatibility, ever:** a change of shape bumps the version.
- **The floor is written through the state's spot writes** (`setPile`, `setCnt`, `clearSpot`); marks belong to their
  pile (`clearSpot` clears them, `digMove` carries them).
- **Same order of chance:** the effects draw from the same Math.random as the rules, so the bench hash depends on the
  order of every draw; a change that moves a draw changes the hash.
- **Single player:** nothing talks to a network but the service worker fetching the website's own files.
- **Icons:** no emoji anywhere a player sees: `ic(name)` / `icFx(id)` in markup, `drawIc` on the canvas. The tests read
  the screen with `icText` / `icStr` (tests/lib.py).
- **Pictures and silhouettes** must pass `tests/pictures.py`; GL's order is the picture codes.
- **American English** in everything a player sees.
- **Feedback goes through `feel(event, …)`** (view/feel.js); the look's colors live in `:root` (style.css) and
  `MOCHA` (view/look.js).
- **Drawing the floor** (view/floor.js): BG is painted only when the layout, the papers or the view change; the still
  floor (#c) only where a spot's look changed (floorChanged); what moves on #mv while anything moves, cleared
  only where it drew the time before (MVB); the robots on #rb (view/bots.js) only when how they look changes
  (lookChanged), while one moves or is bumped, and with the whole floor. #mv and #rb run from the screen's top to 1.5
  spots under the floor (sizeLayers), so only that band is cleared and composited.
- **Sleeping** (main/loop.js): the game runs only when something is due. A new countdown in the rules needs its due
  time in `nextDue`; anything that animates needs `busy()` to say so.
- **The tests are the contract:** they drive the page through `window.__wh` and the state's shape (G, HS, RS, TD) and
  the DOM's ids and classes. Keep those names; when an internal is renamed, the hook and the tests follow.
