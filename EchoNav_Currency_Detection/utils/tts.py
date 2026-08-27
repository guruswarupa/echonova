import pyttsx3


class TextToSpeech:

    def __init__(self):

        pass


    def speak(self, text):

        print("VOICE:", text)


        engine = pyttsx3.init()

        engine.setProperty(
            "rate",
            150
        )


        engine.say(text)

        engine.runAndWait()

        engine.stop()