package com.echonova.app

import android.app.Application
import android.content.Context
import android.os.VibrationEffect
import android.os.Vibrator
import android.os.VibratorManager
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.Job
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext

enum class Link { UNKNOWN, ONLINE, OFFLINE }

class EchoViewModel(app: Application) : AndroidViewModel(app) {
    private val prefs = app.getSharedPreferences("echonova", Context.MODE_PRIVATE)
    private val api = Api()
    val speaker = Speaker(app)
    val grabber = FrameGrabber()

    var serverUrl by mutableStateOf(prefs.getString("server", "") ?: "")
        private set
    var audioOn by mutableStateOf(prefs.getBoolean("audio", true))
        private set
    var mode by mutableStateOf<Mode?>(null)
        private set
    var working by mutableStateOf(false)
        private set
    var listening by mutableStateOf(false)
    var link by mutableStateOf(Link.UNKNOWN)
        private set
    var status by mutableStateOf("Point the camera, then choose an action or say a command.")
        private set
    var result by mutableStateOf("")
        private set
    var total by mutableStateOf<Int?>(null)
        private set
    var lastMs by mutableStateOf<Long?>(null)
        private set
    var showSettings by mutableStateOf(prefs.getString("server", "").isNullOrBlank())

    private var job: Job? = null
    private val vibrator: Vibrator? = if (android.os.Build.VERSION.SDK_INT >= 31)
        (app.getSystemService(Context.VIBRATOR_MANAGER_SERVICE) as VibratorManager).defaultVibrator
    else @Suppress("DEPRECATION") app.getSystemService(Context.VIBRATOR_SERVICE) as? Vibrator

    init {
        speaker.enabled = audioOn
        if (serverUrl.isNotBlank()) checkConnection()
    }

    fun saveSettings(url: String, audio: Boolean) {
        serverUrl = Api.normalize(url)
        audioOn = audio
        speaker.enabled = audio
        if (!audio) speaker.stop()
        prefs.edit().putString("server", serverUrl).putBoolean("audio", audio).apply()
        showSettings = false
        checkConnection()
    }

    fun checkConnection() {
        viewModelScope.launch {
            link = if (serverUrl.isBlank()) Link.UNKNOWN else if (api.health(serverUrl) == null) Link.ONLINE else Link.OFFLINE
        }
    }

    suspend fun test(url: String) = api.health(url)

    /** Handles both button presses and spoken transcripts via the backend's command resolver. */
    fun command(text: String, source: String) {
        stopWork()
        speaker.stop()
        if (serverUrl.isBlank()) { showSettings = true; say("Enter the server address first.", true); return }
        job = viewModelScope.launch {
            try {
                val resolved = api.command(serverUrl, text, source)
                link = Link.ONLINE
                mode = resolved.mode
                status = resolved.speech
                say(resolved.speech, true)
                if (resolved.mode == null) { result = ""; total = null; return@launch }
                run(resolved.mode)
            } catch (e: CancellationException) {
                throw e
            } catch (e: ApiException) {
                fail(e)
            }
        }
    }

    private suspend fun run(active: Mode) {
        result = ""; total = null
        while (mode == active) {
            working = true
            try {
                status = if (active == Mode.OBJECTS) "Exploring…" else "Analyzing…"
                val bitmap = grabber.grab()
                val jpeg = withContext(Dispatchers.Default) {
                    FrameGrabber.encode(bitmap, when (active) { Mode.OCR -> 1920; Mode.CURRENCY -> 1024; Mode.OBJECTS -> 832 })
                }
                val r = api.analyze(serverUrl, active, jpeg)
                link = Link.ONLINE
                val text = r.speech.ifBlank {
                    when (active) {
                        Mode.OBJECTS -> "No objects to announce."
                        Mode.OCR -> "No readable text found."
                        Mode.CURRENCY -> "No currency recognized."
                    }
                }
                result = text
                total = if (active == Mode.CURRENCY) r.visibleTotal else null
                lastMs = r.inferenceMs
                status = "Ready · ${"%.1f".format(r.inferenceMs / 1000.0)} s"
                if (active != Mode.OBJECTS || r.speech.isNotBlank()) buzz()
                say(text, interrupt = active != Mode.OBJECTS)
            } catch (e: CancellationException) {
                throw e
            } catch (e: ApiException) {
                if (e.code == 429) { delay(1000); continue }   // model busy: retry shortly
                fail(e); return
            } catch (e: Exception) {
                fail(ApiException("Camera is not ready. Try again.")); return
            } finally {
                working = false
            }
            if (active != Mode.OBJECTS) { mode = active; return }  // one-shot modes stay selected for "capture again"
            delay(1000)
        }
    }

    fun stopAll() {
        stopWork(); speaker.stop(); mode = null; status = "Stopped."; result = ""; total = null
    }

    private fun stopWork() { job?.cancel(); job = null; working = false }

    private fun fail(e: ApiException) {
        if (e.code == 0) link = Link.OFFLINE
        mode = null
        status = e.message ?: "Something went wrong."
        say(status, true)
        buzz(long = true)
    }

    fun say(text: String, interrupt: Boolean = false) = speaker.speak(text, interrupt)

    fun announce(text: String) { status = text; say(text, true) }

    private fun buzz(long: Boolean = false) {
        vibrator?.vibrate(VibrationEffect.createOneShot(if (long) 250 else 40, VibrationEffect.DEFAULT_AMPLITUDE))
    }

    override fun onCleared() { speaker.shutdown() }
}
