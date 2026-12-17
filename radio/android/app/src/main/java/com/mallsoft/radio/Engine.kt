package com.mallsoft.radio

import android.content.res.AssetManager

/**
 * The native sound engine (src/main/cpp): the music, Storm and Noise mixed on Android's audio thread. It plays the
 * songs it's sent, in order, and calls back from its own threads when one starts, when it has room for another and
 * when one couldn't be opened.
 */
class Engine(assets: AssetManager, storm: Storm, seed: Int, private val listener: Listener) {
    interface Listener {
        fun onSongStarted(id: String)
        fun onSongNeeded()
        fun onSongFailed(id: String)
    }

    /** The storm's recordings: the bed's and the claps' files, the bed's length and loudness, the claps' gain and spots. */
    class Storm(val bedUri: String, val thunderUri: String, val bedSecs: Double, val lufs: Double, val clapGain: Double, val claps: DoubleArray)

    private var handle = nativeCreate(assets, storm.bedUri, storm.thunderUri, storm.bedSecs, storm.lufs, storm.clapGain, storm.claps, seed)

    fun play() = nativePlay(handle)
    fun pause() = nativePause(handle)
    fun setLevel(layer: Int, level: Float) = nativeSetLevel(handle, layer, level)
    fun cue(id: String, uri: String, gain: Float) = nativeCue(handle, id, uri, gain)
    fun skip() = nativeSkip(handle)
    fun duck(gain: Float) = nativeDuck(handle, gain)
    /** The soundscapes the music can play through, as tools/radio-data.mjs writes them. */
    fun setScapes(text: String) = nativeSetScapes(handle, text)
    /** The one it plays through now; false if there's no such one. */
    fun setScape(id: String) = nativeSetScape(handle, id)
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

    private external fun nativeCreate(assets: AssetManager, bedUri: String, thunderUri: String, bedSecs: Double, lufs: Double, clapGain: Double, claps: DoubleArray, seed: Int): Long
    private external fun nativeDestroy(h: Long)
    private external fun nativePlay(h: Long)
    private external fun nativePause(h: Long)
    private external fun nativeSetLevel(h: Long, layer: Int, level: Float)
    private external fun nativeCue(h: Long, id: String, uri: String, gain: Float)
    private external fun nativeSkip(h: Long)
    private external fun nativeDuck(h: Long, gain: Float)
    private external fun nativeSetScapes(h: Long, text: String)
    private external fun nativeSetScape(h: Long, id: String): Boolean

    companion object {
        const val MUSIC = 0
        const val STORM = 1
        const val NOISE = 2
        init { System.loadLibrary("radioengine") }
    }
}
