package com.mallsoft.radio

import android.content.Context
import android.os.BatteryManager
import android.os.Build
import android.os.Process
import android.os.SystemClock
import org.json.JSONObject

/**
 * The Stats panel's numbers, since it was opened or reset: the engine's render cost by part (a share of real time,
 * which is a share of one core), the app's whole CPU use, and the battery's drain. The screen turns them into a
 * report for copying.
 */
class Stats(private val context: Context, private val radio: Radio) {
    private val battery = context.getSystemService(BatteryManager::class.java)
    private var wall0 = 0L
    private var cpu0 = 0L
    private var eng0 = LongArray(0)
    private var charge0 = 0L
    private var level0 = 0
    private var threads0 = emptyMap<String, Long>()

    init { reset() }

    fun reset() {
        wall0 = SystemClock.elapsedRealtime()
        cpu0 = Process.getElapsedCpuTime()
        eng0 = radio.engineStats()
        charge0 = charge()
        level0 = battery.getIntProperty(BatteryManager.BATTERY_PROPERTY_CAPACITY)
        threads0 = threadTicks()
    }

    // each of the app's threads' CPU so far, in clock ticks (1/100 s), by tid and name, from /proc/self/task
    private fun threadTicks(): Map<String, Long> {
        val out = HashMap<String, Long>()
        java.io.File("/proc/self/task").listFiles()?.forEach { t ->
            try {
                val stat = java.io.File(t, "stat").readText()
                val name = stat.substring(stat.indexOf('(') + 1, stat.lastIndexOf(')'))
                val f = stat.substring(stat.lastIndexOf(')') + 2).split(' ')
                out[t.name + " " + name] = f[11].toLong() + f[12].toLong()
            } catch (_: Exception) {}
        }
        return out
    }

    // the busiest threads since the reset, by name, each a share of one core
    private fun busiest(wall: Double): String {
        if (wall <= 0) return ""
        val byName = HashMap<String, Long>()
        for ((k, v) in threadTicks()) {
            val d = v - (threads0[k] ?: 0L)
            if (d > 0) k.substringAfter(' ').let { n -> byName[n] = (byName[n] ?: 0L) + d }
        }
        return byName.entries.sortedByDescending { it.value }.take(8)
            .joinToString("\n") { "  ${it.key}: ${"%.1f".format(it.value / wall)}%" }
    }

    // µAh left, where the phone reports it (0 where it doesn't)
    private fun charge(): Long =
        battery.getLongProperty(BatteryManager.BATTERY_PROPERTY_CHARGE_COUNTER).let { if (it == Long.MIN_VALUE || it < 0) 0L else it }

    fun read(): JSONObject {
        val wall = (SystemClock.elapsedRealtime() - wall0) / 1000.0
        val cpu = (Process.getElapsedCpuTime() - cpu0) / 1000.0
        val e = radio.engineStats()
        val d = LongArray(e.size) { e[it] - (eng0.getOrNull(it) ?: 0L) }
        // the parts' order is Engine.stats()'s: music, soundscape, rain, noise, ATC and PA, mix, then total, frames,
        // callbacks
        val frames = d[7]
        val audioNs = frames / 48000.0 * 1e9
        fun share(ns: Long) = if (audioNs > 0) 100.0 * ns / audioNs else 0.0
        val charge = charge()
        val hours = wall / 3600
        return JSONObject().apply {
            put("secs", wall)
            put("appCpu", if (wall > 0) 100 * cpu / wall else 0.0)
            put("threads", busiest(wall))
            put("engine", share(d[6]))
            put("music", share(d[0])); put("scapeCost", share(d[1])); put("rain", share(d[2])); put("noise", share(d[3])); put("speech", share(d[4])); put("mix", share(d[5]))
            put("callbacks", d[8])
            put("framesPerCallback", if (d[8] > 0) frames.toDouble() / d[8] else 0.0)
            // the slowest callback since the engine started, against the time its frames last
            put("worstMs", e[9] / 1e6)
            put("worstBudgetMs", e[10] / 48.0)
            // the audio stream's buffer now and the phone's own, and how often it ran dry
            val b = radio.buffer()
            put("bufferMs", b[0] / 48.0)
            put("longBufferMs", b[1] / 48.0)
            put("underruns", b[2])
            val level = battery.getIntProperty(BatteryManager.BATTERY_PROPERTY_CAPACITY)
            put("battery", level)
            put("charging", battery.isCharging)
            put("drainPctPerHour", if (hours > 0) (level0 - level) / hours else 0.0)
            put("drainMahPerHour", if (hours > 0 && charge0 > 0 && charge > 0) (charge0 - charge) / 1000.0 / hours else -1.0)
            put("currentMa", battery.getIntProperty(BatteryManager.BATTERY_PROPERTY_CURRENT_NOW) / 1000.0)
            put("device", "${Build.MANUFACTURER} ${Build.MODEL}, Android ${Build.VERSION.RELEASE} (SDK ${Build.VERSION.SDK_INT}), ${Runtime.getRuntime().availableProcessors()} cores")
            put("playing", radio.playing)
            put("levels", "Music ${radio.level(Engine.MUSIC)}, Rain ${radio.level(Engine.RAIN)}, Noise ${radio.level(Engine.NOISE)}, ATC ${radio.level(Engine.ATC)}, PA ${radio.level(Engine.PA)}, Box Fan ${radio.level(Engine.FAN)}, HVAC ${radio.level(Engine.HVAC)}")
            put("scape", radio.scape)
        }
    }
}
