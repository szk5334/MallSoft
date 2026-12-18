package com.mallsoft.radio

import android.os.Looper
import androidx.media3.common.C
import androidx.media3.common.MediaItem
import androidx.media3.common.MediaMetadata
import androidx.media3.common.Player
import androidx.media3.common.SimpleBasePlayer
import com.google.common.util.concurrent.Futures
import com.google.common.util.concurrent.ListenableFuture

/**
 * The radio as Media3 sees it, for the lock screen, the notification, Bluetooth and casting: the song playing and the
 * one after it, play, pause, next and back. Everything goes to [Radio]; nothing here plays sound.
 */
class RadioPlayer(private val radio: Radio, private val focus: Focus) : SimpleBasePlayer(Looper.getMainLooper()) {
    /** Asked before playing (audio focus); told when the radio pauses. */
    interface Focus {
        fun request(): Boolean
        fun release()
    }

    private val onChange: () -> Unit = { invalidateState() }

    init { radio.addListener(onChange) }

    override fun getState(): State {
        val items = listOfNotNull(radio.current ?: radio.upcoming, radio.upcoming.takeIf { radio.current != null })
            .ifEmpty { listOf(null) }
            .mapIndexed { i, s -> item(s, i) }
        return State.Builder()
            .setAvailableCommands(COMMANDS)
            .setPlayWhenReady(radio.playing, Player.PLAY_WHEN_READY_CHANGE_REASON_USER_REQUEST)
            .setPlaybackState(Player.STATE_READY)
            .setPlaylist(items)
            .setCurrentMediaItemIndex(0)
            .build()
    }

    // keyed by place as well as song: back replays the song playing, so the same song can be both now and next
    private fun item(s: Radio.Song?, i: Int): MediaItemData =
        MediaItemData.Builder("$i/${s?.id ?: "radio"}")
            .setMediaItem(MediaItem.Builder().setMediaId(s?.id ?: "radio-$i").build())
            .setMediaMetadata(
                MediaMetadata.Builder()
                    .setTitle(s?.title ?: "MallCore Radio")
                    .setArtist(s?.list ?: "")
                    .setAlbumTitle("MallCore Radio")
                    .build(),
            )
            .setDurationUs(C.TIME_UNSET)
            .setIsSeekable(false)
            .build()

    override fun handleSetPlayWhenReady(playWhenReady: Boolean): ListenableFuture<*> {
        if (playWhenReady) {
            if (!radio.playing) radio.byGame = radio.gameStart
            radio.gameStart = false
            if (focus.request()) radio.play()
        } else { radio.pause(); focus.release() }
        return Futures.immediateVoidFuture()
    }

    override fun handleSeek(mediaItemIndex: Int, positionMs: Long, seekCommand: Int): ListenableFuture<*> {
        when (seekCommand) {
            Player.COMMAND_SEEK_TO_PREVIOUS, Player.COMMAND_SEEK_TO_PREVIOUS_MEDIA_ITEM -> radio.back()
            else -> if (mediaItemIndex > 0) radio.next()
        }
        return Futures.immediateVoidFuture()
    }

    override fun handleStop(): ListenableFuture<*> = handleSetPlayWhenReady(false)

    override fun handleRelease(): ListenableFuture<*> {
        radio.removeListener(onChange)
        return Futures.immediateVoidFuture()
    }

    companion object {
        private val COMMANDS = Player.Commands.Builder().addAll(
            Player.COMMAND_PLAY_PAUSE,
            Player.COMMAND_STOP,
            Player.COMMAND_SEEK_TO_NEXT,
            Player.COMMAND_SEEK_TO_NEXT_MEDIA_ITEM,
            Player.COMMAND_SEEK_TO_PREVIOUS,
            Player.COMMAND_SEEK_TO_PREVIOUS_MEDIA_ITEM,
            Player.COMMAND_GET_CURRENT_MEDIA_ITEM,
            Player.COMMAND_GET_TIMELINE,
            Player.COMMAND_GET_METADATA,
            Player.COMMAND_RELEASE,
        ).build()
    }
}
