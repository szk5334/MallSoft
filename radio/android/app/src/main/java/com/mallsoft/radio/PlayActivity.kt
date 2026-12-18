package com.mallsoft.radio

import android.app.Activity
import android.content.ComponentName
import android.os.Bundle
import androidx.core.content.ContextCompat
import androidx.media3.session.MediaController
import androidx.media3.session.SessionToken

/**
 * MallSort starting the radio without showing it (its launch on start, or coming back to a radio it paused long
 * ago): an invisible screen that starts playback as the game's and closes, so the player stays in the game.
 */
class PlayActivity : Activity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val radio = Radio.of(this)
        val f = MediaController.Builder(this, SessionToken(this, ComponentName(this, RadioService::class.java))).buildAsync()
        f.addListener({
            try {
                val c = f.get()
                if (!radio.playing) { radio.gameStart = true; c.play() }
            } catch (e: Exception) { }
            MediaController.releaseFuture(f)
            finish()
            overridePendingTransition(0, 0)
        }, ContextCompat.getMainExecutor(this))
    }
}
