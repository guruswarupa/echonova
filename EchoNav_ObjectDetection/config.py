MODEL_PATH = "models/yolo11n.pt"

CONFIDENCE_THRESHOLD = 0.60

# How many camera frames per second we want to process
TARGET_INFERENCE_FPS = 5

# Don't repeat the same/similar announcement too frequently
ALERT_COOLDOWN = 4

# Approximate proximity thresholds
VERY_CLOSE_AREA = 0.20
NEAR_AREA = 0.08

# ========================================
# OBJECT PRIORITIES
# ========================================

OBJECT_PRIORITIES = {

    # Very high priority
    "car": 100,
    "truck": 100,
    "bus": 100,
    "motorcycle": 100,

    # People
    "person": 90,

    # Animals
    "dog": 80,
    "cat": 70,

    # Possible obstacles
    "bicycle": 80,
    "chair": 70,
    "couch": 70,
    "bench": 70,
    "suitcase": 70,

    # Lower priority
    "backpack": 50,
    "bottle": 30,
    "laptop": 20,
    "cell phone": 20,
    "cup": 20,
    "book": 10
}