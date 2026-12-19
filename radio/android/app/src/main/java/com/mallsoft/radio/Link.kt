package com.mallsoft.radio

import android.os.Handler
import android.os.Looper
import android.os.SystemClock
import org.json.JSONObject
import java.io.BufferedInputStream
import java.io.InputStream
import java.io.OutputStream
import java.net.InetAddress
import java.net.ServerSocket
import java.net.Socket
import java.security.MessageDigest
import java.util.Base64

/**
 * The link to MallSort: a WebSocket on the phone itself (127.0.0.1, [PORT]) that the game, in the phone's browser,
 * talks to while the radio's service runs. One game at a time; a newer one takes the place of the last.
 *
 * The game says hello (with whether the radio pauses when the player leaves it), then "here" while it's in front
 * (again every 2 s) and "away" when it goes out of sight (toRadio when its media button opens the radio's screen).
 * It can also play, pause, skip, go back, seek, thumb the song, set the music's volume, and ask where the song is.
 * The radio sends it a state message on every change: playing, the song, its thumb, the music's volume, whether
 * the game started this playback, and whether a play from the game still works without a tap (Android lets a paused radio come back from the background only for a
 * while after the pause).
 *
 * While the game is in front and the radio plays, the game also keeps a copy to fall back on: the song's id and
 * position (it plays the same file from the same spot), and every [TAP_MS] the last 15 s of the ambience as one binary
 * message (16-bit stereo at 24 kHz), which it fades out if the radio stops.
 *
 * While the game is played (in front, or its media button has the radio's screen up), it steers the music: the
 * breathing swell is on, and each "here" carries its warmth (0 to 1). Otherwise the radio lets both ease away.
 *
 * Who started the playback decides whether leaving the game pauses it: only a play from the game (its media button,
 * its launch on start, or a play over the link) does, and only with its pause option on. While the radio's own
 * screen is in front, it never pauses for the game; the radio's screen going away with the game not back within
 * [BACK_MS] counts as leaving.
 */
object Link {
    const val PORT = 47807
    /** The pages that may connect: the game's website, and the game served on the phone or a computer for testing. */
    private val ORIGINS = setOf("https://szk5334.github.io", "http://localhost:8765", "http://127.0.0.1:8765")
    private const val GONE_MS = 10_000L
    private const val AWAY_MS = 1_500L
    private const val BACK_MS = 3_000L
    /** How long after a pause the radio can play again from the background (Media3 keeps the service in front). */
    private const val RESUME_MS = 9 * 60_000L
    private const val TAP_MS = 20_000L

    private val main = Handler(Looper.getMainLooper())
    private var server: ServerSocket? = null
    private var client: Client? = null
    private lateinit var radio: Radio
    private var play: (() -> Unit)? = null
    private var pause: (() -> Unit)? = null

    /** The game's own option: pause the radio when the player leaves the game. */
    private var pauseOnLeave = true
    /** The game in front, as it last said. */
    private var gameHere = false
    /** The radio's own screen in front. */
    private var screenUp = false
    /** The radio's screen was opened by the game, so it shows the way back. */
    var fromGame = false
        private set
    private var pausedAt = 0L
    /** The radio is paused because the player left the game, so the game coming back plays it again. */
    private var leftPause = false
    /** Away to the radio's own screen from the game's media button: the game still counts as played. */
    private var toRadio = false
    private var warmth = 0f
    private fun steer() = radio.steer(client != null && (gameHere || toRadio), warmth)
    private val listeners = mutableListOf<() -> Unit>()

    val connected get() = client != null

    private val onRadio: () -> Unit = {
        if (!radio.playing && pausedAt == 0L) pausedAt = SystemClock.elapsedRealtime()
        if (radio.playing) { pausedAt = 0L; leftPause = false }
        send()
    }
    private val tap: Runnable = object : Runnable {
        override fun run() {
            val c = client ?: return
            if (gameHere && radio.playing && radio.ambienceOn) {
                val a = radio.ambience()
                Thread {
                    val b = java.nio.ByteBuffer.allocate(a.size * 2).order(java.nio.ByteOrder.LITTLE_ENDIAN)
                    b.asShortBuffer().put(a)
                    c.sendBinary(b.array())
                }.start()
            }
            main.postDelayed(this, TAP_MS)
        }
    }
    private val gone = Runnable { client?.close(); lost() }
    private val leave = Runnable { if (!gameHere && !screenUp && radio.byGame && pauseOnLeave && radio.playing) { pause?.invoke(); leftPause = true; send() } }

    /** Starts listening; play and pause go through the service's player, so audio focus and the notification follow. */
    fun start(r: Radio, onPlay: () -> Unit, onPause: () -> Unit) {
        radio = r; play = onPlay; pause = onPause
        if (server != null) return
        radio.addListener(onRadio)
        val s = try { ServerSocket(PORT, 2, InetAddress.getByName("127.0.0.1")) } catch (e: Exception) { return }
        server = s
        Thread({
            while (!s.isClosed) {
                val sock = try { s.accept() } catch (e: Exception) { break }
                Thread({ Client(sock).run() }, "link-client").start()
            }
        }, "link").start()
    }

    fun stop() {
        main.removeCallbacksAndMessages(null)
        if (::radio.isInitialized) radio.removeListener(onRadio)
        client?.close(); client = null
        server?.close(); server = null
    }

    fun addListener(l: () -> Unit) { listeners += l }
    fun removeListener(l: () -> Unit) { listeners -= l }
    private fun changed() = listeners.toList().forEach { it() }

    /** The game opened the radio's screen (true), or the player did from the launcher (false). */
    fun openedByGame(yes: Boolean) { if (fromGame != yes) { fromGame = yes; changed() } }

    /** The radio's screen in front or not. */
    fun screen(up: Boolean) {
        screenUp = up
        if (!up && toRadio) { toRadio = false; steer() }
        main.removeCallbacks(leave)
        if (!up && !gameHere) main.postDelayed(leave, BACK_MS)
    }

    private fun lost() {
        client = null
        gameHere = false
        toRadio = false
        steer()
        main.removeCallbacks(gone)
        main.removeCallbacks(leave)
        main.removeCallbacks(tap)
        leave.run()
        changed()
    }

    private fun adopt(c: Client) {
        if (client !== c) { client?.close(); client = c; changed() }
        main.removeCallbacks(gone)
        main.postDelayed(gone, GONE_MS)
        send()
        main.removeCallbacks(tap)
        main.postDelayed(tap, 1_000)
    }

    private fun onMessage(c: Client, text: String) {
        val m = try { JSONObject(text) } catch (e: Exception) { return }
        if (client !== c) return
        main.removeCallbacks(gone)
        main.postDelayed(gone, GONE_MS)
        when (m.optString("t")) {
            "hello" -> { pauseOnLeave = m.optBoolean("pauseOnLeave", true); gameHere = true; steer(); send() }
            "here" -> {
                gameHere = true; toRadio = false; main.removeCallbacks(leave)
                if (m.has("warmth")) warmth = m.optDouble("warmth", 0.0).toFloat()
                steer()
            }
            // away to the radio's own screen (the game's media button): the radio plays on until that screen goes too
            "away" -> {
                gameHere = false
                main.removeCallbacks(leave)
                toRadio = m.optBoolean("toRadio")
                if (toRadio) screenUp = true else main.postDelayed(leave, AWAY_MS)
                steer()
            }
            "pauseOnLeave" -> pauseOnLeave = m.optBoolean("on", true)
            "play" -> if (!radio.playing && canResume()) { radio.gameStart = true; play?.invoke() }
            "pause" -> pause?.invoke()
            "next" -> radio.next()
            "back" -> radio.back()
            "seek" -> radio.seek(m.optDouble("sec", 0.0))
            "rate" -> radio.current?.let { radio.rate(it.id, m.optInt("value")); send() }
            "music" -> { radio.setLevel(Engine.MUSIC, m.optDouble("level", 5.0).toFloat().coerceIn(0f, 10f)); send(); changed() }
            "pos" -> client?.send(JSONObject().put("t", "pos").put("pos", radio.songPos()).put("dur", radio.songDur()).toString())
        }
    }

    private fun canResume() = radio.playing || (pausedAt != 0L && SystemClock.elapsedRealtime() - pausedAt < RESUME_MS)

    private fun send() {
        val c = client ?: return
        val s = radio.current
        c.send(JSONObject().apply {
            put("t", "state")
            put("playing", radio.playing)
            put("title", s?.title ?: "")
            put("artist", s?.list ?: "")
            put("song", s?.id ?: "")
            put("scape", radio.scape)
            put("pos", radio.songPos())
            put("rating", s?.let { radio.rating(it.id) } ?: "none")
            put("music", radio.level(Engine.MUSIC).toDouble())
            put("byGame", radio.byGame)
            put("canPlay", canResume())
            put("leftPause", leftPause && !radio.playing)
        }.toString())
    }

    /** One connection: the HTTP upgrade, then text frames in (masked, as every browser sends them) and out. */
    private class Client(private val sock: Socket) {
        private lateinit var out: OutputStream
        @Volatile private var open = true

        fun run() {
            try {
                sock.tcpNoDelay = true
                val inp = BufferedInputStream(sock.getInputStream())
                out = sock.getOutputStream()
                if (!handshake(inp)) { sock.close(); return }
                main.post { adopt(this) }
                while (open) {
                    val b0 = inp.read(); val b1 = inp.read()
                    if (b0 < 0 || b1 < 0) break
                    val op = b0 and 0x0f
                    var len = (b1 and 0x7f).toLong()
                    if (len == 126L) len = ((inp.read() shl 8) or inp.read()).toLong()
                    else if (len == 127L) { len = 0; repeat(8) { len = (len shl 8) or inp.read().toLong() } }
                    if (len > 65536) break
                    val mask = if (b1 and 0x80 != 0) ByteArray(4).also { readFully(inp, it) } else null
                    val data = ByteArray(len.toInt()).also { readFully(inp, it) }
                    if (mask != null) for (i in data.indices) data[i] = (data[i].toInt() xor mask[i % 4].toInt()).toByte()
                    when (op) {
                        0x1 -> { val t = String(data, Charsets.UTF_8); main.post { onMessage(this, t) } }
                        0x8 -> break
                        0x9 -> frame(0xA, data)
                    }
                }
            } catch (e: Exception) { }
            close()
            main.post { if (client === this) lost() }
        }

        private fun handshake(inp: InputStream): Boolean {
            val lines = mutableListOf<String>()
            val sb = StringBuilder()
            while (lines.size < 64) {
                val c = inp.read()
                if (c < 0) return false
                if (c == '\n'.code) { val l = sb.toString().trimEnd('\r'); sb.clear(); if (l.isEmpty()) break; lines += l }
                else if (sb.length < 4096) sb.append(c.toChar())
            }
            val h = lines.drop(1).mapNotNull { l -> l.indexOf(':').takeIf { it > 0 }?.let { l.substring(0, it).trim().lowercase() to l.substring(it + 1).trim() } }.toMap()
            val key = h["sec-websocket-key"] ?: return false
            if (h["origin"] !in ORIGINS) {
                out.write("HTTP/1.1 403 Forbidden\r\nContent-Length: 0\r\n\r\n".toByteArray()); return false
            }
            val accept = Base64.getEncoder().encodeToString(
                MessageDigest.getInstance("SHA-1").digest((key + "258EAFA5-E914-47DA-95CA-C5AB0DC85B11").toByteArray()),
            )
            out.write("HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Accept: $accept\r\n\r\n".toByteArray())
            out.flush()
            return true
        }

        fun send(text: String) { if (open) Thread { frame(0x1, text.toByteArray()) }.start() }
        fun sendBinary(data: ByteArray) { if (open) frame(0x2, data) }

        @Synchronized private fun frame(op: Int, data: ByteArray) {
            try {
                val b0 = (0x80 or op).toByte()
                val head = when {
                    data.size < 126 -> byteArrayOf(b0, data.size.toByte())
                    data.size < 65536 -> byteArrayOf(b0, 126, (data.size shr 8).toByte(), data.size.toByte())
                    else -> byteArrayOf(b0, 127, 0, 0, 0, 0, (data.size shr 24).toByte(), (data.size shr 16).toByte(), (data.size shr 8).toByte(), data.size.toByte())
                }
                out.write(head)
                out.write(data)
                out.flush()
            } catch (e: Exception) { close() }
        }

        fun close() { open = false; try { sock.close() } catch (e: Exception) { } }

        private fun readFully(inp: InputStream, b: ByteArray) {
            var n = 0
            while (n < b.size) { val r = inp.read(b, n, b.size - n); if (r < 0) throw java.io.EOFException(); n += r }
        }
    }
}
