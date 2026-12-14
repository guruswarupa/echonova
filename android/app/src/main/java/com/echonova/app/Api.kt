package com.echonova.app

import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.suspendCancellableCoroutine
import kotlinx.coroutines.withContext
import okhttp3.Call
import okhttp3.Callback
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.MultipartBody
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.RequestBody.Companion.toRequestBody
import okhttp3.Response
import org.json.JSONObject
import java.io.IOException
import java.util.concurrent.TimeUnit
import kotlin.coroutines.resume
import kotlin.coroutines.resumeWithException

enum class Mode(val path: String, val label: String) {
    OBJECTS("objects", "Explore"), OCR("ocr", "Read text"), CURRENCY("currency", "Identify money");

    companion object {
        fun from(value: String?) = entries.firstOrNull { it.path == value }
    }
}

class ApiException(message: String, val code: Int = 0) : Exception(message)

data class CommandResult(val mode: Mode?, val speech: String)
data class AnalyzeResult(
    val speech: String,
    val inferenceMs: Long,
    val visibleTotal: Int?,
    val counts: Map<String, Int>,
)

/** Thin client for the EchoNav FastAPI backend. All calls are cancellable. */
class Api {
    private val client = OkHttpClient.Builder()
        .connectTimeout(6, TimeUnit.SECONDS)
        .readTimeout(30, TimeUnit.SECONDS)
        .writeTimeout(15, TimeUnit.SECONDS)
        .build()

    /** Returns null when the server is healthy, otherwise a short reason. */
    suspend fun health(base: String): String? = withContext(Dispatchers.IO) { try {
        execute(Request.Builder().url("${normalize(base)}/health").build()).use {
            if (it.isSuccessful) null else "Server replied ${it.code}"
        }
    } catch (e: Exception) {
        if (e is kotlinx.coroutines.CancellationException) throw e
        android.util.Log.e("EchoApi", "health failed", e)
        (e.cause ?: e).let { c -> "${c.javaClass.simpleName}: ${c.message}" }
    } }

    suspend fun command(base: String, text: String, source: String): CommandResult {
        val body = JSONObject().put("command", text).put("source", source).toString()
            .toRequestBody("application/json".toMediaType())
        val json = send(Request.Builder().url("${normalize(base)}/api/command").post(body).build())
        return CommandResult(Mode.from(json.optString("mode").takeIf { it != "null" }), json.optString("speech"))
    }

    suspend fun analyze(base: String, mode: Mode, jpeg: ByteArray): AnalyzeResult {
        val body = MultipartBody.Builder().setType(MultipartBody.FORM)
            .addFormDataPart("file", "frame.jpg", jpeg.toRequestBody("image/jpeg".toMediaType())).build()
        val json = send(Request.Builder().url("${normalize(base)}/api/analyze/${mode.path}").post(body).build())
        val counts = mutableMapOf<String, Int>()
        json.optJSONObject("counts")?.let { c -> c.keys().forEach { counts[it] = c.optInt(it) } }
        return AnalyzeResult(
            speech = json.optString("speech"),
            inferenceMs = json.optLong("inference_ms"),
            visibleTotal = if (json.has("visible_total")) json.optInt("visible_total") else null,
            counts = counts,
        )
    }

    // Body reads are blocking I/O, so they must never run on the main thread.
    private suspend fun send(request: Request): JSONObject = withContext(Dispatchers.IO) {
        execute(request).use { response ->
            val text = try { response.body?.string().orEmpty() } catch (e: IOException) {
                throw ApiException("Connection lost while reading the reply.")
            }
            val json = runCatching { JSONObject(text) }.getOrDefault(JSONObject())
            if (!response.isSuccessful) {
                throw ApiException(json.optString("detail").ifBlank { "Server error ${response.code}." }, response.code)
            }
            json
        }
    }

    private suspend fun execute(request: Request): Response = suspendCancellableCoroutine { cont ->
        val call = client.newCall(request)
        cont.invokeOnCancellation { call.cancel() }
        call.enqueue(object : Callback {
            override fun onFailure(call: Call, e: IOException) {
                if (!cont.isCancelled) cont.resumeWithException(ApiException("Cannot reach the EchoNova server (${e.javaClass.simpleName}: ${e.message})."))
            }

            override fun onResponse(call: Call, response: Response) {
                if (cont.isCancelled) response.close() else cont.resume(response)
            }
        })
    }

    companion object {
        fun normalize(raw: String): String {
            var url = raw.trim().trimEnd('/')
            if (url.isNotEmpty() && !url.contains("://")) url = "http://$url"
            return url
        }
    }
}
