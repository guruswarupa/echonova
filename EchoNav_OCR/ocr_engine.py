import easyocr


class OCREngine:

    def __init__(self):

        print("Loading OCR model...")

        self.reader = easyocr.Reader(
            ["en"],
            gpu=False
        )

        print("OCR model loaded.")

    def extract_text(self, frame):

        results = self.reader.readtext(
            frame
        )

        return results