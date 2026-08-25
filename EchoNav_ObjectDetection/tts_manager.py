import threading
import queue
import subprocess


class TTSManager:

    def __init__(self):

        # ========================================
        # SPEECH QUEUE
        # ========================================

        self.speech_queue = queue.PriorityQueue()

        self.counter = 0
        self.lock = threading.Lock()

        # ========================================
        # START WORKER THREAD
        # ========================================

        self.worker_thread = threading.Thread(
            target=self._worker,
            daemon=True
        )

        self.worker_thread.start()

    # ========================================
    # ADD SPEECH
    # ========================================

    def speak(self, text, priority=50):

        if not text:
            return

        with self.lock:

            self.counter += 1

            # Higher priority = smaller number
            queue_priority = -priority

            # ========================================
            # EMERGENCY ALERT
            # ========================================

            if priority >= 120:

                print(
                    "🚨 EMERGENCY ALERT:",
                    text
                )

                # Remove waiting messages
                self._clear_queue()

            # ========================================
            # ADD MESSAGE
            # ========================================

            self.speech_queue.put(
                (
                    queue_priority,
                    self.counter,
                    text
                )
            )

    # ========================================
    # CLEAR QUEUE
    # ========================================

    def _clear_queue(self):

        while True:

            try:

                self.speech_queue.get_nowait()
                self.speech_queue.task_done()

            except queue.Empty:

                break

    # ========================================
    # WINDOWS SPEECH
    # ========================================

    def _speak_windows(self, text):

        # Escape characters that could break
        # the PowerShell command

        safe_text = (
            text
            .replace("'", "''")
            .replace("\n", " ")
            .replace("\r", " ")
        )

        powershell_command = f"""
Add-Type -AssemblyName System.Speech;
$speaker = New-Object System.Speech.Synthesis.SpeechSynthesizer;
$speaker.Rate = 0;
$speaker.Volume = 100;
$speaker.Speak('{safe_text}');
$speaker.Dispose();
"""

        subprocess.run(
            [
                "powershell",
                "-NoProfile",
                "-Command",
                powershell_command
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=subprocess.CREATE_NO_WINDOW
        )

    # ========================================
    # WORKER
    # ========================================

    def _worker(self):

        print("TTS engine ready.")

        while True:

            priority, counter, text = (
                self.speech_queue.get()
            )

            try:

                print(
                    "VOICE:",
                    text
                )

                # Speak using Windows SAPI
                self._speak_windows(text)

            except Exception as e:

                print(
                    "TTS ERROR:",
                    e
                )

            finally:

                self.speech_queue.task_done()