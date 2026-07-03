"""Soul Local — a Higgsfield-style AI image studio that runs on your device.

FastAPI server exposing a small JSON API plus the static single-page UI.
Generation runs on a single worker thread (GPU/CPU pipelines are not
concurrency-safe); the frontend polls job status.
"""

import base64
import io
import json
import logging
import random
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from PIL import Image
from pydantic import BaseModel, Field

from .backends import GenerationRequest, get_backend
from .presets import PRESET_INDEX, PRESETS, build_prompt

logging.basicConfig(level=logging.INFO, format="%(name)s: %(message)s")
log = logging.getLogger("soul")

ROOT = Path(__file__).resolve().parent
OUTPUTS = ROOT.parent / "outputs"
OUTPUTS.mkdir(exist_ok=True)
HISTORY_FILE = OUTPUTS / "history.json"

# Aspect ratios offered in the UI, mapped to SD-friendly dimensions
# (multiples of 64). Matches Soul's feed/story/widescreen options.
ASPECT_RATIOS = {
    "1:1": (1024, 1024),
    "4:5": (896, 1120),
    "3:2": (1216, 832),
    "2:3": (832, 1216),
    "16:9": (1344, 768),
    "9:16": (768, 1344),
}

# Quality level -> (resolution scale, inference steps, guidance).
QUALITY = {
    "fast": (0.5, 12, 5.0),
    "standard": (0.75, 24, 7.0),
    "high": (1.0, 36, 7.5),
}

app = FastAPI(title="Soul Local")
backend = get_backend()
executor = ThreadPoolExecutor(max_workers=1)

jobs: dict[str, dict] = {}
jobs_lock = threading.Lock()
history_lock = threading.Lock()


class GenerateBody(BaseModel):
    prompt: str = Field(min_length=1, max_length=2000)
    preset: str = "none"
    aspect_ratio: str = "1:1"
    quality: str = "standard"
    batch: int = Field(default=2, ge=1, le=4)
    seed: Optional[int] = Field(default=None, ge=0, le=2**31 - 1)
    enhance: bool = True
    reference_image: Optional[str] = None  # base64 data URL for img2img
    strength: float = Field(default=0.65, ge=0.05, le=1.0)


def _round64(value: float) -> int:
    return max(256, int(round(value / 64)) * 64)


def _load_history() -> list[dict]:
    if HISTORY_FILE.exists():
        try:
            return json.loads(HISTORY_FILE.read_text())
        except json.JSONDecodeError:
            log.warning("history.json is corrupt; starting fresh")
    return []


def _append_history(entry: dict) -> None:
    with history_lock:
        history = _load_history()
        history.insert(0, entry)
        HISTORY_FILE.write_text(json.dumps(history[:200], indent=2))


def _decode_reference(data_url: str) -> Image.Image:
    try:
        raw = base64.b64decode(data_url.split(",", 1)[-1])
        return Image.open(io.BytesIO(raw)).convert("RGB")
    except Exception as exc:
        raise HTTPException(400, f"invalid reference image: {exc}") from exc


def _run_job(job_id: str, body: GenerateBody, init_image: Optional[Image.Image]):
    with jobs_lock:
        job = jobs[job_id]
        job["status"] = "running"
        job["started_at"] = time.time()

    prompt, negative = build_prompt(body.prompt, body.preset, body.enhance)
    base_w, base_h = ASPECT_RATIOS[body.aspect_ratio]
    scale, steps, guidance = QUALITY[body.quality]
    width, height = _round64(base_w * scale), _round64(base_h * scale)
    base_seed = body.seed if body.seed is not None else random.randrange(2**31)
    preset = PRESET_INDEX.get(body.preset, PRESET_INDEX["none"])

    images = []
    try:
        for i in range(body.batch):
            request = GenerationRequest(
                prompt=prompt,
                negative_prompt=negative,
                width=width,
                height=height,
                seed=base_seed + i,
                steps=steps,
                guidance=guidance,
                init_image=init_image,
                strength=body.strength,
                extra={"colors": preset["colors"]},
            )
            image = backend.generate(request)
            filename = f"{int(time.time())}_{job_id[:8]}_{i}.png"
            image.save(OUTPUTS / filename)
            images.append(
                {"url": f"/outputs/{filename}", "seed": base_seed + i}
            )
            with jobs_lock:
                jobs[job_id]["images"] = list(images)
                jobs[job_id]["progress"] = (i + 1) / body.batch
    except Exception as exc:
        log.exception("job %s failed", job_id)
        with jobs_lock:
            jobs[job_id].update(status="error", error=str(exc))
        return

    entry = {
        "id": job_id,
        "prompt": body.prompt,
        "full_prompt": prompt,
        "preset": body.preset,
        "preset_name": preset["name"],
        "aspect_ratio": body.aspect_ratio,
        "quality": body.quality,
        "seed": base_seed,
        "enhance": body.enhance,
        "backend": backend.name,
        "created_at": time.time(),
        "images": images,
    }
    _append_history(entry)
    with jobs_lock:
        jobs[job_id].update(status="done", images=images, entry=entry)


@app.get("/api/info")
def info():
    return {
        "backend": backend.name,
        "backend_description": backend.description,
        "aspect_ratios": list(ASPECT_RATIOS),
        "qualities": list(QUALITY),
    }


@app.get("/api/presets")
def presets():
    return PRESETS


@app.get("/api/history")
def history():
    return _load_history()


@app.post("/api/generate")
def generate(body: GenerateBody):
    if body.aspect_ratio not in ASPECT_RATIOS:
        raise HTTPException(400, f"unknown aspect ratio {body.aspect_ratio!r}")
    if body.quality not in QUALITY:
        raise HTTPException(400, f"unknown quality {body.quality!r}")
    if body.preset not in PRESET_INDEX:
        raise HTTPException(400, f"unknown preset {body.preset!r}")

    init_image = (
        _decode_reference(body.reference_image) if body.reference_image else None
    )
    job_id = uuid.uuid4().hex
    with jobs_lock:
        jobs[job_id] = {
            "id": job_id,
            "status": "queued",
            "images": [],
            "progress": 0.0,
            "created_at": time.time(),
        }
    executor.submit(_run_job, job_id, body, init_image)
    return {"job_id": job_id}


@app.get("/api/jobs/{job_id}")
def job_status(job_id: str):
    with jobs_lock:
        job = jobs.get(job_id)
        if job is None:
            raise HTTPException(404, "unknown job")
        return {k: v for k, v in job.items() if k != "entry"} | {
            "entry": job.get("entry")
        }


app.mount("/outputs", StaticFiles(directory=OUTPUTS), name="outputs")


@app.get("/")
def index():
    return FileResponse(ROOT / "static" / "index.html")


app.mount("/static", StaticFiles(directory=ROOT / "static"), name="static")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8501)
