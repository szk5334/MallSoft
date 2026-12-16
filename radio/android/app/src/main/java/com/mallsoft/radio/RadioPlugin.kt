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
import com.getcapacitor.JSObject
import com.getcapacitor.Plugin
import com.getcapacitor.PluginCall
import com.getcapacitor.PluginMethod
import com.getcapacitor.annotation.CapacitorPlugin
import com.google.common.util.concurrent.ListenableFuture

/**
 * The web screens' remote control: play, pause and what's playing, sent to and read from [RadioService]
 * through a Media3 controller. Every change in the player reaches the page as a "state" event.
 * Capacitor runs plugin methods on a background thread, and a controller may only be used on the main thread,
 * so every method that touches it moves there first.
 */
@CapacitorPlugin(name = "Radio")
class RadioPlugin : Plugin() {
    private var future: ListenableFuture<MediaController>? = null
    private var controller: MediaController? = null
    private val main = Handler(Looper.getMainLooper())

    private val listener = object : Player.Listener {
        override fun onEvents(player: Player, events: Player.Events) {
            notifyListeners("state", state(), true)
        }
    }

    override fun load() {
        val token = SessionToken(context, ComponentName(context, RadioService::class.java))
        val f = MediaController.Builder(context, token).buildAsync()
        future = f
        f.addListener({
            controller = f.get().also {
                it.addListener(listener)
                notifyListeners("state", state(), true)
            }
        }, ContextCompat.getMainExecutor(context))
    }

    override fun handleOnDestroy() {
        controller?.removeListener(listener)
        future?.let { MediaController.releaseFuture(it) }
        controller = null
        future = null
    }

    private fun state(): JSObject {
        val c = controller
        val meta = c?.mediaMetadata
        return JSObject().apply {
            put("ready", c != null)
            put("playing", c?.playWhenReady == true)
            put("title", meta?.title?.toString() ?: "")
            put("artist", meta?.artist?.toString() ?: "")
        }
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
