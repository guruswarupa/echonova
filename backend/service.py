"""Frame-based adapters. Models load once; standalone camera loops are never imported."""
import os
from pathlib import Path
from threading import Lock

from EchoNav_ObjectDetection.processor import DetectionProcessor
from EchoNav_OCR.text_processor import TextProcessor

ROOT = Path(__file__).resolve().parents[1]


class ModelUnavailable(RuntimeError):
    pass


class ModelBusy(RuntimeError):
    pass


class VisionService:
    def __init__(self):
        self.models = {}
        self.locks = {mode: Lock() for mode in ("objects", "ocr", "currency")}

    def _load(self, mode):
        if mode in self.models:
            return self.models[mode]
        if mode == "objects":
            from ultralytics import YOLO
            path = Path(os.getenv("OBJECT_MODEL_PATH", str(ROOT / "EchoNav_ObjectDetection/models/yolo11n.pt")))
            if not path.is_file():
                raise ModelUnavailable("Object model weights were not found.")
            model = YOLO(str(path))
        elif mode == "ocr":
            import easyocr
            model = easyocr.Reader(["en"], gpu=False)
        else:
            key = os.getenv("ROBOFLOW_API_KEY")
            if not key:
                raise ModelUnavailable("Set ROBOFLOW_API_KEY to enable currency recognition.")
            from inference import get_model
            model = get_model(model_id=os.getenv("CURRENCY_MODEL_ID", "indian-currency-detection-elfyf/1"), api_key=key)
        self.models[mode] = model
        return model

    def analyze(self, frame, mode):
        # Serialize access to models that are not thread safe. No tracking state
        # is shared between different clients or unrelated uploaded images.
        lock = self.locks[mode]
        if not lock.acquire(blocking=False):
            raise ModelBusy("This model is processing another image. Try again shortly.")
        try:
            model = self._load(mode)
            if mode == "objects":
                result = model.predict(frame, conf=0.60, verbose=False)[0]
                processor = DetectionProcessor()
                detections = processor.process(result)
                for item in detections:
                    item["movement"] = "unknown"
                spoken = processor.create_sentence(processor.filter_for_announcement(detections))
                spoken = spoken.replace(", unknown", "")
                return {"detections": detections, "counts": dict(processor.count_objects(detections)),
                        "speech": spoken, "proximity_method": "bounding_box_area_heuristic"}
            if mode == "ocr":
                results = [r for r in model.readtext(frame) if float(r[2]) >= 0.5]
                text = TextProcessor().create_page_text(results)
                return {"text": text, "speech": text, "regions": [
                    {"box": [[float(x), float(y)] for x, y in box], "text": value,
                     "confidence": float(conf)} for box, value, conf in results]}
            predictions = model.infer(frame)[0].predictions
            notes = []
            for p in predictions:
                if p.confidence < 0.70:
                    continue
                label = str(p.class_name)
                value = int(label) if label in {"10", "20", "50", "100", "200", "500", "2000"} else None
                notes.append({"label": label, "value": value, "confidence": float(p.confidence),
                              "box": {"x": float(p.x), "y": float(p.y),
                                      "width": float(p.width), "height": float(p.height)}})
            total = sum(n["value"] or 0 for n in notes)
            return {"notes": notes, "visible_total": total, "currency": "INR",
                    "speech": "; ".join(f"{n['value']} rupees" if n["value"] else f"Unrecognized denomination: {n['label']}" for n in notes)}
        finally:
            lock.release()
