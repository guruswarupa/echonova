const $ = id => document.getElementById(id);
const video = $('video');
let stream, mode = null, generation = 0, timer, recognition;
let busy = false, controller, listening = false, lastSpeech = '', lastSpokenAt = 0;
const status = text => { $('status').textContent = text; };

function speak(text, interrupt = false) {
  if (!$('audio').checked || !text || !('speechSynthesis' in window) || listening) return;
  if (!interrupt && (speechSynthesis.speaking || (text === lastSpeech && Date.now() - lastSpokenAt < 6000))) return;
  if (interrupt) speechSynthesis.cancel();
  lastSpeech = text; lastSpokenAt = Date.now();
  speechSynthesis.speak(new SpeechSynthesisUtterance(text));
}

function cancelWork() {
  generation++;
  clearTimeout(timer);
  controller?.abort();
}

function updateButtons() {
  document.querySelectorAll('[data-command]').forEach(button => button.setAttribute('aria-pressed', String(button.dataset.command === mode)));
  $('capture').disabled = !stream || !mode || mode === 'objects';
}

$('camera').onclick = async () => {
  if (stream) return;
  if (!navigator.mediaDevices?.getUserMedia) {
    status('Camera access requires HTTPS (or localhost) and a supported browser.'); return;
  }
  try {
    stream = await navigator.mediaDevices.getUserMedia({video: {facingMode: {ideal: 'environment'}, width: {ideal: 1280}}, audio: false});
    video.srcObject = stream;
    await video.play();
    $('camera').disabled = true;
    status('Camera ready. Choose an action or speak a command.');
    updateButtons();
  } catch (error) { status(`Camera unavailable: ${error.message}`); }
};

async function sendCommand(command, source) {
  // Invalidate old results immediately, including when Stop is pressed offline.
  cancelWork(); mode = null; updateButtons();
  if ('speechSynthesis' in window) speechSynthesis.cancel();
  if (command === 'stop') {
    stream?.getTracks().forEach(track => track.stop());
    stream = null; video.srcObject = null; $('camera').disabled = false;
    status('Stopped. Camera is off.');
  }
  const version = generation;
  try {
    const response = await fetch('/api/command', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({command, source})});
    const data = await response.json();
    if (version !== generation) return;
    if (!response.ok) throw new Error(data.detail || 'Command failed.');
    mode = data.mode;
    if (!mode) {
      stream?.getTracks().forEach(track => track.stop());
      stream = null; video.srcObject = null; $('camera').disabled = false;
    }
    updateButtons(); status(data.speech); speak(data.speech, true);
    if (mode && !stream) { status(`${data.speech} Start the camera, then select the action again.`); return; }
    if (mode) capture(version);
  } catch (error) { if (version === generation) status(error.message); }
}

async function capture(version = generation) {
  if (!mode || !stream || version !== generation) return;
  // Wait for an aborted request to settle before starting another inference.
  if (busy) { timer = setTimeout(() => capture(version), 100); return; }
  if (!video.videoWidth) { status('Camera is not ready. Try capture again.'); return; }
  busy = true;
  const selectedMode = mode;
  controller = new AbortController();
  const requestController = controller;
  const timeout = setTimeout(() => requestController.abort(), 30000);
  try {
    status('Analyzing camera image…');
    const canvas = document.createElement('canvas');
    const maxEdge = selectedMode === 'ocr' ? 1280 : 640;
    const scale = Math.min(1, maxEdge / Math.max(video.videoWidth, video.videoHeight));
    canvas.width = Math.round(video.videoWidth * scale); canvas.height = Math.round(video.videoHeight * scale);
    canvas.getContext('2d').drawImage(video, 0, 0, canvas.width, canvas.height);
    const blob = await new Promise(resolve => canvas.toBlob(resolve, 'image/jpeg', 0.8));
    if (version !== generation) return;
    if (!blob) throw new Error('Could not capture image.');
    const form = new FormData(); form.append('file', blob, 'frame.jpg');
    const response = await fetch(`/api/analyze/${selectedMode}`, {method: 'POST', body: form, signal: requestController.signal});
    const data = await response.json();
    if (version !== generation) return;
    if (!response.ok) throw new Error(data.detail || 'Analysis failed.');
    const text = data.speech || ({objects: 'No objects to announce.', ocr: 'No readable text found.', currency: 'No currency recognized.'})[selectedMode];
    $('result').textContent = text; status(`Ready. Analysis took ${((data.inference_ms || 0) / 1000).toFixed(1)} seconds.`); speak(text);
    if (mode === 'objects') timer = setTimeout(() => capture(version), 1000);
  } catch (error) {
    if (version === generation) status(error.name === 'AbortError' ? 'Analysis timed out. Select an action to retry.' : error.message);
  } finally { clearTimeout(timeout); busy = false; }
}

document.querySelectorAll('[data-command]').forEach(button => button.onclick = () => sendCommand(button.dataset.command, 'button'));
$('stop').onclick = () => sendCommand('stop', 'button');
$('capture').onclick = () => { cancelWork(); capture(); };
$('audio').onchange = () => { if ('speechSynthesis' in window) speechSynthesis.cancel(); };

const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
if (Recognition) {
  recognition = new Recognition(); recognition.lang = 'en-IN'; recognition.interimResults = false;
  recognition.onstart = () => { listening = true; $('voice').disabled = true; status('Listening… say explore, read text, identify money, or stop.'); };
  recognition.onend = () => { listening = false; $('voice').disabled = false; };
  recognition.onresult = event => {
    listening = false;
    sendCommand(event.results[0][0].transcript, 'speech');
  };
  recognition.onerror = event => status(`Voice input unavailable (${event.error}). Use the action buttons.`);
  $('voice').onclick = () => {
    if ('speechSynthesis' in window) speechSynthesis.cancel();
    try { recognition.start(); } catch { status('Voice input is already active.'); }
  };
} else {
  $('voice').disabled = true; $('voice').textContent = 'Voice unavailable in this browser';
}
window.addEventListener('pagehide', () => {
  cancelWork(); recognition?.abort(); stream?.getTracks().forEach(track => track.stop());
  if ('speechSynthesis' in window) speechSynthesis.cancel();
});
