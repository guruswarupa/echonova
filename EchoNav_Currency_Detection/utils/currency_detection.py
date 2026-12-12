"""Responsive camera preview with one inference and speech job at a time."""
from time import monotonic
import cv2
from config import CAMERA_INDEX, CONFIDENCE_THRESHOLD
from utils.background import BackgroundJob
from utils.roboflow_detector import detect_currency
from utils.currency_processor import get_currency_value
from utils.tts import TextToSpeech


def check_note_mode():
    _run_camera(counting=False)


def count_money_mode():
    _run_camera(counting=True)


def _run_camera(counting):
    camera = cv2.VideoCapture(CAMERA_INDEX)
    camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    camera.set(cv2.CAP_PROP_BUFFERSIZE, 1)
    inference, speech = BackgroundJob(), BackgroundJob()
    tts = TextToSpeech()
    predictions = []
    candidate = None
    matches = misses = total = 0
    last_value = None
    note_added = False
    next_inference = 0
    message = "Loading currency model..."
    title = "Count Money" if counting else "Check Note"
    try:
        if not camera.isOpened():
            raise RuntimeError("Camera could not be opened")
        while True:
            ok, frame = camera.read()
            if not ok:
                break
            ready, result, error = inference.poll()
            if ready:
                if error:
                    predictions = []
                    message = "Inference failed. Retrying..."
                    print("Currency inference failed:", type(error).__name__)
                    next_inference = monotonic() + 3
                else:
                    predictions = [p for p in result.get("predictions", [])
                                   if p["confidence"] >= CONFIDENCE_THRESHOLD
                                   and get_currency_value(p["class"]) is not None]
                    # Confirm on separate completed inferences, never preview frames.
                    best = max(predictions, key=lambda p: p["confidence"], default=None)
                    value = get_currency_value(best["class"]) if best else None
                    if value is None:
                        misses += 1
                        candidate, matches = None, 0
                        if misses >= 3:
                            note_added, last_value = False, None
                    else:
                        misses = 0
                        matches = matches + 1 if value == candidate else 1
                        candidate = value
                        if matches >= 3 and ((counting and not note_added) or (not counting and value != last_value)):
                            announcement = f"{value} rupee note"
                            if counting:
                                announcement = f"{value} rupees added. Total is {total + value} rupees"
                            # Commit only when the speech worker accepts the announcement.
                            if speech.submit(tts.speak, announcement):
                                if counting:
                                    total += value
                                    note_added = True
                                last_value = value
                    message = "Ready" if predictions else "No note detected"
            if monotonic() >= next_inference:
                # Copy only when a job can be submitted. Never enqueue old frames.
                if inference.submit(detect_currency, frame.copy()):
                    next_inference = monotonic() + 0.5
            for p in predictions:
                x, y, w, h = (int(p[k]) for k in ("x", "y", "width", "height"))
                cv2.rectangle(frame, (x-w//2, y-h//2), (x+w//2, y+h//2), (0,255,0), 2)
                cv2.putText(frame, f"{p['class']} rupees", (x-w//2, max(20, y-h//2-8)),
                            cv2.FONT_HERSHEY_SIMPLEX, .6, (0,255,0), 2)
            label = f"Total: {total} INR | {message}" if counting else message
            cv2.putText(frame, label, (15,30), cv2.FONT_HERSHEY_SIMPLEX, .6, (0,255,0), 2)
            # Always pump GUI events, including empty predictions and slow model calls.
            cv2.imshow(title, frame)
            if cv2.waitKey(1) & 0xFF == ord("q"):
                break
    finally:
        camera.release()
        cv2.destroyAllWindows()
