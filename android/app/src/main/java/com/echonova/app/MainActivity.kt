package com.echonova.app

import android.Manifest
import android.content.pm.PackageManager
import android.os.Bundle
import android.view.KeyEvent
import androidx.activity.ComponentActivity
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.activity.viewModels
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.core.content.ContextCompat

class MainActivity : ComponentActivity() {
    private val vm: EchoViewModel by viewModels()
    private lateinit var voice: VoiceInput

    private fun hasPermission(p: String) = ContextCompat.checkSelfPermission(this, p) == PackageManager.PERMISSION_GRANTED

    private fun listen() {
        if (!hasPermission(Manifest.permission.RECORD_AUDIO)) {
            vm.announce("Microphone permission is needed for voice commands. Use the buttons.")
            return
        }
        vm.speaker.stop()
        voice.start()
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()
        voice = VoiceInput(
            this,
            onState = { vm.listening = it },
            onResult = { vm.command(it, "speech") },
            onError = { vm.announce(it) },
        )
        setContent {
            EchoTheme {
                var cameraGranted by remember { mutableStateOf(hasPermission(Manifest.permission.CAMERA)) }
                val launcher = rememberLauncherForActivityResult(ActivityResultContracts.RequestMultiplePermissions()) {
                    cameraGranted = hasPermission(Manifest.permission.CAMERA)
                }
                LaunchedEffect(Unit) {
                    if (!cameraGranted || !hasPermission(Manifest.permission.RECORD_AUDIO))
                        launcher.launch(arrayOf(Manifest.permission.CAMERA, Manifest.permission.RECORD_AUDIO))
                }
                MainScreen(vm, cameraGranted, onListen = ::listen, onGrant = {
                    launcher.launch(arrayOf(Manifest.permission.CAMERA, Manifest.permission.RECORD_AUDIO))
                })
            }
        }
    }

    // Hardware shortcut for users who can't find the on-screen mic: press Volume Down to speak.
    override fun onKeyDown(keyCode: Int, event: KeyEvent): Boolean {
        if (keyCode == KeyEvent.KEYCODE_VOLUME_DOWN && event.repeatCount == 0) { listen(); return true }
        return super.onKeyDown(keyCode, event)
    }

    override fun onStop() {
        super.onStop()
        voice.cancel()
        vm.stopAll()
    }
}
