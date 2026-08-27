# EchoNav OCR

EchoNav OCR is a computer-vision-based text-reading module designed as part of the **EchoNav assistive navigation system**.

It uses a camera to capture the user's surroundings, **EasyOCR** to detect text, processes the detected text in screen-reading order, and uses **Text-to-Speech (TTS)** to read the detected page aloud.

The current version is designed primarily for **reading books, pages, labels, signs, and other visible English text**.

---

## Features

* Real-time camera input
* English text detection using EasyOCR
* OCR confidence filtering
* Multi-text detection from a single camera frame
* Reading-order sorting
* Top-to-bottom text ordering
* Left-to-right text ordering within each line
* Multi-line page reading
* OCR result cleaning
* OCR result normalization
* Stable-page detection
* Detection of new pages/books
* Text-to-Speech output
* Background TTS worker
* Speech queue
* CPU-compatible OCR
* Configurable OCR interval

---

# System Flow

```text
                    CAMERA
                       |
                       v
              +----------------+
              |   Video Frame  |
              +----------------+
                       |
                       v
              +----------------+
              |    EasyOCR     |
              | Text Detection |
              +----------------+
                       |
                       v
              +----------------+
              |   Confidence   |
              |    Filtering   |
              +----------------+
                       |
                       v
              +----------------+
              | TextProcessor  |
              +----------------+
                       |
             +---------+---------+
             |                   |
             v                   v
       Clean Text          Get Text Boxes
                                 |
                                 v
                       Reading Order Sorting
                                 |
                         +-------+-------+
                         |               |
                         v               v
                    Top -> Bottom   Left -> Right
                         |               |
                         +-------+-------+
                                 |
                                 v
                         Complete Page Text
                                 |
                                 v
                       Stability Detection
                                 |
                                 v
                         New Stable Page
                                 |
                                 v
                         TTS Speech Queue
                                 |
                                 v
                       Text-to-Speech Output
```

---

# How It Works

## 1. Camera

The system starts the computer's camera using OpenCV.

```python
camera = cv2.VideoCapture(CAMERA_INDEX)
```

The camera continuously captures frames.

The system does **not** run OCR on every camera frame.

Instead, OCR runs according to:

```python
OCR_INTERVAL
```

This reduces unnecessary CPU usage.

---

# 2. EasyOCR

The OCR engine uses:

```text
EasyOCR
```

with English language support.

The OCR model is loaded using:

```python
easyocr.Reader(
    ["en"],
    gpu=False
)
```

The current implementation uses the CPU.

EasyOCR returns information such as:

```text
Bounding Box
Detected Text
Confidence
```

Example:

```text
[
    bounding_box,
    "The sun is hot",
    0.91
]
```

---

# 3. Confidence Filtering

Not every OCR result is reliable.

For example:

```text
Kaliu        0.13
7om          0.28
Grade        0.22
The sun is   0.91
```

Low-confidence results are ignored.

The current threshold in `main.py` is:

```python
OCR_CONFIDENCE_THRESHOLD = 0.40
```

Therefore:

```text
0.40 and above → accepted
below 0.40     → ignored
```

This helps reduce random OCR noise.

---

# 4. Text Cleaning

The `TextProcessor` cleans the OCR output.

It:

* Removes unnecessary spaces
* Removes empty text
* Removes extremely short OCR noise
* Normalizes whitespace

For example:

```text
"  The     sun    is    hot  "
```

becomes:

```text
"The sun is hot"
```

---

# 5. Detecting Text Position

Every OCR result has a bounding box.

The bounding box tells us where the text is located on the camera screen.

The system calculates the center of the bounding box.

It can therefore determine whether text is:

```text
LEFT
CENTER
RIGHT
```

The current OCR module uses position mainly for reading-order processing.

The navigation-specific interpretation of positions can be expanded later in the navigation feature.

---

# 6. Reading Order

This is one of the most important parts of the OCR system.

A book page can contain many separate OCR detections.

For example, EasyOCR may detect:

```text
The
sun
is
hot
The
sky
is
blue
```

Each detection has its own screen position.

The `TextProcessor` sorts them.

### First: Top → Bottom

The system compares the vertical position (`center_y`) of every text box.

The upper text comes first.

### Second: Left → Right

If multiple text boxes belong to approximately the same line, they are sorted using their horizontal position (`center_x`).

Therefore:

```text
Line 1:
The → sun → is → hot

Line 2:
The → sky → is → blue
```

becomes:

```text
The sun is hot The sky is blue
```

The intended reading order is:

```text
Top
 ↓
Bottom

Within each line:
Left → Right
```

---

# 7. Creating Complete Page Text

After sorting the OCR detections, the system combines them.

For example:

```text
Short English Sentences for Grade 1
The sun is hot.
The sky is blue.
Birds can fly.
```

The processor creates one page-level text representation:

```text
Short English Sentences for Grade 1 The sun is hot The sky is blue Birds can fly
```

This is then passed to the stability system.

---

# 8. Stable Page Detection

OCR can produce slightly different results from frame to frame.

For example:

### Scan 1

```text
The sun is hot
```

### Scan 2

```text
The sun is hot.
```

### Scan 3

```text
The sun is hot
```

These are essentially the same page content even though the OCR strings aren't exactly identical.

Therefore, the processor uses **text similarity** instead of requiring exact equality.

The current similarity threshold is:

```python
self.similarity_threshold = 0.85
```

The processor waits for sufficiently similar OCR results before accepting the page.

This prevents the system from immediately speaking unstable OCR results.

---

# 9. Detecting a New Page

The system remembers the last page that was spoken.

For example:

```text
Book Page 1
    ↓
Read Page 1
```

If the user removes the page and shows another page:

```text
Book Page 2
```

the new OCR result should be sufficiently different from the previous spoken text.

The processor then treats it as a new page candidate.

After the new page becomes stable, it is sent to TTS.

This allows the system to handle:

```text
Page 1
   ↓
Page 2
   ↓
Page 3
```

without repeatedly reading the same page.

---

# 10. Text-to-Speech

The OCR module uses a separate TTS manager.

The TTS system runs in a background worker thread.

The architecture is:

```text
Main Camera/OCR Thread
          |
          v
      TTS Queue
          |
          v
   Background Worker
          |
          v
      pyttsx3
          |
          v
       Speaker
```

This prevents the camera/OCR loop from being blocked while speech is playing.

---

# 11. Speech Queue

Detected page text is placed into a speech queue.

For example:

```text
Page 1
Page 2
Page 3
```

can be queued for speech.

The TTS worker processes the queue sequentially.

This prevents multiple speech requests from trying to use the speech engine simultaneously.

---

# Project Structure

The current OCR module is organized approximately as:

```text
EchoNav_OCR/
│
├── main.py
├── ocr_engine.py
├── text_processor.py
├── tts_manager.py
├── config.py
│
└── README.md
```

---

# File Responsibilities

## `main.py`

Controls the complete OCR pipeline.

Responsibilities:

* Start the application
* Initialize OCR
* Initialize text processing
* Initialize TTS
* Open the camera
* Capture frames
* Run OCR periodically
* Filter OCR confidence
* Create page text
* Check page stability
* Send stable text to TTS
* Handle shutdown

---

## `ocr_engine.py`

Responsible for EasyOCR.

Main responsibility:

```text
Camera frame
     ↓
EasyOCR
     ↓
OCR results
```

It initializes the EasyOCR model and extracts text from frames.

---

## `text_processor.py`

Responsible for processing OCR results.

Responsibilities include:

* Cleaning OCR text
* Normalizing text
* Calculating text similarity
* Reading-order sorting
* Detecting text boxes
* Grouping text into lines
* Creating complete page text
* Detecting stable pages
* Detecting new page content

---

## `tts_manager.py`

Responsible for speech.

Responsibilities:

* Initialize TTS
* Create background worker
* Maintain speech queue
* Queue speech requests
* Speak text sequentially
* Prevent TTS requests from interfering with each other

---

## `config.py`

Contains configurable settings such as:

```python
CAMERA_INDEX
OCR_INTERVAL
```

These values allow the system behavior to be changed without modifying the main application logic.

---

# Installation

Make sure Python is installed.

Open Command Prompt inside the project directory:

```text
cd C:\Users\heman\Desktop\echonava\EchoNav_OCR
```

Install the required packages:

```text
pip install easyocr opencv-python pyttsx3 torch torchvision
```

If the project already has a `requirements.txt`, install using:

```text
pip install -r requirements.txt
```

---

# Running the Project

Open Command Prompt:

```text
cd C:\Users\heman\Desktop\echonava\EchoNav_OCR
```

Run:

```text
python main.py
```

You should see:

```text
Starting EchoNav OCR...
Loading OCR model...
OCR model loaded.
Starting TTS worker...
Camera started.
```

Then show a book page to the camera.

---

# Example

Suppose the camera sees:

```text
Short English Sentences for Grade 1

The sun is hot.

The sky is blue.

Birds can fly.
```

EasyOCR detects multiple text regions.

The processor sorts them:

```text
Short English Sentences for Grade 1
The sun is hot
The sky is blue
Birds can fly
```

The page is checked for stability.

Once stable:

```text
QUEUED PAGE:
Short English Sentences for Grade 1 The sun is hot The sky is blue Birds can fly
```

The TTS worker then reads it through the speaker.

---

# Important OCR Behavior

## OCR does not continuously read every frame

The camera continuously captures frames, but OCR runs only at the configured interval.

This is controlled by:

```python
OCR_INTERVAL
```

This reduces unnecessary processing.

---

## The whole visible page is processed

When OCR runs, EasyOCR analyzes the camera frame and detects all sufficiently confident text regions that it can see.

The processor then attempts to construct the page in reading order.

It is therefore not intentionally restricted to only one word or one line.

---

## OCR accuracy depends on the camera image

The system may produce incorrect text if:

* The book is too far away
* Lighting is poor
* Text is blurry
* The camera is moving
* Text is very small
* The page is tilted significantly
* Text has unusual fonts
* OCR confidence is low

This is expected behavior for camera-based OCR.

---

# Recommended Testing

Test using a clear printed page.

### Test 1 — Single page

Hold a book page steadily in front of the camera.

Expected:

```text
OCR detects page
       ↓
Text is sorted
       ↓
Page becomes stable
       ↓
Page is spoken
```

### Test 2 — Same page

Keep the same page in front of the camera.

Expected:

```text
The same page should NOT be repeatedly spoken.
```

### Test 3 — New page

Turn to another page.

Expected:

```text
Old page
   ↓
New OCR content detected
   ↓
New page becomes stable
   ↓
New page is spoken
```

### Test 4 — Different book

Remove the first book and show another book.

Expected:

```text
Book 1
   ↓
Book 1 is read

Remove book

Book 2
   ↓
Book 2 is detected
   ↓
Book 2 is read
```

---

# Current Limitations

The current OCR module is a **page-reading prototype**.

It does not yet provide perfect human-like book reading.

Possible limitations include:

* EasyOCR may misread words
* Some words may be missed
* Text boxes may occasionally be grouped into the wrong line
* Complex page layouts can affect reading order
* Multi-column pages may require additional layout detection
* Handwritten text is not the primary target
* Very small text may not be recognized reliably
* OCR currently runs on CPU
* Long pages can produce a long TTS sentence

---

# Current Architecture

EchoNav currently has separate functionality for different tasks.

```text
                    EchoNav
                       |
          +------------+------------+
          |                         |
          v                         v
 Object Detection                 OCR
          |                         |
          v                         v
 YOLO + OpenCV                 EasyOCR
          |                         |
          v                         v
 Object Processing           Text Processing
          |                         |
          v                         v
 Alert Manager                    TTS
          |                         |
          v                         v
       TTS Voice                TTS Voice
```

The OCR module is intentionally kept separate from the object-detection module.

This makes it easier to develop and test each feature independently.

---

# Future Integration

The OCR module can later become one component of the complete EchoNav system.

Possible future architecture:

```text
                    EchoNav
                       |
              +--------+--------+
              |        |        |
              v        v        v
          Object     OCR     Currency
         Detection  Reading  Detection
              |        |        |
              +--------+--------+
                       |
                       v
                 Decision Layer
                       |
                       v
                 Priority System
                       |
                       v
                  TTS Manager
                       |
                       v
                    Voice
```

Possible future features include:

* Navigation assistance
* Currency recognition
* Better book/page reading
* Multi-column document detection
* Better OCR preprocessing
* Automatic page-change detection
* Text summarization
* Important-text prioritization
* Mobile/Android integration

---

# Development Philosophy

EchoNav is being developed as a modular system.

Instead of putting everything into one large Python file, each major responsibility is separated:

```text
Detection
    ↓
Processing
    ↓
Decision
    ↓
Speech
```

This makes the project:

* Easier to debug
* Easier to test
* Easier to extend
* Easier to integrate with Android later
* Easier to replace individual components

---

# Current Status

### Object Detection

**Implemented**

* YOLO object detection
* Object tracking
* Position detection
* Proximity estimation
* Movement estimation
* Alert priority
* Stable detection
* TTS alerts

### OCR

**Implemented**

* EasyOCR
* English text detection
* Confidence filtering
* Multi-text detection
* Reading-order sorting
* Multi-line page processing
* Stable-page detection
* New-page detection
* TTS reading
* Background speech queue

### Next Planned Features

The next major EchoNav feature can be developed independently, such as:

```text
Currency Recognition
```

or:

```text
Navigation Assistance
```

The navigation module can later use object position and movement information from the object-detection system.

---

# Summary

The current EchoNav OCR pipeline is:

```text
Camera
  ↓
Capture Frame
  ↓
EasyOCR
  ↓
Detect All Visible Text
  ↓
Confidence Filtering
  ↓
Clean Text
  ↓
Calculate Text Positions
  ↓
Group Text Into Lines
  ↓
Top → Bottom
  ↓
Left → Right
  ↓
Create Complete Page Text
  ↓
Compare With Previous OCR Results
  ↓
Wait For Stable Page
  ↓
Detect New Page
  ↓
Speech Queue
  ↓
Background TTS Worker
  ↓
Speaker
```

The goal of this module is to allow EchoNav to **look at visible printed text and read it aloud in a natural screen-reading order**, while avoiding repeated reading of the same page.
