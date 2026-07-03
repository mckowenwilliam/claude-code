"""Backend that delegates to a running AUTOMATIC1111 / SD.Next WebUI.

If you already run Stable Diffusion WebUI locally (default port 7860),
this backend uses its HTTP API instead of loading a model in-process.
Start the WebUI with the --api flag.
"""

import base64
import io
import os

import requests
from PIL import Image

from .base import GenerationRequest, ImageBackend

DEFAULT_URL = "http://127.0.0.1:7860"


class A1111Backend(ImageBackend):
    name = "a1111"

    def __init__(self, url: str | None = None):
        self.url = (url or os.environ.get("SOUL_A1111_URL", DEFAULT_URL)).rstrip("/")
        self.description = f"Stable Diffusion WebUI at {self.url}"

    def available(self) -> bool:
        try:
            resp = requests.get(f"{self.url}/sdapi/v1/options", timeout=2)
            return resp.ok
        except requests.RequestException:
            return False

    @staticmethod
    def _encode(image: Image.Image) -> str:
        buf = io.BytesIO()
        image.save(buf, format="PNG")
        return base64.b64encode(buf.getvalue()).decode()

    def generate(self, request: GenerationRequest) -> Image.Image:
        payload = {
            "prompt": request.prompt,
            "negative_prompt": request.negative_prompt,
            "width": request.width,
            "height": request.height,
            "seed": request.seed,
            "steps": request.steps,
            "cfg_scale": request.guidance,
            "batch_size": 1,
        }
        if request.init_image is not None:
            payload["init_images"] = [self._encode(request.init_image.convert("RGB"))]
            payload["denoising_strength"] = request.strength
            endpoint = f"{self.url}/sdapi/v1/img2img"
        else:
            endpoint = f"{self.url}/sdapi/v1/txt2img"

        resp = requests.post(endpoint, json=payload, timeout=600)
        resp.raise_for_status()
        data = resp.json()
        if not data.get("images"):
            raise RuntimeError("WebUI returned no images")
        raw = base64.b64decode(data["images"][0].split(",", 1)[-1])
        return Image.open(io.BytesIO(raw)).convert("RGB")
