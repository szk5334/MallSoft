package com.mallsoft.radio

import android.content.res.AssetManager

/**
 * The native sound engine (src/main/cpp): the music, Rain, Noise, ATC, the PA and the fans mixed on Android's audio
 * thread. It plays the songs it's sent, in order, and calls back from its own threads when one starts, when it has room
 * for another and when one couldn't be opened.
 */
class Engine(assets: AssetManager, seed: Int, private val listener: Listener) {
    interface Listener {
        fun onSongStarted(id: String)
        fun onSongNeeded()
        fun onSongFailed(id: String)
    }

    private var handle = nativeCreate(assets, seed)

    fun play() = nativePlay(handle)
    fun pause() = nativePause(handle)
    fun setLevel(layer: Int, level: Float) = nativeSetLevel(handle, layer, level)
    fun cue(id: String, uri: String, gain: Float) = nativeCue(handle, id, uri, gain)
    /** This song next, in place of any cued and not yet started, from at seconds into it. */
    fun replaceNext(id: String, uri: String, gain: Float, at: Double = 0.0) = nativeReplaceNext(handle, id, uri, gain, at)
    /** Hands over to the next song (with the crossfade) as soon as it's ready. */
    fun skip() = nativeSkip(handle)
    /** How far into the song playing the music is, in seconds of the song. */
    fun songPos(): Double = nativeSongPos(handle)
    /** How long the song playing is, in seconds of the song (0 if unknown). */
    fun songDur(): Double = nativeSongDur(handle)
    /** The player's screen is up: the stream keeps a short buffer and the spectrum listens. */
    fun setShowing(on: Boolean) = nativeSetShowing(handle, on)
    /** The spectrum's bars, 0 to 255 each, for what the speaker plays now. */
    fun spectrum(bars: Int): ByteArray = nativeSpectrum(handle, bars)
    /** The stream's buffer now and the phone's own, in frames, and how many times it ran dry. */
    fun buffer(): IntArray = nativeBuffer(handle)
    fun duck(gain: Float) = nativeDuck(handle, gain)
    /** The song's key for the pad: 0–11 a major key's tonic (C = 0), 12–23 a minor key's + 12, −1 none. */
    fun setKey(key: Int) = nativeSetKey(handle, key)
    /**
     * MallSort steering the music while it's played: on, the music breathes (±1.2 dB, one swell every 11 s) and warmth
     * (0 to 1) brightens it a little and brings in a soft pad in its key that breathes with it; off, both ease away.
     */
    fun steer(on: Boolean, warmth: Float) = nativeSteer(handle, on, warmth)
    /** The ambience of the last 15 s (Rain, Noise and the fans), 16-bit stereo at 24 kHz, oldest first. */
    fun ambience(): ShortArray = nativeAmbience(handle)
    /**
     * The render's costs since the engine started: nanoseconds in the music, the soundscape, Rain, Noise and the mix,
     * then the total, the frames and callbacks, and the slowest callback's nanoseconds and frames.
     */
    fun stats(): LongArray = nativeStats(handle)
    /** The soundscapes the music can play through, as tools/radio-data.mjs writes them. */
    fun setScapes(text: String) = nativeSetScapes(handle, text)
    /** The one it plays through now; false if there's no such one. */
    fun setScape(id: String) = nativeSetScape(handle, id)
    /** The ATC exchanges and PA messages, as tools/radio-data.mjs writes them, and where their clips live. */
    fun setSpeech(text: String, atcBase: String, paBase: String) = nativeSetSpeech(handle, text, atcBase, paBase)
    fun release() {
        if (handle != 0L) nativeDestroy(handle)
        handle = 0L
    }

    @Suppress("unused")  // called from the engine's threads
    private fun onEngineEvent(event: Int, id: String) {
        when (event) {
            1 -> listener.onSongStarted(id)
            2 -> listener.onSongNeeded()
            3 -> listener.onSongFailed(id)
        }
    }

    private external fun nativeCreate(assets: AssetManager, seed: Int): Long
    private external fun nativeDestroy(h: Long)
    private external fun nativePlay(h: Long)
    private external fun nativePause(h: Long)
    private external fun nativeSetLevel(h: Long, layer: Int, level: Float)
    private external fun nativeCue(h: Long, id: String, uri: String, gain: Float)
    private external fun nativeSkip(h: Long)
    private external fun nativeReplaceNext(h: Long, id: String, uri: String, gain: Float, at: Double)
    private external fun nativeSongPos(h: Long): Double
    private external fun nativeSongDur(h: Long): Double
    private external fun nativeSetShowing(h: Long, on: Boolean)
    private external fun nativeSpectrum(h: Long, bars: Int): ByteArray
    private external fun nativeBuffer(h: Long): IntArray
    private external fun nativeDuck(h: Long, gain: Float)
    private external fun nativeAmbience(h: Long): ShortArray
    private external fun nativeSetKey(h: Long, key: Int)
    private external fun nativeSteer(h: Long, on: Boolean, warmth: Float)
    private external fun nativeStats(h: Long): LongArray
    private external fun nativeSetScapes(h: Long, text: String)
    private external fun nativeSetScape(h: Long, id: String): Boolean
    private external fun nativeSetSpeech(h: Long, text: String, atcBase: String, paBase: String)

    companion object {
        const val MUSIC = 0
        const val RAIN = 1
        const val NOISE = 2
        const val ATC = 3
        const val PA = 4
        const val FAN = 5
        const val HVAC = 6
        init { System.loadLibrary("radioengine") }
    }
}
