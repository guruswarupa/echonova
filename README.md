# Backend terminal command and then use in phone
python -m uvicorn backend.app:app --host 0.0.0.0 --port 8000 --ssl-certfile certificates/cert.pem --ssl-keyfile certificates/key.pem

# run this main
.\EchoNav_Currency_Detection\currencyenv\Scripts\python.exe -m uvicorn backend.app:app --host 0.0.0.0 --port 8000 --ssl-certfile certificates/cert.pem --ssl-keyfile certificates/key.pem

# ip address fetch
ipconfig
https://172.18.5.30:8000 if using hotspot

# currency terminal command
cd c:\Users\heman\Desktop\echonava\EchoNav_Currency_Detection
.\currencyenv\Scripts\python.exe main.py

# object detection
python main.py

# ocr
python main.py

# EchoNav AI

Shared Python backend for the existing object, OCR, and Indian currency modules.
The original standalone applications remain available in their folders.

## Run locally (PowerShell)

Use Python 3.11 in a fresh environment for the ML dependencies:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python -m pip install -r backend/requirements.txt
Copy-Item .env.example .env
# Edit .env and set your Roboflow key before using currency mode.
.\.venv\Scripts\python -m uvicorn backend.app:app --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000/docs to upload images and test each mode.
Open http://127.0.0.1:8000/ for the camera interface on your laptop.
EasyOCR may download its weights on first use. Currency uses the existing
Roboflow model through the `inference` SDK and may require network access to
initialize. Models load on their first request and are reused.

## API

- `GET /health`: process health and models loaded so far; this does not verify all models are ready.
- `POST /api/command`: resolve a spoken transcript or button command into a model selection.
- `POST /api/analyze/objects`: object boxes, confidence, counts, position, heuristic proximity, speech.
- `POST /api/analyze/ocr`: reading-order text, regions, confidence, speech.
- `POST /api/analyze/currency`: visible notes, recognized denominations, visible INR total, speech.

Each POST accepts multipart form data with an image field named `file`.
Maximum compressed image size: 8 MB; maximum decoded size: 16 million pixels.

```powershell
curl.exe -X POST http://127.0.0.1:8000/api/analyze/objects -F "file=@test.jpg"
```

The camera client should send one frame at a time, wait for the response, and
speak the `speech` field using its own TTS. Choose a mode explicitly: continuous
objects, on-demand OCR, or on-demand currency. Keep a cooldown on repeated speech.
Returning speech to the client also supports a future phone client without
playing audio on the backend machine.

## Phone buttons and speech

The same local web interface supports buttons and push-to-talk speech commands:

| Button | Spoken examples | Selected model |
| --- | --- | --- |
| Explore | explore, detect objects | objects |
| Read text | read text, read page | ocr |
| Identify money | identify money, check note | currency |
| Stop | stop, pause | none |

Start the camera, then choose an action. Explore processes frames repeatedly,
with one second between completed requests. OCR and currency capture one image;
use Capture again or repeat the command for another image. Stop cancels pending
client requests, ignores outdated results, stops speech, and turns off the camera.
An inference already executing on the laptop can finish after cancellation.

Speech is converted to text by the phone browser, then sent as JSON:

```json
{"command": "read text", "source": "speech"}
```

Buttons send the same request with, for example, `"command": "ocr"` and
`"source": "button"`. The backend returns the selected mode; the phone includes
it in each subsequent image request. There is no global selected model shared
between phones. The backend does not yet accept raw microphone audio.

Voice input requires a supported browser and microphone permission; its browser
recognition service may require internet and may process audio remotely. Buttons
work without speech recognition. Speech playback also depends on the browser.

### Connect a phone

Both devices should use the same Wi-Fi. Serve this app over HTTPS with a
certificate trusted by the phone. A plain HTTP laptop LAN address cannot normally
access the phone camera. With your trusted certificate and key available:

```powershell
.\.venv\Scripts\python -m uvicorn backend.app:app --host 0.0.0.0 --port 8000 --ssl-certfile path/to/cert.pem --ssl-keyfile path/to/key.pem
```

Allow inbound port 8000 on your private Wi-Fi network if needed. Open
`https://YOUR-LAPTOP-LAN-IP:8000/` on your phone; the certificate must cover that
address. The interface and API share one origin, so no separate API URL is needed.
HTTPS/certificate installation and firewall configuration have not been performed
by this project. Keep this unauthenticated development server on a trusted network.

## Current scope

This provides a frame inference backend and phone-friendly camera UI with speech
commands and browser TTS. It does not yet provide multi-frame money counting, temporal motion tracking,
route navigation, or calibrated distance. Currency totals describe only the
current image and must not be accumulated across frames. Unknown labels have
null values and are excluded from the total.

Object proximity is based on apparent box area, not measured distance. Motion
is reported as unknown for individual frames. These outputs are experimental
environment descriptions and cannot establish that a route is safe.

Next steps are testing camera and voice permissions on the actual phone, adding
session-scoped tracking, and evaluating the system on recorded scenes.

Run command/API checks with `python -m unittest backend.test_commands` (requires
`httpx` in addition to backend dependencies).

Do not commit API credentials. Existing legacy currency scripts also contain
embedded credentials; replace them and rotate the old key before sharing.

## Currency responsiveness fixes

The standalone currency camera now runs inference and speech in separate daemon
workers, with at most one job per worker and no frame backlog. Preview and the Q
key keep updating even with no detections or a slow model. Model loading is lazy;
confirmation uses three separate inference results. Money counting resets after
three empty inference results; remove the previous note before presenting the next.
Predicted boxes refer to the last analyzed frame and can lag behind live motion.

The web app sends currency/object images at a maximum edge of 640 pixels, keeps
OCR at 1280 pixels, and displays backend inference timing. A request times out in
30 seconds on the client; this does not terminate an executing native model call.
Models have independent locks. Additional requests to a busy model return 429
instead of waiting in a queue. If a model itself hangs permanently, restart the
backend; process-isolated hard cancellation is not implemented.

The Roboflow `get_model` adapter uses local inference with provider weights; it
is not a per-frame hosted HTTP call. First-time downloads and CPU inference can
still take time. Activate the environment containing `inference` to run currency.
Run regression checks with `python -m unittest backend.test_commands backend.test_performance`.

## Android app (`android/`)

Native Kotlin + Jetpack Compose client for the same backend. It uses CameraX for
frames, Android speech recognition for voice commands (or press **Volume Down**),
and the phone's text-to-speech for results. It talks plain HTTP on the LAN, so no
HTTPS certificate has to be installed on the phone.

1. Start the backend listening on the network (no SSL flags needed for the app):
   `python -m uvicorn backend.app:app --host 0.0.0.0 --port 8000`
2. Build: `cd android; .\gradlew.bat assembleDebug`
   (needs JDK 17 and the Android SDK; set `sdk.dir` in `android/local.properties`).
3. Install `android/app/build/outputs/apk/debug/app-debug.apk` (or run from Android Studio).
4. On first launch enter `LAPTOP-IP:8000` and tap **Test connection**.

Explore runs continuously (1 s between frames); Read text and Money capture one
frame, and tapping the camera view captures again. Buttons are large, TalkBack
labelled, and give haptic feedback; results are spoken and shown in a live region.
