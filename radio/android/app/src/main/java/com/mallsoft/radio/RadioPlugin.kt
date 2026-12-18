package com.mallsoft.radio

import android.content.ComponentName
import android.Manifest
import android.content.Intent
import android.content.pm.PackageManager
import android.net.Uri
import android.os.Build
import android.os.Handler
import android.os.Looper
import androidx.core.app.ActivityCompat
import androidx.core.content.ContextCompat
import androidx.media3.common.Player
import androidx.media3.session.MediaController
import androidx.media3.session.SessionToken
import com.getcapacitor.JSArray
import com.getcapacitor.JSObject
import com.getcapacitor.Plugin
import com.getcapacitor.PluginCall
import com.getcapacitor.PluginMethod
import com.getcapacitor.annotation.CapacitorPlugin
import com.google.common.util.concurrent.ListenableFuture

/**
 * The web screens' remote control. Play, pause and next go to [RadioService] through a Media3 controller, so the
 * service and its notification follow; the volumes go straight to [Radio]. Every change reaches the page as a
 * "state" event.
 * Capacitor runs plugin methods on a background thread, and a controller may only be used on the main thread,
 * so every method that touches it moves there first.
 */
@CapacitorPlugin(name = "Radio")
class RadioPlugin : Plugin() {
    private var future: ListenableFuture<MediaController>? = null
    private var controller: MediaController? = null
    private val main = Handler(Looper.getMainLooper())
    private val radio by lazy { Radio.of(context) }
    private var stats: Stats? = null
    private var display: DisplayView? = null
    private val onRadio: () -> Unit = { notifyListeners("state", state(), true); display?.refresh() }

    private val listener = object : Player.Listener {
        override fun onEvents(player: Player, events: Player.Events) {
            notifyListeners("state", state(), true)
        }
    }

    override fun load() {
        radio.addListener(onRadio)
        Link.addListener(onRadio)
        opened(activity.intent)
        val token = SessionToken(context, ComponentName(context, RadioService::class.java))
        val f = MediaController.Builder(context, token).buildAsync()
        future = f
        f.addListener({
            controller = f.get().also {
                it.addListener(listener)
                if (gamePlay) { gamePlay = false; if (!radio.playing) { radio.gameStart = true; it.play() } }
                notifyListeners("state", state(), true)
            }
        }, ContextCompat.getMainExecutor(context))
    }

    // the screen up (the short buffer and the spectrum) only while the app is in front and the phone awake
    override fun handleOnResume() { radio.setShowing(true); Link.screen(true) }
    override fun handleOnPause() { radio.setShowing(false); Link.screen(false) }

    /** A play the game asked for, once the controller is ready. */
    private var gamePlay = false

    override fun handleOnNewIntent(intent: Intent) {
        super.handleOnNewIntent(intent)
        opened(intent)
    }

    /**
     * How the screen was opened: by MallSort's media button (mallcoreradio://open), which plays the radio if it isn't
     * already and shows the way back to the game, or from the launcher.
     */
    private fun opened(intent: Intent?) {
        val game = intent?.data?.let { it.scheme == "mallcoreradio" && it.host == "open" } == true
        Link.openedByGame(game)
        if (!game || radio.playing) return
        val c = controller
        if (c == null) gamePlay = true else main.post { radio.gameStart = true; c.play() }
    }
    override fun handleOnDestroy() {
        radio.setShowing(false)
        display?.release()
        display = null
        radio.removeListener(onRadio)
        Link.removeListener(onRadio)
        controller?.removeListener(listener)
        future?.let { MediaController.releaseFuture(it) }
        controller = null
        future = null
    }

    private fun state(): JSObject {
        val song = radio.current
        return JSObject().apply {
            put("ready", controller != null)
            put("playing", radio.playing)
            put("title", song?.title ?: "")
            put("artist", song?.list ?: "")
            put("music", radio.level(Engine.MUSIC).toDouble())
            put("rain", radio.level(Engine.RAIN).toDouble())
            put("noise", radio.level(Engine.NOISE).toDouble())
            put("atc", radio.level(Engine.ATC).toDouble())
            put("pa", radio.level(Engine.PA).toDouble())
            put("fan", radio.level(Engine.FAN).toDouble())
            put("hvac", radio.level(Engine.HVAC).toDouble())
            put("fromGame", Link.fromGame)
            put("rating", song?.let { radio.rating(it.id) } ?: "none")
            put("playlists", chips(radio.playlists))
            put("tempos", chips(radio.tempos))
            put("rated", chips(radio.rated))
            put("scape", radio.scape)
            put("scapes", JSArray().apply { radio.scapes.forEach { put(JSObject().put("id", it.id).put("name", it.name)) } })
        }
    }

    private fun chips(f: Radio.Filter) = JSArray().apply {
        f.choices.forEach { put(JSObject().put("id", it.id).put("name", it.name).put("on", f.on(it.id))) }
    }

    private fun withController(call: PluginCall, action: (MediaController) -> Unit) {
        main.post {
            val c = controller
            if (c == null) {
                call.reject("The radio is still starting")
            } else {
                action(c)
                call.resolve(state())
            }
        }
    }

    @PluginMethod
    fun getState(call: PluginCall) {
        main.post { call.resolve(state()) }
    }

    /** The first play asks for notifications, which carry the lock-screen and notification controls. */
    @PluginMethod
    fun play(call: PluginCall) {
        if (Build.VERSION.SDK_INT >= 33 &&
            ContextCompat.checkSelfPermission(context, Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED
        ) {
            ActivityCompat.requestPermissions(activity, arrayOf(Manifest.permission.POST_NOTIFICATIONS), 1)
        }
        withController(call) { it.play() }
    }

    @PluginMethod
    fun pause(call: PluginCall) = withController(call) { it.pause() }

    @PluginMethod
    fun next(call: PluginCall) = withController(call) { it.seekToNextMediaItem() }

    @PluginMethod
    fun back(call: PluginCall) = withController(call) { it.seekToPrevious() }

    /** The song playing, from sec seconds in. */
    @PluginMethod
    fun seek(call: PluginCall) {
        val sec = call.getDouble("sec")
        if (sec == null) { call.reject("No position"); return }
        main.post {
            radio.seek(sec)
            call.resolve(state())
        }
    }

    /** The song playing's thumb: value 1 up, −1 down, 0 neither. */
    @PluginMethod
    fun rate(call: PluginCall) {
        val v = call.getInt("value") ?: 0
        main.post {
            radio.current?.let { radio.rate(it.id, v) }
            call.resolve(state())
        }
    }

    /** A chip in Playlists, Tempo or Rated (filter "playlists", "tempos" or "rated") on or off; the last one on stays. */
    @PluginMethod
    fun setFilter(call: PluginCall) {
        val id = call.getString("id")
        val on = call.getBoolean("on")
        main.post {
            val f = when (call.getString("filter")) { "playlists" -> radio.playlists; "tempos" -> radio.tempos; "rated" -> radio.rated; else -> null }
            if (f == null || id == null || on == null) { call.reject("Unknown filter, chip or state"); return@post }
            f.set(id, on)
            call.resolve(state())
        }
    }

    /**
     * A layer's volume: layer "music", "rain", "noise", "atc", "pa", "fan" or "hvac", level 0 to 10. A moving fader
     * sends these a frame apart, so it answers with nothing.
     */
    @PluginMethod
    fun setLevel(call: PluginCall) {
        val layer = when (call.getString("layer")) { "music" -> Engine.MUSIC; "rain" -> Engine.RAIN; "noise" -> Engine.NOISE; "atc" -> Engine.ATC; "pa" -> Engine.PA; "fan" -> Engine.FAN; "hvac" -> Engine.HVAC; else -> -1 }
        val level = call.getFloat("level")
        if (layer < 0 || level == null) { call.reject("Unknown layer or level"); return }
        main.post {
            radio.setLevel(layer, level)
            call.resolve()
        }
    }

    /**
     * The player's display drawn natively over the page's box at x, y, w, h (CSS pixels from the page's top left) at
     * scale (device pixels per CSS pixel); called again whenever the box moves.
     */
    @PluginMethod
    fun showDisplay(call: PluginCall) {
        val x = call.getFloat("x"); val y = call.getFloat("y"); val w = call.getFloat("w"); val hh = call.getFloat("h")
        val scale = call.getFloat("scale")
        if (x == null || y == null || w == null || hh == null || scale == null) { call.reject("No box"); return }
        main.post {
            val web = bridge.webView
            val parent = web.parent as android.view.ViewGroup
            val v = display ?: DisplayView(context, radio).also {
                display = it
                parent.addView(it, android.view.ViewGroup.LayoutParams(1, 1))
            }
            v.scale = scale
            val lp = v.layoutParams
            val pw = (w * scale).toInt(); val ph = (hh * scale).toInt()
            if (lp.width != pw || lp.height != ph) { lp.width = pw; lp.height = ph; v.layoutParams = lp }
            v.translationX = web.x + x * scale
            v.translationY = web.y + y * scale
            v.placeBars()
            v.refresh()
            call.resolve()
        }
    }

    /** While the scrubber is held, the time it points to (sec); sec −1 lets go. */
    @PluginMethod
    fun holdTime(call: PluginCall) {
        display?.heldTime = call.getDouble("sec") ?: -1.0
        display?.refresh()
        call.resolve()
    }

    /**
     * The player's display, once a frame while it shows: the spectrum's bars (0 to 255, as many as asked, up to 64)
     * and the song's position and length in seconds.
     */
    @PluginMethod
    fun getDisplay(call: PluginCall) {
        val n = (call.getInt("bars") ?: 20).coerceIn(1, 64)
        val bars = radio.spectrum(n)
        call.resolve(JSObject().apply {
            put("bars", JSArray().apply { bars.forEach { put(it.toInt() and 0xff) } })
            put("pos", radio.songPos())
            put("dur", radio.songDur())
        })
    }

    /** The Stats panel's numbers since it was first opened or last reset (Stats). */
    @PluginMethod
    fun getStats(call: PluginCall) {
        main.post { call.resolve(JSObject((stats ?: Stats(context, radio).also { stats = it }).read().toString())) }
    }

    @PluginMethod
    fun resetStats(call: PluginCall) {
        main.post {
            (stats ?: Stats(context, radio).also { stats = it }).reset()
            call.resolve()
        }
    }

    /** The soundscape the music plays through: id, one of the state's scapes. */
    @PluginMethod
    fun setScape(call: PluginCall) {
        val id = call.getString("id")
        if (id == null || radio.scapes.none { it.id == id }) { call.reject("Unknown soundscape"); return }
        main.post {
            radio.setScape(id)
            call.resolve(state())
        }
    }

    /** ◄ MallSort: the radio's screen steps back, and the game it was opened from comes to the front as it was. */
    @PluginMethod
    fun backToGame(call: PluginCall) {
        main.post {
            activity.moveTaskToBack(true)
            call.resolve()
        }
    }

    /** The installed version, for the update check. */
    @PluginMethod
    fun appInfo(call: PluginCall) {
        val info = context.packageManager.getPackageInfo(context.packageName, 0)
        val code = if (Build.VERSION.SDK_INT >= 28) info.longVersionCode else @Suppress("DEPRECATION") info.versionCode.toLong()
        call.resolve(JSObject().apply {
            put("version", info.versionName ?: "")
            put("build", code)
        })
    }

    /** Opens a link (a newer APK) in the phone's browser, which downloads it and hands it to the installer. */
    @PluginMethod
    fun openUrl(call: PluginCall) {
        val url = call.getString("url")
        if (url == null || !url.startsWith("https://github.com/")) {
            call.reject("Not a GitHub link")
            return
        }
        activity.startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(url)))
        call.resolve()
    }
}
