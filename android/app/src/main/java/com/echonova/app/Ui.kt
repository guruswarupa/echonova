package com.echonova.app

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Switch
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.darkColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.hapticfeedback.HapticFeedbackType
import androidx.compose.ui.platform.LocalHapticFeedback
import androidx.compose.ui.semantics.LiveRegionMode
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.liveRegion
import androidx.compose.ui.semantics.role
import androidx.compose.ui.semantics.selected
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlinx.coroutines.launch

private val Bg = Color(0xFF0A0B0F)
private val Sheet = Color(0xFF12141A)
private val Tile = Color(0xFF1C1F28)
private val Accent = Color(0xFF6EA8FF)
private val Ok = Color(0xFF4ADE80)
private val Bad = Color(0xFFFF6B6B)
private val TextHi = Color(0xFFF3F5F9)
private val TextLo = Color(0xFF8E96A8)

@Composable
fun EchoTheme(content: @Composable () -> Unit) {
    MaterialTheme(
        colorScheme = darkColorScheme(primary = Accent, background = Bg, surface = Sheet, onSurface = TextHi),
        content = content,
    )
}

@Composable
fun MainScreen(vm: EchoViewModel, cameraGranted: Boolean, onListen: () -> Unit, onGrant: () -> Unit) {
    val haptic = LocalHapticFeedback.current
    fun press(block: () -> Unit) { haptic.performHapticFeedback(HapticFeedbackType.LongPress); block() }

    Box(Modifier.fillMaxSize().background(Bg)) {
        // Full-bleed camera
        if (cameraGranted) {
            CameraView(vm.grabber, Modifier.fillMaxSize())
        } else {
            Column(Modifier.align(Alignment.Center).padding(32.dp), horizontalAlignment = Alignment.CenterHorizontally) {
                Text("Camera access needed", color = TextHi, fontSize = 20.sp, fontWeight = FontWeight.SemiBold)
                Text("EchoNova needs the camera to describe what is in front of you.", color = TextLo, fontSize = 15.sp, textAlign = TextAlign.Center, modifier = Modifier.padding(vertical = 10.dp))
                Button(onClick = onGrant) { Text("Allow camera") }
            }
        }
        // Tap the view to capture again in one-shot modes
        if (vm.mode != null && vm.mode != Mode.OBJECTS) {
            Box(Modifier.fillMaxSize().clickable { press { vm.command(vm.mode!!.path, "button") } }
                .semantics { contentDescription = "Camera view. Tap to capture again." })
        }
        // Top scrim + header
        Box(Modifier.fillMaxWidth().height(150.dp).background(Brush.verticalGradient(listOf(Color(0xCC000000), Color.Transparent))))
        Row(
            Modifier.fillMaxWidth().statusBarsPadding().padding(horizontal = 20.dp, vertical = 10.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            Text("EchoNova", color = TextHi, fontSize = 20.sp, fontWeight = FontWeight.SemiBold, letterSpacing = 0.3.sp)
            Spacer(Modifier.weight(1f))
            val (dot, label) = when (vm.link) {
                Link.ONLINE -> Ok to "Connected"
                Link.OFFLINE -> Bad to "Offline"
                Link.UNKNOWN -> TextLo to "No server"
            }
            Row(
                Modifier.clip(RoundedCornerShape(50)).background(Color(0x99000000))
                    .clickable { vm.showSettings = true }
                    .padding(start = 12.dp, end = 10.dp, top = 8.dp, bottom = 8.dp)
                    .semantics { role = Role.Button; contentDescription = "Server $label. Open settings." },
                verticalAlignment = Alignment.CenterVertically,
            ) {
                Box(Modifier.size(8.dp).clip(CircleShape).background(dot))
                Spacer(Modifier.width(8.dp))
                Text(label, color = TextHi, fontSize = 13.sp, fontWeight = FontWeight.Medium)
                Spacer(Modifier.width(8.dp))
                Icon24(Glyph.GEAR, TextLo, 18.dp)
            }
        }

        // Bottom sheet
        Column(
            Modifier.align(Alignment.BottomCenter).fillMaxWidth()
                .clip(RoundedCornerShape(topStart = 30.dp, topEnd = 30.dp))
                .background(Sheet.copy(alpha = 0.96f))
                .navigationBarsPadding().padding(horizontal = 18.dp).padding(top = 18.dp, bottom = 14.dp),
            verticalArrangement = Arrangement.spacedBy(14.dp),
        ) {
            ResultBlock(vm)
            Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                ModeTile(Glyph.SCAN, "Explore", vm.mode == Mode.OBJECTS, Modifier.weight(1f)) { press { vm.command("objects", "button") } }
                ModeTile(Glyph.TEXT, "Read text", vm.mode == Mode.OCR, Modifier.weight(1f)) { press { vm.command("ocr", "button") } }
                ModeTile(Glyph.NOTE, "Money", vm.mode == Mode.CURRENCY, Modifier.weight(1f)) { press { vm.command("currency", "button") } }
            }
            Row(horizontalArrangement = Arrangement.spacedBy(10.dp), verticalAlignment = Alignment.CenterVertically) {
                Box(
                    Modifier.size(58.dp).clip(CircleShape).background(Tile)
                        .clickable { press { vm.stopAll() } }
                        .semantics { role = Role.Button; contentDescription = "Stop" },
                    contentAlignment = Alignment.Center,
                ) { Icon24(Glyph.STOP, Bad, 26.dp) }
                val on = vm.listening
                Row(
                    Modifier.weight(1f).height(58.dp).clip(RoundedCornerShape(50))
                        .background(if (on) Accent else TextHi)
                        .clickable { press(onListen) }
                        .semantics { role = Role.Button; contentDescription = "Speak a command. You can also press volume down." },
                    horizontalArrangement = Arrangement.Center, verticalAlignment = Alignment.CenterVertically,
                ) {
                    Icon24(Glyph.MIC, Bg, 22.dp)
                    Spacer(Modifier.width(10.dp))
                    Text(if (on) "Listening…" else "Speak a command", color = Bg, fontSize = 17.sp, fontWeight = FontWeight.SemiBold)
                }
            }
        }
    }
    if (vm.showSettings) SettingsDialog(vm)
}

@Composable
private fun ResultBlock(vm: EchoViewModel) {
    Column(
        Modifier.fillMaxWidth().heightIn(min = 64.dp).semantics { liveRegion = LiveRegionMode.Polite },
        verticalArrangement = Arrangement.spacedBy(6.dp),
    ) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            if (vm.working) {
                CircularProgressIndicator(Modifier.size(14.dp), color = Accent, strokeWidth = 2.dp)
                Spacer(Modifier.width(8.dp))
            }
            Text(
                (vm.mode?.label?.uppercase() ?: "READY") + if (vm.result.isNotBlank() || vm.working) "  ·  " + vm.status.uppercase() else "",
                color = if (vm.mode != null) Accent else TextLo, fontSize = 12.sp, fontWeight = FontWeight.SemiBold, letterSpacing = 1.sp, maxLines = 1,
            )
        }
        vm.total?.let { Text("₹ $it", color = TextHi, fontSize = 40.sp, fontWeight = FontWeight.Bold) }
        Box(Modifier.heightIn(max = 120.dp).verticalScroll(rememberScrollState())) {
            if (vm.result.isBlank()) {
                Text(if (vm.working) vm.status else vm.status, color = TextLo, fontSize = 16.sp, lineHeight = 22.sp)
            } else {
                Text(vm.result, color = TextHi, fontSize = if (vm.total != null) 16.sp else 22.sp, fontWeight = FontWeight.Medium, lineHeight = 29.sp)
            }
        }
    }
}

@Composable
private fun ModeTile(glyph: Glyph, label: String, selected: Boolean, modifier: Modifier, onClick: () -> Unit) {
    val fg = if (selected) Bg else TextHi
    Column(
        modifier.height(84.dp).clip(RoundedCornerShape(22.dp))
            .background(if (selected) Accent else Tile)
            .clickable(onClick = onClick)
            .semantics { role = Role.Button; this.selected = selected; contentDescription = if (selected) "$label, active" else label },
        horizontalAlignment = Alignment.CenterHorizontally, verticalArrangement = Arrangement.Center,
    ) {
        Icon24(glyph, fg, 28.dp)
        Spacer(Modifier.height(8.dp))
        Text(label, color = fg, fontSize = 14.sp, fontWeight = FontWeight.SemiBold)
    }
}

@Composable
private fun SettingsDialog(vm: EchoViewModel) {
    var url by remember { mutableStateOf(vm.serverUrl) }
    var audio by remember { mutableStateOf(vm.audioOn) }
    var test by remember { mutableStateOf("") }
    val scope = rememberCoroutineScope()
    AlertDialog(
        onDismissRequest = { if (vm.serverUrl.isNotBlank()) vm.showSettings = false },
        containerColor = Sheet,
        shape = RoundedCornerShape(28.dp),
        title = { Text("Connect to server", color = TextHi, fontWeight = FontWeight.SemiBold) },
        text = {
            Column(verticalArrangement = Arrangement.spacedBy(14.dp)) {
                Text("Enter the address of the computer running the EchoNova backend, for example 192.168.1.20:8000.", color = TextLo, fontSize = 14.sp, lineHeight = 20.sp)
                OutlinedTextField(url, { url = it; test = "" }, label = { Text("Server address") }, singleLine = true, modifier = Modifier.fillMaxWidth())
                Row(verticalAlignment = Alignment.CenterVertically) {
                    TextButton(onClick = { scope.launch { test = "Testing…"; test = vm.test(url)?.let { "Failed: $it" } ?: "Connected" } }) { Text("Test connection") }
                    Text(test, color = if (test == "Connected") Ok else TextLo, fontSize = 13.sp, maxLines = 2)
                }
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Text("Spoken feedback", color = TextHi, modifier = Modifier.weight(1f))
                    Switch(audio, { audio = it })
                }
            }
        },
        confirmButton = { TextButton(onClick = { vm.saveSettings(url, audio) }, enabled = url.isNotBlank()) { Text("Save") } },
        dismissButton = { if (vm.serverUrl.isNotBlank()) TextButton(onClick = { vm.showSettings = false }) { Text("Cancel") } },
    )
}
