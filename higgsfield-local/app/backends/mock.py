"""Dependency-free preview backend.

Renders deterministic procedural art (gradient + orbs + grain) from the
prompt and seed. It exists so the whole app — UI, presets, queue, gallery,
history — works instantly on any machine before you install a real model
backend. Swap to diffusers or A1111 for actual AI images.
"""

import hashlib
import random

from PIL import Image, ImageDraw, ImageFilter

from .base import GenerationRequest, ImageBackend


def _hex_to_rgb(value: str) -> tuple[int, int, int]:
    value = value.lstrip("#")
    return tuple(int(value[i : i + 2], 16) for i in (0, 2, 4))  # type: ignore[return-value]


def _lerp(a: tuple, b: tuple, t: float) -> tuple[int, int, int]:
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))  # type: ignore[return-value]


class MockBackend(ImageBackend):
    name = "mock"
    description = "Procedural preview renderer (no ML model installed)"

    def generate(self, request: GenerationRequest) -> Image.Image:
        digest = hashlib.sha256(
            f"{request.prompt}|{request.seed}".encode()
        ).digest()
        rng = random.Random(digest)

        colors = request.extra.get("colors") or ["#6c5ce7", "#0b0b10"]
        top = _hex_to_rgb(colors[0])
        bottom = _hex_to_rgb(colors[1])

        w, h = request.width, request.height
        image = Image.new("RGB", (w, h))
        # Vertical gradient between the preset's two colors.
        for y in range(h):
            row_color = _lerp(top, bottom, y / max(1, h - 1))
            ImageDraw.Draw(image).line([(0, y), (w, y)], fill=row_color)

        # Soft translucent orbs arranged by the seeded RNG.
        overlay = Image.new("RGB", (w, h), (0, 0, 0))
        draw = ImageDraw.Draw(overlay)
        for _ in range(rng.randint(5, 9)):
            radius = rng.randint(min(w, h) // 8, min(w, h) // 3)
            cx, cy = rng.randint(0, w), rng.randint(0, h)
            tint = _lerp(top, bottom, rng.random())
            tint = tuple(min(255, c + rng.randint(20, 90)) for c in tint)
            draw.ellipse(
                (cx - radius, cy - radius, cx + radius, cy + radius), fill=tint
            )
        overlay = overlay.filter(ImageFilter.GaussianBlur(min(w, h) / 14))
        image = Image.blend(image, overlay, 0.45)

        # Fine grain for texture.
        noise = Image.effect_noise((w, h), 18).convert("L")
        image = Image.composite(
            image.point(lambda p: min(255, p + 14)), image, noise.point(lambda p: p // 6)
        )
        return image
