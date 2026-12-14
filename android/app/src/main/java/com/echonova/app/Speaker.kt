package com.echonova.app

import android.content.Context
import android.speech.tts.TextToSpeech
import android.speech.tts.UtteranceProgressListener
import java.util.Locale

/** Text-to-speech wrapper with a cooldown so Explore mode never repeats itself. */
class Speaker(context: Context) {
    private var ready = false
    private var lastText = ""
    private var lastAt = 0L
    private val tts: TextToSpeech = TextToSpeech(context.applicationContext) { status ->
        ready = status == TextToSpeech.SUCCESS
        if (ready) {
            val result = tts.setLanguage(Locale("en", "IN"))
            if (result == TextToSpeech.LANG_MISSING_DATA || result == TextToSpeech.LANG_NOT_SUPPORTED) tts.language = Locale.US
        }
    }

    var enabled = true

    val isSpeaking get() = ready && tts.isSpeaking

    /** [interrupt] speech is always spoken; otherwise it is skipped while busy or repeated within 6 s. */
    fun speak(text: String, interrupt: Boolean = false, onDone: (() -> Unit)? = null) {
        if (!enabled || !ready || text.isBlank()) return
        val now = System.currentTimeMillis()
        if (!interrupt && (tts.isSpeaking || (text == lastText && now - lastAt < 6000))) return
        lastText = text; lastAt = now
        val id = "u$now"
        tts.setOnUtteranceProgressListener(object : UtteranceProgressListener() {
            override fun onStart(utteranceId: String?) {}
            override fun onDone(utteranceId: String?) { if (utteranceId == id) onDone?.invoke() }
            @Deprecated("Deprecated in Java") override fun onError(utteranceId: String?) {}
        })
        tts.speak(text, if (interrupt) TextToSpeech.QUEUE_FLUSH else TextToSpeech.QUEUE_ADD, null, id)
    }

    fun stop() { if (ready) tts.stop() }
    fun shutdown() { tts.stop(); tts.shutdown() }
}
