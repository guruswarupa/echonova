from ultralytics import YOLO

from config import (
    MODEL_PATH,
    CONFIDENCE_THRESHOLD
)


class ObjectDetector:

    def __init__(self):

        print("Loading YOLO model...")

        self.model = YOLO(MODEL_PATH)

        print("YOLO model loaded.")

    def detect(self, frame):

        results = self.model.track(
            source=frame,
            conf=CONFIDENCE_THRESHOLD,
            persist=True,
            verbose=False
        )

        return results[0]