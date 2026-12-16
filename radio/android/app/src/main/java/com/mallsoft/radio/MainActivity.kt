package com.mallsoft.radio

import android.os.Bundle
import androidx.activity.enableEdgeToEdge
import com.getcapacitor.BridgeActivity

/** The radio's screen: the web player in a WebView, with the radio plugin as its link to the playback service. */
class MainActivity : BridgeActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        registerPlugin(RadioPlugin::class.java)
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()
    }
}
