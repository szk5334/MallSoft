# MallCore Radio

An offline music radio and alarm clock for Android, built with Capacitor: the screens are web pages in `www/`, and
playback lives in a native Media3 service so it keeps going with the screen off.

- `www/`: the screens (Windows 95 chrome in Catppuccin Mocha). `radio.js` drives the native `Radio` plugin.
- `android/app/src/main/java/com/mallsoft/radio/`:
  - `RadioService.kt`: the playback service (ExoPlayer in a `MediaSessionService`), with lock-screen, notification and
    Bluetooth controls.
  - `RadioPlugin.kt`: the screens' remote control (play, pause, state events, the installed version, opening links).
  - `MainActivity.kt`: the WebView host.
- Songs come from `mallsort/music/` at build time (`copyRadioMusic` in `android/app/build.gradle`), so each file is
  in the repo once.

## Building
GitHub builds every push that touches `radio/` (`.github/workflows/radio.yml`), signs the APK and publishes it:
`main` as release `radio-v0.1.<build>`, any other branch as the prerelease `radio-test-<build>` (one at a time). The
app checks the releases on launch and offers a newer APK. Signing uses the repository secrets `RADIO_KEYSTORE`
(base64 of the PKCS12 keystore, alias `mallcore-radio`) and `RADIO_KEY_PASSWORD`. Every build must be signed with
that same key, or phones refuse it as an update.

Locally (Node 24+, JDK 21, Android SDK with platform 37):

    cd radio && npm ci && npx cap sync android
    cd android && ./gradlew assembleDebug

`npx cap sync android` copies `www/` into the app; run it after changing the screens.
