"""Backend interface for image generation engines."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Optional

from PIL import Image


@dataclass
class GenerationRequest:
    prompt: str
    negative_prompt: str = ""
    width: int = 1024
    height: int = 1024
    seed: int = 0
    steps: int = 30
    guidance: float = 7.0
    # Optional image-to-image reference and how strongly to depart from it.
    init_image: Optional[Image.Image] = None
    strength: float = 0.65
    extra: dict = field(default_factory=dict)


class ImageBackend(ABC):
    """A local image generation engine."""

    name: str = "base"
    description: str = ""

    @abstractmethod
    def generate(self, request: GenerationRequest) -> Image.Image:
        """Generate a single image. Called from a worker thread."""

    def available(self) -> bool:
        """Whether this backend can run in the current environment."""
        return True
