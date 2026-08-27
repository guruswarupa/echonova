import speech_recognition as sr


class VoiceCommand:

    def __init__(self):

        self.recognizer = sr.Recognizer()

        self.microphone = sr.Microphone()


    def listen_once(self):

        print("Listening for command...")

        with self.microphone as source:

            self.recognizer.adjust_for_ambient_noise(
                source,
                duration=1
            )

            audio = self.recognizer.listen(
                source,
                timeout=None
            )


        try:

            command = self.recognizer.recognize_google(
                audio
            )

            command = command.lower()

            print(
                "COMMAND:",
                command
            )

            return command


        except:

            return ""