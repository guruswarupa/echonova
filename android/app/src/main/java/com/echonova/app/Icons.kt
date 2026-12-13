package com.echonova.app

import androidx.compose.foundation.Canvas
import androidx.compose.foundation.layout.size
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.CornerRadius
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.drawscope.DrawScope
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import kotlin.math.cos
import kotlin.math.sin

enum class Glyph { SCAN, TEXT, NOTE, STOP, MIC, GEAR }

/** Small line-icon set drawn on a 24-unit grid so we don't need an icon library. */
@Composable
fun Icon24(glyph: Glyph, tint: Color, size: Dp = 26.dp, modifier: Modifier = Modifier) {
    Canvas(modifier.size(size)) {
        val u = this.size.width / 24f
        val w = 2f * u
        val s = Stroke(width = w, cap = StrokeCap.Round)
        fun p(x: Float, y: Float) = Offset(x * u, y * u)
        when (glyph) {
            Glyph.SCAN -> {
                for ((sx, sy) in listOf(1f to 1f, -1f to 1f, 1f to -1f, -1f to -1f)) {
                    val cx = if (sx > 0) 3f else 21f; val cy = if (sy > 0) 3f else 21f
                    val path = Path().apply {
                        moveTo((cx) * u, (cy + sy * 5) * u); lineTo(cx * u, cy * u); lineTo((cx + sx * 5) * u, cy * u)
                    }
                    drawPath(path, tint, style = s)
                }
                drawCircle(tint, 3.2f * u, p(12f, 12f))
            }
            Glyph.TEXT -> {
                drawRoundRect(tint, p(4f, 3f), Size(16 * u, 18 * u), CornerRadius(3 * u), style = s)
                drawLine(tint, p(8f, 9f), p(16f, 9f), w, StrokeCap.Round)
                drawLine(tint, p(8f, 13f), p(16f, 13f), w, StrokeCap.Round)
                drawLine(tint, p(8f, 17f), p(13f, 17f), w, StrokeCap.Round)
            }
            Glyph.NOTE -> {
                drawRoundRect(tint, p(2f, 6f), Size(20 * u, 12 * u), CornerRadius(3 * u), style = s)
                drawCircle(tint, 2.8f * u, p(12f, 12f), style = s)
                drawCircle(tint, 1f * u, p(6f, 12f)); drawCircle(tint, 1f * u, p(18f, 12f))
            }
            Glyph.STOP -> drawRoundRect(tint, p(5f, 5f), Size(14 * u, 14 * u), CornerRadius(3 * u))
            Glyph.MIC -> {
                drawRoundRect(tint, p(9f, 2.5f), Size(6 * u, 11 * u), CornerRadius(3 * u))
                val arc = Path().apply { moveTo(5f * u, 11f * u); cubicTo(5f * u, 18f * u, 19f * u, 18f * u, 19f * u, 11f * u) }
                drawPath(arc, tint, style = s)
                drawLine(tint, p(12f, 17f), p(12f, 21f), w, StrokeCap.Round)
                drawLine(tint, p(8.5f, 21f), p(15.5f, 21f), w, StrokeCap.Round)
            }
            Glyph.GEAR -> {
                drawCircle(tint, 3.2f * u, p(12f, 12f), style = s)
                for (i in 0 until 8) {
                    val a = Math.toRadians(i * 45.0)
                    drawLine(tint, p(12f + 6.6f * cos(a).toFloat(), 12f + 6.6f * sin(a).toFloat()),
                        p(12f + 9f * cos(a).toFloat(), 12f + 9f * sin(a).toFloat()), w * 1.4f, StrokeCap.Round)
                }
                drawCircle(tint, 6.6f * u, p(12f, 12f), style = Stroke(width = w))
            }
        }
    }
}
