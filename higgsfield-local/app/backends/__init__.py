"""Backend auto-detection.

Order of preference (override with SOUL_BACKEND=diffusers|a1111|mock):
1. diffusers  — in-process Stable Diffusion, fully local.
2. a1111      — a running AUTOMATIC1111 / SD.Next WebUI on this machine.
3. mock       — procedural preview renderer, zero ML dependencies.
"""

import logging
import os

from .a1111 import A1111Backend
from .base import GenerationRequest, ImageBackend
from .diffusers_local import DiffusersBackend
from .mock import MockBackend

log = logging.getLogger("soul.backends")

__all__ = ["GenerationRequest", "ImageBackend", "get_backend"]


def get_backend() -> ImageBackend:
    forced = os.environ.get("SOUL_BACKEND", "auto").lower()
    candidates: list[ImageBackend]
    if forced == "diffusers":
        candidates = [DiffusersBackend()]
    elif forced == "a1111":
        candidates = [A1111Backend()]
    elif forced == "mock":
        candidates = [MockBackend()]
    else:
        candidates = [DiffusersBackend(), A1111Backend(), MockBackend()]

    for backend in candidates:
        if backend.available():
            log.info("using backend: %s (%s)", backend.name, backend.description)
            return backend
    raise RuntimeError(f"backend '{forced}' is not available in this environment")
