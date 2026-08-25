import cv2
import time

from detector import ObjectDetector
from processor import DetectionProcessor
from alert_manager import AlertManager
from tts_manager import TTSManager

from config import TARGET_INFERENCE_FPS, ALERT_COOLDOWN


def main():

    print("Starting EchoNav Object Detection...")

    # ========================================
    # LOAD COMPONENTS
    # ========================================

    detector = ObjectDetector()

    processor = DetectionProcessor()

    alert_manager = AlertManager(
        cooldown=ALERT_COOLDOWN
    )

    tts = TTSManager()

    # ========================================
    # OPEN CAMERA
    # ========================================

    camera = cv2.VideoCapture(0)

    if not camera.isOpened():

        print("ERROR: Cannot open camera.")

        return

    print("Camera started.")

    # ========================================
    # FRAME CONTROL
    # ========================================

    inference_interval = 1 / TARGET_INFERENCE_FPS

    last_inference_time = 0

    latest_detections = []

    # ========================================
    # MAIN LOOP
    # ========================================

    while True:

        success, frame = camera.read()

        if not success:

            print("Failed to read camera frame.")

            break

        current_time = time.time()

        # ========================================
        # RUN AI AT TARGET FPS
        # ========================================

        if (
            current_time - last_inference_time
            >= inference_interval
        ):

            last_inference_time = current_time

            # ----------------------------------------
            # YOLO DETECTION
            # ----------------------------------------

            result = detector.detect(frame)

            # ----------------------------------------
            # PROCESS DETECTIONS
            # ----------------------------------------

            latest_detections = processor.process(
                result
            )

            # ----------------------------------------
            # PRINT DETECTIONS
            # ----------------------------------------

            if latest_detections:

                print("\n--- DETECTIONS ---")

                for detection in latest_detections:

                    print(
                        f"{detection['object']} | "
                        f"ID: {detection['track_id']} | "
                        f"confidence: {detection['confidence']:.2f} | "
                        f"position: {detection['position']} | "
                        f"proximity: {detection['proximity']} | "
                        f"movement: {detection['movement']}"
                    )

            # ========================================
            # FILTER IMPORTANT OBJECTS
            # ========================================

            announcement_detections = (
                processor.filter_for_announcement(
                    latest_detections
                )
            )

            # ========================================
            # CREATE VOICE SENTENCE
            # ========================================

            sentence = processor.create_sentence(
                announcement_detections
            )

            # ========================================
            # CALCULATE ALERT PRIORITY
            # ========================================

            priority = alert_manager.calculate_priority(
                announcement_detections
            )

            # ========================================
            # SPEAK ALERT
            # ========================================

            if (
                sentence
                and alert_manager.should_alert(
                    announcement_detections
                )
            ):

                print(
                    "ALERT PRIORITY:",
                    priority
                )

                tts.speak(
                    sentence,
                    priority
                )

        # ========================================
        # DRAW DETECTION BOXES
        # ========================================

        if latest_detections:

            for detection in latest_detections:

                x1 = int(
                    detection["x1"]
                )

                y1 = int(
                    detection["y1"]
                )

                x2 = int(
                    detection["x2"]
                )

                y2 = int(
                    detection["y2"]
                )

                object_name = (
                    detection["object"]
                )

                confidence = (
                    detection["confidence"]
                )

                position = (
                    detection["position"]
                )

                proximity = (
                    detection["proximity"]
                )

                movement = (
                    detection["movement"]
                )

                # ----------------------------------------
                # CREATE LABEL
                # ----------------------------------------

                label = (
                    f"{object_name} "
                    f"{confidence:.2f} | "
                    f"{position} | "
                    f"{proximity} | "
                    f"{movement}"
                )

                # ----------------------------------------
                # DRAW BOUNDING BOX
                # ----------------------------------------

                cv2.rectangle(
                    frame,
                    (x1, y1),
                    (x2, y2),
                    (0, 255, 0),
                    2
                )

                # ----------------------------------------
                # DRAW LABEL
                # ----------------------------------------

                cv2.putText(
                    frame,
                    label,
                    (
                        x1,
                        max(y1 - 10, 20)
                    ),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.6,
                    (0, 255, 0),
                    2
                )

        # ========================================
        # SHOW CAMERA WINDOW
        # ========================================

        cv2.imshow(
            "EchoNav - Object Detection",
            frame
        )

        # ========================================
        # PRESS Q TO QUIT
        # ========================================

        if (
            cv2.waitKey(1)
            & 0xFF
            == ord("q")
        ):

            break

    # ========================================
    # CLEANUP
    # ========================================

    camera.release()

    cv2.destroyAllWindows()

    print("EchoNav stopped.")


# ========================================
# START PROGRAM
# ========================================

if __name__ == "__main__":

    main()