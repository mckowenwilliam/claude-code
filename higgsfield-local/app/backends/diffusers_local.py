"""Fully-local generation via Hugging Face diffusers (Stable Diffusion).

Requires the optional GPU/ML dependencies (see requirements-ml.txt). The
model is downloaded once from the Hugging Face hub and cached locally;
after that everything runs offline on your device (CUDA, Apple Silicon
MPS, or CPU).
"""

import logging
import os
import threading

from PIL import Image

from .base import GenerationRequest, ImageBackend

log = logging.getLogger("soul.diffusers")

DEFAULT_MODEL = "stabilityai/sd-turbo"


class DiffusersBackend(ImageBackend):
    name = "diffusers"

    def __init__(self, model_id: str | None = None):
        self.model_id = model_id or os.environ.get("SOUL_MODEL", DEFAULT_MODEL)
        self.description = f"Local Stable Diffusion ({self.model_id})"
        self._lock = threading.Lock()
        self._txt2img = None
        self._img2img = None
        self._device = None

    def available(self) -> bool:
        try:
            import diffusers  # noqa: F401
            import torch  # noqa: F401
        except ImportError:
            return False
        return True

    def _pick_device(self):
        import torch

        if torch.cuda.is_available():
            return "cuda", torch.float16
        if getattr(torch.backends, "mps", None) and torch.backends.mps.is_available():
            return "mps", torch.float16
        return "cpu", torch.float32

    def _load(self):
        with self._lock:
            if self._txt2img is not None:
                return
            from diffusers import AutoPipelineForText2Image

            device, dtype = self._pick_device()
            log.info("loading %s on %s ...", self.model_id, device)
            pipe = AutoPipelineForText2Image.from_pretrained(
                self.model_id, torch_dtype=dtype, safety_checker=None
            )
            pipe = pipe.to(device)
            if device == "cpu":
                pipe.enable_attention_slicing()
            self._device = device
            self._txt2img = pipe
            log.info("model ready")

    def _load_img2img(self):
        self._load()
        with self._lock:
            if self._img2img is None:
                from diffusers import AutoPipelineForImage2Image

                self._img2img = AutoPipelineForImage2Image.from_pipe(self._txt2img)

    def _is_turbo(self) -> bool:
        return "turbo" in self.model_id.lower()

    def generate(self, request: GenerationRequest) -> Image.Image:
        import torch

        self._load()
        generator = torch.Generator(device="cpu").manual_seed(request.seed)

        steps = request.steps
        guidance = request.guidance
        if self._is_turbo():
            # Turbo/distilled models want very few steps and no CFG.
            steps = max(1, min(steps, 4))
            guidance = 0.0

        if request.init_image is not None:
            self._load_img2img()
            init = request.init_image.convert("RGB").resize(
                (request.width, request.height), Image.LANCZOS
            )
            result = self._img2img(
                prompt=request.prompt,
                negative_prompt=request.negative_prompt or None,
                image=init,
                strength=request.strength,
                num_inference_steps=steps,
                guidance_scale=guidance,
                generator=generator,
            )
        else:
            result = self._txt2img(
                prompt=request.prompt,
                negative_prompt=request.negative_prompt or None,
                width=request.width,
                height=request.height,
                num_inference_steps=steps,
                guidance_scale=guidance,
                generator=generator,
            )
        return result.images[0]
