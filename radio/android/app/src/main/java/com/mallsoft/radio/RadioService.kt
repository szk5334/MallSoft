package com.mallsoft.radio

import android.app.PendingIntent
import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.content.IntentFilter
import android.media.AudioAttributes
import android.media.AudioFocusRequest
import android.media.AudioManager
import androidx.core.content.ContextCompat
import androidx.media3.session.MediaSession
import androidx.media3.session.MediaSessionService

/**
 * The radio's playback service. It keeps the radio playing with the screen off and the app in the background, and
 * gives it the lock screen, notification and Bluetooth controls. It asks for audio focus before playing: another
 * app's sound pauses it (a call or a navigation prompt pauses it until they finish, or ducks it), and so do
 * headphones coming out.
 */
class RadioService : MediaSessionService() {
    private var session: MediaSession? = null
    private lateinit var radio: Radio
    private lateinit var audio: AudioManager
    private var resumeOnGain = false

    private val onFocus = AudioManager.OnAudioFocusChangeListener { change ->
        when (change) {
            AudioManager.AUDIOFOCUS_GAIN -> {
                radio.duck(false)
                if (resumeOnGain) { resumeOnGain = false; radio.play() }
            }
            AudioManager.AUDIOFOCUS_LOSS_TRANSIENT_CAN_DUCK -> radio.duck(true)
            AudioManager.AUDIOFOCUS_LOSS_TRANSIENT -> { resumeOnGain = radio.playing; radio.pause() }
            AudioManager.AUDIOFOCUS_LOSS -> { resumeOnGain = false; radio.pause(); focus.release() }
        }
    }

    private val focusRequest: AudioFocusRequest by lazy {
        AudioFocusRequest.Builder(AudioManager.AUDIOFOCUS_GAIN)
            .setAudioAttributes(
                AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_MEDIA).setContentType(AudioAttributes.CONTENT_TYPE_MUSIC).build(),
            )
            .setOnAudioFocusChangeListener(onFocus)
            .setWillPauseWhenDucked(false)
            .build()
    }

    private val noisy = object : BroadcastReceiver() {
        override fun onReceive(context: Context, intent: Intent) {
            if (intent.action == AudioManager.ACTION_AUDIO_BECOMING_NOISY) radio.pause()
        }
    }
    private var noisyOn = false

    private val focus: RadioPlayer.Focus = object : RadioPlayer.Focus {
        override fun request(): Boolean {
            val ok = audio.requestAudioFocus(focusRequest) == AudioManager.AUDIOFOCUS_REQUEST_GRANTED
            if (ok && !noisyOn) {
                ContextCompat.registerReceiver(this@RadioService, noisy, IntentFilter(AudioManager.ACTION_AUDIO_BECOMING_NOISY), ContextCompat.RECEIVER_NOT_EXPORTED)
                noisyOn = true
            }
            return ok
        }
        override fun release() {
            audio.abandonAudioFocusRequest(focusRequest)
            if (noisyOn) { unregisterReceiver(noisy); noisyOn = false }
        }
    }

    override fun onCreate() {
        super.onCreate()
        radio = Radio.of(this)
        audio = getSystemService(AudioManager::class.java)
        val open = PendingIntent.getActivity(
            this, 0,
            Intent(this, MainActivity::class.java).addFlags(Intent.FLAG_ACTIVITY_SINGLE_TOP),
            PendingIntent.FLAG_IMMUTABLE or PendingIntent.FLAG_UPDATE_CURRENT,
        )
        val player = RadioPlayer(radio, focus)
        session = MediaSession.Builder(this, player).setSessionActivity(open).build()
        Link.start(radio, { player.play() }, { player.pause() })
    }

    override fun onGetSession(controllerInfo: MediaSession.ControllerInfo): MediaSession? = session

    /** Swiping the app away while paused ends the service; while playing, the radio plays on. */
    override fun onTaskRemoved(rootIntent: Intent?) {
        if (!radio.playing) stopSelf()
    }

    override fun onDestroy() {
        Link.stop()
        radio.pause()
        focus.release()
        session?.run {
            player.release()
            release()
        }
        session = null
        super.onDestroy()
    }
}
