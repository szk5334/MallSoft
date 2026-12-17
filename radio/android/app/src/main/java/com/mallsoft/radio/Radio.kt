package com.mallsoft.radio

import android.content.Context
import android.os.Handler
import android.os.Looper
import org.json.JSONObject
import kotlin.math.abs
import kotlin.math.ln
import kotlin.math.min

/**
 * The radio: the engine, what it plays next, and the volumes, one for the whole app. The playback service and the
 * screens both work through it; every change reaches its listeners on the main thread.
 *
 * The shuffle is the game's (view/music.js): a bag of every song, each heard once before any comes again, the song
 * that ends a pass sitting out the next; each next song drawn from those within 6% of the last one's tempo (half and
 * double time count as the same), or the nearest in tempo when none is that close.
 */
class Radio private constructor(context: Context) {
    class Scape(val id: String, val name: String)
    class Song(val id: String, val title: String, val list: String, val gain: Float, val bpm: Double)

    private val app = context.applicationContext
    private val main = Handler(Looper.getMainLooper())
    private val prefs = app.getSharedPreferences("radio", Context.MODE_PRIVATE)
    private val songs: List<Song>
    private val byId: Map<String, Song>
    private val engine: Engine

    private var bag = mutableListOf<String>()
    private var last: String? = null
    private val cued = ArrayDeque<String>()
    private var failures = 0

    var current: Song? = null
        private set
    val upcoming: Song? get() = cued.firstOrNull()?.let { byId[it] }
    var playing = false
        private set
    private val levels = FloatArray(3)
    /** Whether the rain moves: its nearest patches orbiting, objects passing between it and the listener. */
    var rainMotion = true
        private set
    /** The soundscapes the music can play through (the game's), and the one it does. */
    val scapes: List<Scape>
    var scape: String = SCAPE_DEFAULT
        private set
    private val listeners = mutableListOf<() -> Unit>()

    init {
        val data = JSONObject(app.assets.open("radio-data.json").bufferedReader().use { it.readText() })
        val list = data.getJSONArray("songs")
        songs = (0 until list.length()).map {
            val s = list.getJSONObject(it)
            Song(s.getString("id"), s.getString("title"), s.getString("list"), s.getDouble("gain").toFloat(), s.getDouble("bpm"))
        }
        byId = songs.associateBy { it.id }
        engine = Engine(app.assets, System.nanoTime().toInt(), object : Engine.Listener {
            override fun onSongStarted(id: String) = main.post { started(id) }.let { }
            override fun onSongNeeded() = main.post { cueNext() }.let { }
            override fun onSongFailed(id: String) = main.post { failed(id) }.let { }
        })
        DEFAULTS.forEachIndexed { k, d -> levels[k] = prefs.getFloat(KEYS[k], d); engine.setLevel(k, levels[k]) }
        rainMotion = prefs.getBoolean("rainMotion", true)
        engine.setRainMotion(rainMotion)
        val sl = data.getJSONArray("scapes")
        scapes = (0 until sl.length()).map { sl.getJSONObject(it).let { s -> Scape(s.getString("id"), s.getString("name")) } }
        engine.setScapes(data.getString("scapeText"))
        scape = prefs.getString("scape", SCAPE_DEFAULT)!!
        if (!engine.setScape(scape)) { scape = SCAPE_DEFAULT; engine.setScape(scape) }
        cueNext()
        cueNext()
    }

    fun addListener(l: () -> Unit) { listeners += l }
    fun removeListener(l: () -> Unit) { listeners -= l }
    private fun changed() = listeners.toList().forEach { it() }

    fun play() { if (!playing) { playing = true; engine.play(); changed() } }
    fun pause() { if (playing) { playing = false; engine.pause(); changed() } }
    fun next() = engine.skip()
    fun duck(on: Boolean) = engine.duck(if (on) DUCK else 1f)

    fun level(layer: Int) = levels[layer]
    fun setLevel(layer: Int, level: Float) {
        levels[layer] = level.coerceIn(0f, 10f)
        prefs.edit().putFloat(KEYS[layer], levels[layer]).apply()
        engine.setLevel(layer, levels[layer])
        changed()
    }

    fun setRainMotion(on: Boolean) {
        if (on == rainMotion) return
        rainMotion = on
        prefs.edit().putBoolean("rainMotion", on).apply()
        engine.setRainMotion(on)
        changed()
    }

    fun setScape(id: String) {
        if (id == scape || !engine.setScape(id)) return
        scape = id
        prefs.edit().putString("scape", id).apply()
        changed()
    }

    private fun started(id: String) {
        failures = 0
        while (cued.isNotEmpty()) if (cued.removeFirst() == id) break
        current = byId[id]
        changed()
    }

    private fun failed(id: String) {
        cued.remove(id)
        // nothing reachable (no connection): try again, more slowly each time, up to a minute apart
        failures++
        main.postDelayed({ cueNext() }, min(60_000L, 1000L shl min(failures, 6)))
    }

    private fun cueNext() {
        val id = draw()
        cued.addLast(id)
        val s = byId.getValue(id)
        engine.cue(id, MUSIC_BASE + id + ".webm", s.gain)
        changed()
    }

    // the next song from the bag (the game's musicCue and musicNext)
    private fun draw(): String {
        if (bag.isEmpty()) {
            val all = songs.map { it.id }
            bag = (if (all.size > 1) all.filter { it != last } else all).toMutableList()
        }
        val nb = bag.filter { it != last }.ifEmpty { bag }
        val b = last?.let { byId[it]?.bpm }
        val pick = if (b == null) nb.random() else {
            val near = nb.filter { gap(byId.getValue(it).bpm, b) <= NEAR }
            if (near.isNotEmpty()) near.random() else {
                val lo = nb.minOf { gap(byId.getValue(it).bpm, b) }
                nb.filter { gap(byId.getValue(it).bpm, b) == lo }.random()
            }
        }
        bag.remove(pick)
        last = pick
        return pick
    }

    companion object {
        /** Where the songs are until the library downloads them: the game's own site. */
        const val MUSIC_BASE = "https://szk5334.github.io/MallSoft/mallsort/music/"
        private val KEYS = arrayOf("music", "rain", "noise")
        private val DEFAULTS = floatArrayOf(5f, 0f, 0f)
        private val NEAR = ln(1.06) / ln(2.0)
        private const val DUCK = 0.2f
        private const val SCAPE_DEFAULT = "mall"

        // how far apart two tempos are, in octaves, half and double time folded together (0 to ½)
        private fun gap(a: Double, b: Double): Double {
            val r = abs(ln(a / b) / ln(2.0)) % 1.0
            return min(r, 1 - r)
        }

        @Volatile private var instance: Radio? = null
        fun of(context: Context): Radio = instance ?: synchronized(this) { instance ?: Radio(context).also { instance = it } }
    }
}
