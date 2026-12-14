package com.echonova.app

import android.graphics.Bitmap
import android.graphics.Matrix
import androidx.camera.core.ImageAnalysis
import kotlinx.coroutines.CompletableDeferred
import kotlinx.coroutines.withTimeout
import java.io.ByteArrayOutputStream
import java.util.concurrent.atomic.AtomicReference

/**
 * Hands out the next camera frame on request. Frames are only converted when
 * somebody is waiting, so idle preview costs nothing.
 */
class FrameGrabber {
    private val pending = AtomicReference<CompletableDeferred<Bitmap>?>(null)

    val analyzer = ImageAnalysis.Analyzer { image ->
        val waiter = pending.getAndSet(null)
        if (waiter != null) {
            try {
                val raw = image.toBitmap()
                val rotation = image.imageInfo.rotationDegrees
                val bitmap = if (rotation == 0) raw else
                    Bitmap.createBitmap(raw, 0, 0, raw.width, raw.height, Matrix().apply { postRotate(rotation.toFloat()) }, true)
                waiter.complete(bitmap)
            } catch (e: Exception) {
                waiter.completeExceptionally(e)
            }
        }
        image.close()
    }

    suspend fun grab(): Bitmap {
        val waiter = CompletableDeferred<Bitmap>()
        pending.set(waiter)
        try {
            return withTimeout(4000) { waiter.await() }
        } finally {
            pending.compareAndSet(waiter, null)
        }
    }

    companion object {
        /** Downscales so the long edge is at most [maxEdge] and returns JPEG bytes. */
        fun encode(bitmap: Bitmap, maxEdge: Int): ByteArray {
            val scale = minOf(1f, maxEdge.toFloat() / maxOf(bitmap.width, bitmap.height))
            val scaled = if (scale < 1f)
                Bitmap.createScaledBitmap(bitmap, (bitmap.width * scale).toInt(), (bitmap.height * scale).toInt(), true)
            else bitmap
            return ByteArrayOutputStream().also { scaled.compress(Bitmap.CompressFormat.JPEG, 90, it) }.toByteArray()
        }
    }
}
