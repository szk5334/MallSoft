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
 * The shuffle is the game's (view/music.js): a bag of every song that's on, each heard once before any comes again, the
 * song that ends a pass sitting out the next; each next song drawn from those within 6% of the last one's tempo (half
 * and double time count as the same), or the nearest in tempo when none is that close. A song is on when its playlist,
 * its tempo and its rating (its thumb) all are; a liked song comes twice in the bag. When what's on changes, the song
 * waiting is drawn again, and a song playing that's now off hands over at once.
 */
class Radio private constructor(context: Context) {
    class Scape(val id: String, val name: String)
    class Song(val id: String, val title: String, val list: String, val gain: Float, val bpm: Double, val tempo: String, val key: Int) {
        val listId: String get() = id.substringBefore('/')
    }
    class Choice(val id: String, val name: String)
    /** Chips that turn songs on and off, kept on the phone as the ones off; the last one on can't be turned off. */
    inner class Filter(private val key: String, val choices: List<Choice>, offAtFirst: Set<String>) {
        private val off: MutableSet<String> = (prefs.getString(key, null)?.split(',') ?: offAtFirst.toList())
            .filter { id -> choices.any { it.id == id } }.toMutableSet()
            .let { if (it.size >= choices.size) mutableSetOf() else it }
        fun on(id: String) = id !in off
        fun set(id: String, on: Boolean): Boolean {
            if (choices.none { it.id == id }) return false
            if (!on && choices.all { it.id == id || it.id in off }) return false
            if (on) off.remove(id) else off.add(id)
            prefs.edit().putString(key, off.joinToString(",")).apply()
            reshuffle()
            return true
        }
    }

    private val app = context.applicationContext
    private val main = Handler(Looper.getMainLooper())
    private val prefs = app.getSharedPreferences("radio", Context.MODE_PRIVATE)
    private val songs: List<Song>
    private val byId: Map<String, Song>
    private val engine: Engine

    private var bag = mutableListOf<String>()
    private var last: String? = null
    private val cued = ArrayDeque<String>()
    private val hist = ArrayDeque<String>()
    private var failures = 0
    // the thumbs: 1 liked, −1 disliked
    private val ratings = mutableMapOf<String, Int>()
    val playlists: Filter
    val tempos: Filter
    val rated: Filter

    var current: Song? = null
        private set
    val upcoming: Song? get() = cued.firstOrNull()?.let { byId[it] }
    var playing = false
        private set
    /** The playback playing (or last played) was started by MallSort, so leaving the game may pause it (Link). */
    var byGame = false
    /** The next play comes from MallSort. */
    var gameStart = false
    private val levels = FloatArray(KEYS.size)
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
            Song(s.getString("id"), s.getString("title"), s.getString("list"), s.getDouble("gain").toFloat(), s.getDouble("bpm"), s.getString("tempo"), s.optInt("key", -1))
        }
        byId = songs.associateBy { it.id }
        val pl = data.getJSONArray("playlists")
        playlists = Filter("musOff", (0 until pl.length()).map { pl.getJSONObject(it).let { p -> Choice(p.getString("id"), p.getString("name")) } }, emptySet())
        tempos = Filter("tempoOff", TEMPOS, emptySet())
        rated = Filter("rateOff", RATES, setOf("down"))
        runCatching {
            val r = JSONObject(prefs.getString("rate", "{}")!!)
            r.keys().forEach { k -> val v = r.optInt(k); if (k in byId && (v == 1 || v == -1)) ratings[k] = v }
        }
        engine = Engine(app.assets, System.nanoTime().toInt(), object : Engine.Listener {
            override fun onSongStarted(id: String) = main.post { started(id) }.let { }
            override fun onSongNeeded() = main.post { cueNext() }.let { }
            override fun onSongFailed(id: String) = main.post { failed(id) }.let { }
        })
        engine.setSpeech(data.getString("speechText"), SPEECH_BASE + "atc/", SPEECH_BASE + "pa/")
        DEFAULTS.forEachIndexed { k, d -> levels[k] = prefs.getFloat(KEYS[k], d); engine.setLevel(k, levels[k]) }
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

    fun play() {
        if (playing) return
        playing = true
        engine.play()
        // a song turned off while paused hands over as it comes back
        current?.let { if (!songIn(it.id)) engine.skip() }
        changed()
    }
    fun pause() { if (playing) { playing = false; engine.pause(); changed() } }
    fun next() = engine.skip()
    /** Back: within a song's first 3 s, the song before; else this one from its top. */
    fun back() {
        val cur = current ?: return
        if (engine.songPos() > BACK_SECS || hist.size < 2) { playNow(cur.id); return }
        hist.removeLast()
        playNow(hist.removeLast())
    }
    /** The song playing from sec seconds in, over the crossfade. */
    fun seek(sec: Double) {
        val cur = current ?: return
        val dur = engine.songDur()
        playNow(cur.id, if (dur > 2) sec.coerceIn(0.0, dur - 2) else 0.0)
    }
    /** A song now (from at seconds in), over the crossfade; the shuffle carries on after it. */
    fun playNow(id: String, at: Double = 0.0) {
        val s = byId[id] ?: return
        cued.clear(); cued.addLast(id)
        engine.replaceNext(id, MUSIC_BASE + id + ".webm", s.gain, at)
        engine.skip()
        changed()
    }

    /** A song's thumb: "up", "down" or "none"; and setting it (a song playing that's now off hands over at once). */
    fun rating(id: String) = when (ratings[id]) { 1 -> "up"; -1 -> "down"; else -> "none" }
    fun rate(id: String, v: Int) {
        if (id !in byId) return
        if (v == 1 || v == -1) ratings[id] = v else ratings.remove(id)
        prefs.edit().putString("rate", JSONObject(ratings as Map<*, *>).toString()).apply()
        reshuffle()
    }

    // a song on by its playlist and tempo, and by its rating too; with none rated the way Rated asks, ratings are let be
    private fun onBut(s: Song) = playlists.on(s.listId) && tempos.on(s.tempo)
    private fun songsOn(): List<String> {
        val by = songs.filter { onBut(it) }
        return by.filter { rated.on(rating(it.id)) }.ifEmpty { by }.map { it.id }
    }
    private fun songIn(id: String) = id in songsOn()

    // what the shuffle draws from changed: a new bag, the song waiting drawn again, a song now off handed over at once
    private fun reshuffle() {
        bag.clear()
        if (current == null && cued.isEmpty()) { changed(); return }
        val id = draw()
        cued.clear(); cued.addLast(id)
        engine.replaceNext(id, MUSIC_BASE + id + ".webm", byId.getValue(id).gain)
        current?.let { if (playing && !songIn(it.id)) engine.skip() }
        changed()
    }
    fun duck(on: Boolean) = engine.duck(if (on) DUCK else 1f)

    fun level(layer: Int) = levels[layer]
    /** The engine's render costs (Engine.stats). */
    fun engineStats(): LongArray = engine.stats()
    /**
     * A layer's volume, heard at once. A fader sends one a frame while it moves, so this tells no listeners (the
     * volumes aren't in the media session); the caller gets the new state back.
     */
    fun setLevel(layer: Int, level: Float) {
        levels[layer] = level.coerceIn(0f, 10f)
        engine.setLevel(layer, levels[layer])
        prefs.edit().putFloat(KEYS[layer], levels[layer]).apply()
    }

    /** The player's screen is up (the short buffer and the spectrum) or not. */
    fun setShowing(on: Boolean) = engine.setShowing(on)
    fun spectrum(bars: Int): ByteArray = engine.spectrum(bars)
    fun songPos(): Double = engine.songPos()
    fun ambience(): ShortArray = engine.ambience()
    /** MallSort playing: the breathing swell on, and its warmth (0 to 1); off, both ease away. */
    fun steer(on: Boolean, warmth: Float) = engine.steer(on, warmth)
    /** Rain, Noise, Box Fan or HVAC up. */
    val ambienceOn get() = listOf(Engine.RAIN, Engine.NOISE, Engine.FAN, Engine.HVAC).any { levels[it] > 0 }
    fun songDur(): Double = engine.songDur()
    fun buffer(): IntArray = engine.buffer()

    fun setScape(id: String) {
        if (id == scape || !engine.setScape(id)) return
        scape = id
        prefs.edit().putString("scape", id).apply()
        changed()
    }

    private fun started(id: String) {
        failures = 0
        if (id in cued) while (cued.removeFirst() != id) { }
        current = byId[id]
        current?.let { engine.setKey(it.key) }
        if (hist.lastOrNull() != id) { hist.addLast(id); if (hist.size > HIST) hist.removeFirst() }
        changed()
    }

    private fun failed(id: String) {
        // one drawn again since is already on its way
        if (!cued.remove(id)) return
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
            val on = songsOn()
            val all = on + on.filter { ratings[it] == 1 }
            bag = (if (on.size > 1) all.filter { it != last } else all).toMutableList()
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
        /** The ATC and PA clips, which ship in the app. */
        const val SPEECH_BASE = "asset:///music/"
        private val KEYS = arrayOf("music", "rain", "noise", "atc", "pa", "fan", "hvac")
        private val DEFAULTS = floatArrayOf(5f, 0f, 0f, 3f, 3f, 0f, 0f)
        private val NEAR = ln(1.06) / ln(2.0)
        private val TEMPOS = listOf(Choice("slow", "Slow"), Choice("mid", "Mid"), Choice("up", "Upbeat"))
        private val RATES = listOf(Choice("up", "Liked"), Choice("none", "Undecided"), Choice("down", "Disliked"))
        private const val BACK_SECS = 3.0
        private const val HIST = 60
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
