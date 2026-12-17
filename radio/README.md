# MallCore Radio

An offline music radio and alarm clock for Android, built with Capacitor: the screens are web pages in `www/`,
playback lives in a native Media3 service so it keeps going with the screen off, and the sound comes from a C++
engine on Android's audio thread.

- `www/`: the screens (Windows 95 chrome in Catppuccin Mocha). `radio.js` drives the native `Radio` plugin.
- `android/app/src/main/java/com/mallsoft/radio/`:
  - `Radio.kt`: the radio itself: the engine, the shuffle (the game's: tempo-matched, with its Playlists, Tempo and
    Rated filters and the thumbs), back and next, the volumes. Everything else works through it.
  - `Engine.kt`: the native engine's Kotlin side.
  - `RadioService.kt` and `RadioPlayer.kt`: the playback service and the radio as Media3 sees it, for the lock-screen,
    notification and Bluetooth controls; audio focus and headphones coming out.
  - `RadioPlugin.kt`: the screens' remote control (play, pause, next, back, the thumbs, the filters' chips, the
    volumes, state events, the installed version, opening links, the soundscape).
  - `Stats.kt`: the Stats panel's numbers (five taps on the version line): the engine's render cost by part, the
    app's CPU and the battery's drain, as a report to copy.
  - `MainActivity.kt`: the WebView host.
- `android/app/src/main/cpp/`: the sound engine.
  - `engine/`: plain C++, also built on Linux by the tests. `engine.cpp` mixes the music (two voices crossing ½ s
    before each song ends), Rain, Noise, ATC and the PA through the game's filters and levels, the music through its
    soundscape;
    `rain.h` makes the rain live (patches of drop impacts around the listener, a far-field hiss, moving objects
    shading and reflecting it, its weight drifting with the mood; docs/mallcore-rain-thunder-design.md); `scape.h` plays the game's soundscapes live (the
    stages, the tape and the feedback-delay-network room, which rings out under the next one when they change) and
    places the rain in each (what the walls let through, the room's echo, Vapor's slower fall);
    `speech.h` is the game's ATC and PA (`view/atc.js`, `view/pa.js`): each transmission's radio chain and each
    announcement's phone line, chime and ceiling speakers, rendered whole on the loader thread from the clips, and
    when each comes, as the game times them; `dsp.h` holds the models of the Web Audio nodes and the game's noise and rng.
  - `android/`: the AAudio stream (power-saving mode, closed 2 s after there's nothing to hear), the decoders
    (Android's own, Opus in WebM) and the JNI bridge.
- `engine-tests/run.py`: the engine against what it models (scipy's Butterworth, the game's JS in node, the Web
  Audio spec), each soundscape's room against the game's `roomIR` and each whole chain against a model of the game's
  graph, ATC and the PA against the game's own code (`game.mjs`: the pure parts in node, the Web Audio parts in
  Chromium through Playwright) on the same draws, and their schedule; the rain's level and spectrum and its placement
  in each soundscape, a mix of real files, and the render's CPU cost. About 30 s.
- Data: `tools/radio-data.mjs` writes `radio-data.json` (the songs, the soundscapes, ATC's exchanges and the PA's
  messages) from the game's `data/music.js`, `scapes.js`, `atc.js` and `pa.js`. The songs stream from the game's site
  until the library downloads them; the ATC and PA clips (`mallsort/music/atc/`, `pa/`, about 4.5 MB) ship in the
  app, copied in at build time.

## Building
GitHub builds every push that touches `radio/` (`.github/workflows/radio.yml`), signs the APK and publishes it:
`main` as release `radio-v0.2.<build>`, any other branch as the prerelease `radio-test-<build>` (one at a time). The
app checks the releases on launch and offers a newer APK. Signing uses the repository secrets `RADIO_KEYSTORE`
(base64 of the PKCS12 keystore, alias `mallcore-radio`) and `RADIO_KEY_PASSWORD`. Every build must be signed with
that same key, or phones refuse it as an update.

Locally (Node 24+, JDK 21, Android SDK with platform 37, NDK and CMake):

    cd radio && npm ci && npm run sync
    cd android && ./gradlew assembleDebug

`npm run sync` writes the radio's data and copies `www/` into the app; run it after changing either. The engine
needs the NDK and CMake versions named in `android/app/build.gradle`.
