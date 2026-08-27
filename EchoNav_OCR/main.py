
import cv2
import time

from ocr_engine import OCREngine
from text_processor import TextProcessor
from tts_manager import TTSManager

from config import CAMERA_INDEX, OCR_INTERVAL


# ========================================
# OCR CONFIDENCE THRESHOLD
# ========================================

OCR_CONFIDENCE_THRESHOLD = 0.40


def main():

    print("Starting EchoNav OCR...")

    # ========================================
    # LOAD COMPONENTS
    # ========================================

    ocr = OCREngine()

    processor = TextProcessor()

    tts = TTSManager()

    # ========================================
    # OPEN CAMERA
    # ========================================

    camera = cv2.VideoCapture(
        CAMERA_INDEX
    )

    if not camera.isOpened():

        print(
            "ERROR: Cannot open camera."
        )

        return

    print("Camera started.")

    # ========================================
    # OCR TIMING
    # ========================================

    last_ocr_time = 0

    # ========================================
    # MAIN LOOP
    # ========================================

    while True:

        success, frame = camera.read()

        if not success:

            print(
                "Failed to read camera frame."
            )

            break

        current_time = time.time()

        # ========================================
        # RUN OCR AT INTERVAL
        # ========================================

        if (
            current_time - last_ocr_time
            >= OCR_INTERVAL
        ):

            last_ocr_time = current_time

            # ------------------------------------
            # RUN OCR
            # ------------------------------------

            results = ocr.extract_text(
                frame
            )

            # ========================================
            # FILTER OCR RESULTS
            # ========================================

            valid_results = []

            if results:

                for result in results:

                    bbox = result[0]

                    detected_text = result[1]

                    confidence = float(
                        result[2]
                    )

                    # --------------------------------
                    # CONFIDENCE FILTER
                    # --------------------------------

                    if (
                        confidence
                        < OCR_CONFIDENCE_THRESHOLD
                    ):

                        print(
                            f"IGNORED LOW CONFIDENCE: "
                            f"{detected_text} | "
                            f"confidence: "
                            f"{confidence:.2f}"
                        )

                        continue

                    # --------------------------------
                    # CLEAN TEXT
                    # --------------------------------

                    text = processor.clean_text(
                        [detected_text]
                    )

                    if not text:

                        continue

                    valid_results.append(
                        result
                    )

                # ========================================
                # CREATE COMPLETE PAGE TEXT
                # ========================================

                if valid_results:

                    page_text = (
                        processor.create_page_text(
                            valid_results
                        )
                    )

                    if page_text:

                        print(
                            "\nREADING ORDER:"
                        )

                        print(
                            page_text
                        )

                        # ========================================
                        # STABLE PAGE TEXT
                        # ========================================

                        if processor.is_stable_new_text(
                            page_text
                        ):

                            print(
                                "QUEUED PAGE:",
                                page_text
                            )

                            tts.speak(
                                page_text
                            )

        # ========================================
        # KEEP CAMERA LOOP RUNNING
        # ========================================

        time.sleep(0.01)

    # ========================================
    # CLEANUP
    # ========================================

    camera.release()

    print(
        "EchoNav OCR stopped."
    )


if __name__ == "__main__":

    main()

