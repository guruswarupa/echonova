
import pyttsx3
import threading
import queue
import time


class TTSManager:

    def __init__(self):

        # ========================================
        # SPEECH QUEUE
        # ========================================

        self.speech_queue = queue.Queue()

        # ========================================
        # START WORKER
        # ========================================

        self.worker_thread = threading.Thread(
            target=self._worker,
            daemon=True
        )

        self.worker_thread.start()

    # ========================================
    # ADD SPEECH
    # ========================================

    def speak(self, text):

        if not text:
            return

        print("QUEUED VOICE:", text)

        # ========================================
        # REMOVE OLD WAITING OCR TEXT
        # ========================================

        while True:

            try:

                old_text = self.speech_queue.get_nowait()

                self.speech_queue.task_done()

                print(
                    "DISCARDED OLD VOICE:",
                    old_text
                )

            except queue.Empty:

                break

        # ========================================
        # ADD NEW TEXT
        # ========================================

        self.speech_queue.put(text)

    # ========================================
    # CREATE ENGINE
    # ========================================

    def _create_engine(self):

        try:

            engine = pyttsx3.init(
                driverName="sapi5"
            )

            engine.setProperty(
                "rate",
                160
            )

            engine.setProperty(
                "volume",
                1.0
            )

            return engine

        except Exception as e:

            print(
                "TTS INITIALIZATION ERROR:",
                e
            )

            return None

    # ========================================
    # WORKER THREAD
    # ========================================

    def _worker(self):

        print("Starting TTS worker...")

        while True:

            text = self.speech_queue.get()

            engine = None

            try:

                print(
                    "VOICE:",
                    text
                )

                # --------------------------------
                # CREATE FRESH ENGINE
                # --------------------------------

                engine = self._create_engine()

                if engine is None:

                    print(
                        "ERROR: Could not create TTS engine."
                    )

                    continue

                # --------------------------------
                # SPEAK
                # --------------------------------

                engine.say(text)

                engine.runAndWait()

                # --------------------------------
                # STOP ENGINE
                # --------------------------------

                engine.stop()

                print(
                    "FINISHED VOICE:",
                    text
                )

            except Exception as e:

                print(
                    "TTS ERROR:",
                    e
                )

            finally:

                # --------------------------------
                # CLEANUP
                # --------------------------------

                try:

                    if engine is not None:

                        engine.stop()

                except Exception:
                    pass

                self.speech_queue.task_done()

                # Small pause before next engine
                time.sleep(0.05)
