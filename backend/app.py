import logging
from time import perf_counter
from typing import Literal

import cv2
import numpy as np
from dotenv import load_dotenv
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from backend.service import ROOT, ModelBusy, ModelUnavailable, VisionService
from backend.commands import resolve_command

load_dotenv(ROOT / ".env")
app = FastAPI(title="EchoNav AI", version="0.1.0")
service = VisionService()
logger = logging.getLogger(__name__)
MAX_BYTES = 8 * 1024 * 1024
app.mount("/static", StaticFiles(directory=ROOT / "backend/static"), name="static")


class CommandRequest(BaseModel):
    command: str = Field(min_length=1, max_length=200)
    source: Literal["speech", "button"] = "button"


@app.get("/", include_in_schema=False)
def phone_app():
    return FileResponse(ROOT / "backend/static/index.html")


@app.post("/api/command")
def command(request: CommandRequest):
    action = resolve_command(request.command)
    if action is None:
        raise HTTPException(422, "Command not recognized. Say explore, read text, identify money, or stop.")
    messages = {"objects": "Explore mode selected.", "ocr": "Text reading selected.",
                "currency": "Currency mode selected.", "stop": "Stopped."}
    return {"action": action, "mode": None if action == "stop" else action,
            "source": request.source, "speech": messages[action]}


@app.get("/health")
def health():
    return {"status": "ok", "loaded_models": list(service.models)}


@app.post("/api/analyze/{mode}")
def analyze(mode: Literal["objects", "ocr", "currency"], file: UploadFile = File(...)):
    try:
        data = file.file.read(MAX_BYTES + 1)
    finally:
        file.file.close()
    if len(data) > MAX_BYTES:
        raise HTTPException(413, "Image must be no larger than 8 MB.")
    frame = cv2.imdecode(np.frombuffer(data, dtype=np.uint8), cv2.IMREAD_COLOR) if data else None
    if frame is None:
        raise HTTPException(400, "Upload a valid JPEG or PNG image.")
    if frame.shape[0] * frame.shape[1] > 16_000_000:
        raise HTTPException(413, "Image must contain no more than 16 million pixels.")
    try:
        start = perf_counter()
        result = service.analyze(frame, mode)
        return {"mode": mode, **result, "inference_ms": round((perf_counter() - start) * 1000)}
    except ModelBusy as exc:
        raise HTTPException(429, str(exc), headers={"Retry-After": "1"}) from exc
    except ModelUnavailable as exc:
        raise HTTPException(503, str(exc)) from exc
    except Exception as exc:
        logger.exception("Inference failed for %s", mode)
        raise HTTPException(503, "Model inference failed. Check backend logs and model dependencies.") from exc
