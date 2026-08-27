from utils.voice_command import VoiceCommand
from utils.tts import TextToSpeech

from utils.currency_detection import (
    check_note_mode,
    count_money_mode
)

from config import (
    CHECK_NOTE_COMMANDS,
    COUNT_MONEY_COMMANDS
)


class CurrencyModule:


    def __init__(self):

        self.voice = VoiceCommand()
        self.tts = TextToSpeech()



    def start(self):

        self.tts.speak(
            "What do you want to do? Check note or count money"
        )


        command = self.voice.listen_once()



        if any(
            x in command
            for x in CHECK_NOTE_COMMANDS
        ):

            self.tts.speak(
                "Note checking started"
            )

            check_note_mode()



        elif any(
            x in command
            for x in COUNT_MONEY_COMMANDS
        ):

            self.tts.speak(
                "Money counting started"
            )

            count_money_mode()


        else:

            self.tts.speak(
                "Command not recognised"
            )