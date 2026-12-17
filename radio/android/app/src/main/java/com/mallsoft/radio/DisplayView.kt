package com.mallsoft.radio

import android.content.Context
import android.graphics.Canvas
import android.graphics.Color
import android.graphics.Paint
import android.graphics.PixelFormat
import android.graphics.Rect
import android.graphics.Typeface
import android.os.Handler
import android.os.HandlerThread
import android.os.SystemClock
import android.view.SurfaceHolder
import android.view.SurfaceView
import kotlin.math.max
import kotlin.math.min
import kotlin.math.roundToInt

/**
 * The player's display: the time, the spectrum, the scrolling title and the lit tags, drawn on a surface of its own
 * that lies over the page's display box. Android composites it alone, so a new frame of the spectrum costs a small
 * drawing on this view's thread and nothing from the page. It draws only while the surface exists (the app in front,
 * the screen on), redraws only what changed (in software; the bars have a small surface of their own, so a spectrum
 * frame repaints only them), and stops once the radio is paused and the bars have fallen.
 *
 * Sizes are the page's CSS pixels times [scale], so it lines up with the page's layout.
 */
class DisplayView(context: Context, private val radio: Radio) : SurfaceView(context), SurfaceHolder.Callback {
    private val thread = HandlerThread("RadioDisplay").also { it.start() }
    private val h = Handler(thread.looper)
    private val font = Typeface.createFromAsset(context.assets, "public/fonts/PixelOperatorMono.ttf")
    private val paint = Paint().apply { isAntiAlias = false; typeface = font }
    private val lock = Any()   // the surface, between drawing and its teardown
    @Volatile private var surfaceUp = false
    @Volatile var scale = 1f
    /** While the scrubber is held, the time it points to (seconds); −1 otherwise. */
    @Volatile var heldTime = -1.0

    // what's drawn, kept on the view's thread
    private val bar = FloatArray(BARS)
    private val cap = FloatArray(BARS)
    private val capHold = FloatArray(BARS)
    private val shown = IntArray(2 * BARS) { -2 }
    private var lastAt = 0L
    private var running = false
    private var dirty = true
    private var timeText = ""
    private var title = ""
    private var titleLoop = ""
    private var step = 0
    private var stepAt = 0L
    private var tags = Tags()
    private val barsBox = Rect()   // where the bars are drawn, in the surface's pixels

    private data class Tags(val scape: String = "", val rain: Boolean = false, val liked: Boolean = false,
                            val list: String = "", val playing: Boolean = false, val hasSong: Boolean = false)

    // the bars: a small surface of their own over the bars' box, so a spectrum frame repaints only them
    @Volatile private var barsUp = false
    private var barsDirty = true
    private val barsSurface = SurfaceView(context).apply {
        setZOrderOnTop(true)
        holder.setFormat(PixelFormat.OPAQUE)
        holder.addCallback(object : SurfaceHolder.Callback {
            override fun surfaceCreated(holder: SurfaceHolder) { barsUp = true; h.post { barsDirty = true; start() } }
            override fun surfaceChanged(holder: SurfaceHolder, format: Int, width: Int, height: Int) { h.post { barsDirty = true; start() } }
            override fun surfaceDestroyed(holder: SurfaceHolder) { synchronized(lock) { barsUp = false } }
        })
    }
    @Volatile private var placedBox = Rect()

    init {
        holder.addCallback(this)
        holder.setFormat(PixelFormat.OPAQUE)
        setZOrderMediaOverlay(true)
    }

    override fun onAttachedToWindow() {
        super.onAttachedToWindow()
        (parent as? android.view.ViewGroup)?.addView(barsSurface, android.view.ViewGroup.LayoutParams(1, 1))
    }

    override fun onDetachedFromWindow() {
        (barsSurface.parent as? android.view.ViewGroup)?.removeView(barsSurface)
        super.onDetachedFromWindow()
    }

    /** Lays the bars' surface over their box, wherever this view is now. Main thread. */
    fun placeBars() {
        val b = placedBox
        if (b.isEmpty) { barsSurface.visibility = android.view.View.GONE; return }
        barsSurface.visibility = android.view.View.VISIBLE
        val lp = barsSurface.layoutParams
        if (lp.width != b.width() || lp.height != b.height()) { lp.width = b.width(); lp.height = b.height(); barsSurface.layoutParams = lp }
        barsSurface.translationX = translationX + b.left
        barsSurface.translationY = translationY + b.top
    }

    /** The radio changed (a song, a tag, play or pause): read it again and draw. Any thread. */
    fun refresh() {
        val song = radio.current
        val t = Tags(
            scape = radio.scapes.firstOrNull { it.id == radio.scape }?.name?.uppercase() ?: "",
            rain = radio.level(Engine.RAIN) > 0,
            liked = song != null && radio.rating(song.id) == "up",
            list = song?.list?.uppercase() ?: "",
            playing = radio.playing,
            hasSong = song != null,
        )
        val text = if (song != null) listOf(song.title, song.list, radio.scapes.firstOrNull { it.id == radio.scape }?.name)
            .filter { !it.isNullOrEmpty() }.joinToString(SEP) else "MallCore Radio"
        h.post {
            if (t != tags) { tags = t; dirty = true }
            if (text != title) { title = text; titleLoop = ""; step = 0; dirty = true }
            start()
        }
    }

    fun release() {
        h.removeCallbacksAndMessages(null)
        thread.quitSafely()
    }

    override fun surfaceCreated(holder: SurfaceHolder) { surfaceUp = true; h.post { dirty = true; shown.fill(-2); start() } }
    override fun surfaceChanged(holder: SurfaceHolder, format: Int, width: Int, height: Int) { h.post { dirty = true; shown.fill(-2); start() } }
    override fun surfaceDestroyed(holder: SurfaceHolder) {
        synchronized(lock) { surfaceUp = false }
        h.removeCallbacksAndMessages(null)
        h.post { running = false }
    }

    private fun start() {
        if (running || !surfaceUp) return
        running = true
        lastAt = 0
        h.post(frame)
    }

    private val frame = object : Runnable {
        override fun run() {
            if (!surfaceUp) { running = false; return }
            val now = SystemClock.uptimeMillis()
            val dt = if (lastAt == 0L) 0f else min(0.2f, (now - lastAt) / 1000f)
            lastAt = now
            var moving = false
            for (b in 0 until BARS) {
                bar[b] = max(0f, bar[b] - dt * 1.6f)
                if (capHold[b] > 0) capHold[b] -= dt else cap[b] = max(0f, cap[b] - dt * 0.9f)
                if (bar[b] > 0 || cap[b] > 0) moving = true
            }
            val playing = radio.playing
            if (playing) {
                val v = radio.spectrum(BARS)
                for (b in 0 until BARS) {
                    val x = (v[b].toInt() and 0xff) / 255f
                    if (x > bar[b]) bar[b] = x
                    if (bar[b] >= cap[b]) { cap[b] = bar[b]; capHold[b] = 0.4f }
                }
            }
            val held = heldTime
            val t = clock(if (held >= 0) held else radio.songPos())
            if (t != timeText) { timeText = t; dirty = true }
            if (playing && now - stepAt >= MARQUEE_MS) { stepAt = now; step++; dirty = dirty || titleLoop.isNotEmpty() }
            draw()
            if (playing || moving || held >= 0) h.postDelayed(this, FRAME_MS) else running = false
        }
    }

    private fun draw() {
        var barsSame = true
        for (b in 0 until BARS) {
            val lit = (bar[b] * SEGS).roundToInt()
            val c = if (cap[b] > 0.02f) min(SEGS - 1, (cap[b] * SEGS).roundToInt()) else -1
            if (shown[b] != lit || shown[BARS + b] != c) { shown[b] = lit; shown[BARS + b] = c; barsSame = false }
        }
        if (barsSame && !dirty && !barsDirty) return
        synchronized(lock) {
            if (dirty && surfaceUp) {
                val c: Canvas? = try { holder.lockCanvas() } catch (e: Exception) { null }
                if (c != null) {
                    dirty = false
                    try { render(c) } finally { holder.unlockCanvasAndPost(c) }
                }
            }
            if ((!barsSame || barsDirty) && barsUp && !barsBox.isEmpty) {
                val c: Canvas? = try { barsSurface.holder.lockCanvas() } catch (e: Exception) { null }
                if (c != null) {
                    barsDirty = false
                    try {
                        c.drawColor(LCD)
                        c.translate(-barsBox.left.toFloat(), -barsBox.top.toFloat())
                        bars(c)
                    } finally { barsSurface.holder.unlockCanvasAndPost(c) }
                }
            }
        }
    }

    // the page's layout in CSS pixels, inside the display's bevel: 10 px padding, a 56 px row of time and bars, the 34 px title, the 24 px tags,
    // 8 px apart
    private fun render(c: Canvas) {
        val s = scale
        val w = width.toFloat()
        c.drawColor(LCD)
        val pad = 10 * s
        // the time
        paint.color = GREEN
        paint.textSize = 32 * s
        val glyph = if (tags.playing) "▶" else if (tags.hasSong) "❚❚" else "■"
        val row1Base = pad + 50 * s
        c.drawText(glyph, pad, row1Base, paint)
        val gw = paint.measureText(glyph) + 8 * s
        paint.textSize = 64 * s
        c.drawText(timeText, pad + gw, row1Base, paint)
        val timeEnd = pad + gw + paint.measureText(timeText)
        // the bars, right of the time: up to 200 px wide
        val sw = min(200 * s, w - pad - (timeEnd + 12 * s))
        if (sw > 40 * s) barsBox.set((w - pad - sw).toInt(), pad.toInt(), (w - pad).toInt() + 1, (pad + 56 * s).toInt() + 1)
        else barsBox.setEmpty()
        if (barsBox != placedBox) {
            placedBox = Rect(barsBox)
            barsDirty = true
            post { placeBars() }
        }
        // the title: still when it fits, else stepping left a character at a time, round and round
        paint.textSize = 32 * s
        paint.color = MAUVE
        val row2Top = pad + 56 * s + 8 * s
        val row2Base = row2Top + 27 * s
        val room = w - 2 * pad
        c.save()
        c.clipRect(pad, row2Top, w - pad, row2Top + 34 * s)
        if (paint.measureText(title) <= room) {
            titleLoop = ""
            c.drawText(title, pad, row2Base, paint)
        } else {
            if (titleLoop.isEmpty()) titleLoop = title + SEP
            val n = titleLoop.length
            val i = step % n
            val ch = paint.measureText(titleLoop) / n
            val visible = (room / ch).toInt() + 2
            val sb = StringBuilder()
            var k = i
            while (sb.length < visible) { sb.append(titleLoop[k]); k = (k + 1) % n }
            c.drawText(sb.toString(), pad, row2Base, paint)
        }
        c.restore()
        // the tags
        paint.textSize = 24 * s
        val row3Base = row2Top + 34 * s + 8 * s + 20 * s
        var x = pad
        fun tag(text: String, color: Int) {
            if (text.isEmpty()) return
            paint.color = color
            c.drawText(text, x, row3Base, paint)
            x += paint.measureText(text) + 16 * s
        }
        tag(tags.scape, GREEN)
        tag("RAIN", if (tags.rain) BLUE else DIM)
        tag("LIKED", if (tags.liked) GREEN else DIM)
        if (tags.list.isNotEmpty()) {
            paint.color = SUB
            val lw = paint.measureText(tags.list)
            if (w - pad - lw >= x) c.drawText(tags.list, w - pad - lw, row3Base, paint)
        }
    }

    private fun bars(c: Canvas) {
        val s = scale
        val sx = barsBox.left.toFloat()
        val top = barsBox.top.toFloat()
        val sw = (barsBox.width() - 1).toFloat()
        val sh = 56 * s
        val bw = sw / BARS
        val segH = sh / SEGS
        for (b in 0 until BARS) {
            val x = sx + (b * bw).roundToInt()
            val xw = max(1f, (bw * 0.75f).roundToInt().toFloat())
            for (i in 0 until shown[b]) {
                paint.color = SEG_COLOR[i]
                val y = top + sh - (i + 1) * segH
                c.drawRect(x, y.roundToInt().toFloat(), x + xw, (y + max(1f, segH * 0.7f)).roundToInt().toFloat(), paint)
            }
            val k = shown[BARS + b]
            if (k >= 0) {
                paint.color = CAP
                val y = top + sh - (k + 1) * segH
                c.drawRect(x, y.roundToInt().toFloat(), x + xw, (y + max(1f, segH * 0.35f)).roundToInt().toFloat(), paint)
            }
        }
    }

    private fun clock(sec: Double): String {
        val t = max(0, sec.toInt())
        return "%02d:%02d".format(t / 60, t % 60)
    }

    companion object {
        const val BARS = 20
        const val SEGS = 14
        const val FRAME_MS = 33L       // the spectrum's frames, about 30 a second
        const val MARQUEE_MS = 250L    // the title's steps
        const val SEP = "  ·  "
        val LCD = Color.parseColor("#11111b")
        val GREEN = Color.parseColor("#a6e3a1")
        val BLUE = Color.parseColor("#89b4fa")
        val MAUVE = Color.parseColor("#cba6f7")
        val DIM = Color.parseColor("#45475a")
        val SUB = Color.parseColor("#a6adc8")
        val CAP = Color.parseColor("#cdd6f4")
        // every bar climbs the same ladder of the palette: green at the bottom through teal, sky, blue, lavender,
        // mauve and pink to red at the top
        private val HUES = intArrayOf(0xa6e3a1, 0x94e2d5, 0x89dceb, 0x89b4fa, 0xb4befe, 0xcba6f7, 0xf5c2e7, 0xf38ba8)
        val SEG_COLOR = IntArray(SEGS) { k ->
            val x = k.toFloat() / (SEGS - 1) * (HUES.size - 1)
            val i = min(HUES.size - 2, x.toInt())
            val t = x - i
            fun ch(c: Int, sh: Int) = (c shr sh) and 0xff
            fun mix(sh: Int) = (ch(HUES[i], sh) * (1 - t) + ch(HUES[i + 1], sh) * t).roundToInt()
            Color.rgb(mix(16), mix(8), mix(0))
        }
    }
}
