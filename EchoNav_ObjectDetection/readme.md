# EchoNav – Real-Time Object Detection & Voice Navigation

EchoNav is a real-time computer-vision based assistive system that detects objects using **YOLO**, analyzes their **position, proximity, and movement**, and provides **voice-based alerts** using Text-to-Speech (TTS).

The system is designed to help a user understand their surrounding environment through audio feedback.

---

## 🚀 Features

* 🎥 Real-time camera-based object detection
* 🤖 YOLO object detection
* 🆔 Object tracking with tracking IDs
* 📍 Position detection:

  * Left
  * Center
  * Right
* 📏 Proximity estimation:

  * Very far
  * Far
  * Nearby
  * Very close
* 🚶 Movement detection:

  * Stationary
  * Moving left
  * Moving right
  * Approaching
  * Moving away
* 🔊 Text-to-Speech voice announcements
* 🚨 Priority-based emergency alerts
* ⏱️ Alert cooldown to avoid repeated announcements
* 🧠 Stable scene detection before announcing changes
* 📦 Important-object filtering
* 🖥️ Live bounding-box visualization
* ⚡ Controlled AI inference FPS for better performance

---

## 📂 Project Structure

```text
EchoNav_ObjectDetection/
│
├── main.py
├── detector.py
├── processor.py
├── alert_manager.py
├── tts_manager.py
├── config.py
├── requirements.txt
│
└── models/
    └── yolo11n.pt
```

---

## 🧩 System Architecture

```text
                Camera
                   │
                   ▼
            ┌─────────────┐
            │   YOLO      │
            │  Detector   │
            └──────┬──────┘
                   │
                   ▼
          Object Detection
                   │
                   ▼
        ┌────────────────────┐
        │ Detection Processor│
        └─────────┬──────────┘
                  │
        ┌─────────┼───────────┐
        ▼         ▼           ▼
     Position  Proximity   Movement
        │         │           │
        └─────────┼───────────┘
                  ▼
          Detection Filtering
                  │
                  ▼
          Alert Manager
                  │
           Priority + Stability
                  │
                  ▼
             TTS Manager
                  │
                  ▼
            🔊 Voice Alert
```

---

# 🛠️ Technologies Used

* **Python**
* **OpenCV**
* **Ultralytics YOLO**
* **PyTorch**
* **pyttsx3**
* **NumPy**
* **Threading**
* **Queue**
* **Math**

---

# 📦 Installation

### 1. Clone/download the project

Place the project on your computer:

```bash
EchoNav_ObjectDetection
```

### 2. Open the project directory

```bash
cd EchoNav_ObjectDetection
```

### 3. Create a virtual environment

```bash
python -m venv venv
```

Activate it on Windows:

```bash
venv\Scripts\activate
```

### 4. Install dependencies

```bash
pip install -r requirements.txt
```

---

# 🤖 YOLO Model

Place the YOLO model inside:

```text
models/
└── yolo11n.pt
```

The detector loads the model and performs real-time object detection from the camera.

---

# ▶️ Running the Project

Start the application with:

```bash
python main.py
```

You should see:

```text
Starting EchoNav Object Detection...
Loading YOLO model...
YOLO model loaded.
TTS engine ready.
Camera started.
```

A camera window will open showing the detected objects.

Press:

```text
Q
```

to exit the application.

---

# 🔍 Detection Processing

Each detected object is processed to determine:

```text
Object
Tracking ID
Confidence
Position
Proximity
Movement
Bounding Box
Area Ratio
```

Example:

```text
person
ID: 5
confidence: 0.89
position: center
proximity: nearby
movement: approaching
```

---

# 📍 Position Detection

The camera frame is divided into three horizontal regions:

```text
┌────────────┬────────────┬────────────┐
│            │            │            │
│    LEFT    │   CENTER   │    RIGHT   │
│            │            │            │
└────────────┴────────────┴────────────┘
```

The system generates voice descriptions such as:

```text
1 person nearby on your left
```

```text
1 person very close ahead
```

```text
1 chair far on your right
```

---

# 📏 Proximity Detection

EchoNav estimates proximity using the object's bounding-box area relative to the camera frame.

| Area Ratio    | Proximity  |
| ------------- | ---------- |
| `< 0.04`      | Very far   |
| `0.04 – 0.12` | Far        |
| `0.12 – 0.30` | Nearby     |
| `>= 0.30`     | Very close |

These values are currently configured in `processor.py`.

---

# 🚶 Movement Detection

EchoNav tracks objects using their YOLO tracking IDs.

Movement can be classified as:

```text
stationary
moving left
moving right
approaching
moving away
```

The approaching/moving-away system uses a short history of bounding-box sizes rather than relying on a single frame.

This reduces false movement detections caused by small YOLO bounding-box fluctuations.

---

# 🔊 Voice System

EchoNav uses `pyttsx3` for offline Text-to-Speech.

The TTS system uses a background worker thread and speech queue so that:

* Camera processing can continue
* Multiple alerts can be queued
* Higher-priority alerts can be processed first
* Emergency alerts can clear lower-priority waiting messages

Example:

```text
VOICE: 1 person nearby ahead
```

---

# 🚨 Alert System

The `AlertManager` determines when an announcement should be made.

It considers:

### Object priority

Different objects can have different base priorities.

### Proximity

```text
Very close → higher priority
Nearby     → medium priority
Far        → lower priority
```

### Movement

```text
Approaching → high priority
Moving left/right → increased priority
Moving away → reduced priority
```

The highest priority detection determines the alert priority.

---

# 🧠 Stable Alerts

EchoNav doesn't announce every small change detected by YOLO.

The alert manager checks whether a new scene remains stable for multiple frames before announcing it.

It also uses a cooldown period to prevent the same situation from being announced repeatedly.

For example, instead of saying:

```text
Person ahead
Person ahead
Person ahead
Person ahead
Person ahead
```

continuously, EchoNav announces the situation and waits for a meaningful scene change.

---

# 🎯 Important Objects

The current important-object list includes:

```text
person
car
truck
bus
motorcycle
bicycle
dog
cat
chair
couch
bench
suitcase
```

Very-close objects can be announced even if they are not in this list.

---

# 🖥️ Live Visualization

The application displays bounding boxes around detected objects.

Example:

```text
┌─────────────────────────────┐
│                             │
│      ┌─────────────┐        │
│      │   person    │        │
│      │             │        │
│      └─────────────┘        │
│                             │
└─────────────────────────────┘
```

The label includes:

```text
object
confidence
position
proximity
```

Example:

```text
person 0.91 center very close
```

---

# ⚙️ Configuration

Important settings are stored in:

```text
config.py
```

This includes settings such as:

* Target inference FPS
* Alert cooldown
* Object priorities

Movement-related settings are currently handled by `DetectionProcessor`.

---

# 🧪 Example Output

```text
--- DETECTIONS ---

person | ID: 1 | confidence: 0.91 |
position: center |
proximity: very close |
movement: stationary

ALERT PRIORITY: 140

🚨 EMERGENCY ALERT:
1 person very close ahead

VOICE:
1 person very close ahead
```

Another example:

```text
person | ID: 3 | confidence: 0.88 |
position: center |
proximity: nearby |
movement: approaching
```

Voice:

```text
1 person nearby, approaching ahead
```

---

# 🧹 Exiting

Press:

```text
Q
```

The application will:

1. Stop camera capture
2. Release the camera
3. Close OpenCV windows
4. Stop the application

---

# 🔮 Future Improvements

Possible future enhancements:

* 🎯 Better distance estimation using depth cameras
* 🧭 Directional audio
* 🗺️ Spatial scene understanding
* 🚦 Traffic-light and sign detection
* 🚧 Obstacle detection
* 👤 Improved person tracking
* 📱 Mobile deployment
* 🎧 Bluetooth/earphone support
* 🧠 More advanced scene descriptions
* 🔔 Different sounds for emergency levels
* 📊 Detection and performance logging

---

# 👨‍💻 Project Status

**Current Status: Working Prototype ✅**

The current system successfully performs:

```text
Camera
   ↓
YOLO Detection
   ↓
Object Tracking
   ↓
Position
   ↓
Proximity
   ↓
Movement
   ↓
Alert Priority
   ↓
Stable Alert Detection
   ↓
Text-to-Speech
```

EchoNav is currently focused on building a reliable **real-time visual-to-audio environment awareness system**.
