# Soul Local — a Higgsfield-style AI image studio for your device

A self-hosted clone of [Higgsfield](https://higgsfield.ai)'s **Soul** image
creation tool. Everything runs locally: the web UI, the generation queue,
your image history, and (with the optional ML dependencies) the Stable
Diffusion model itself. No account, no credits, no cloud.

![Feature parity with Higgsfield Soul](#features)

## Features

Modeled on Higgsfield Soul's workflow:

- **Text-to-image** with a large library of **curated style presets** —
  iPhone Photo, Tokyo Street Style, Y2K, Fisheye, Medieval, Flash Editorial,
  Subtle Flash, Warm Ambient, Theatrical Light, Mystique City, Candy Pop,
  Siren, Retro B&W, High Fashion, Golden Hour, Cinematic, Analog Film,
  Neon Noir, Vaporwave, Studio Portrait, Macro — one click sets the whole
  aesthetic, no prompt engineering needed.
- **Image reference (image-to-image)** — drop in a photo and control how far
  the model departs from it with a creativity slider.
- **Aspect ratios**: 1:1, 4:5, 3:2, 2:3, 16:9, 9:16.
- **Quality levels** (fast / standard / high) trading speed for detail.
- **Batch generation** — 1 to 4 images per prompt so you can pick the best.
- **Enhance prompt** toggle — deterministic local prompt enrichment
  (Higgsfield's version calls an LLM; this one is offline and predictable).
- **Seed control** — lock a seed to keep the same subject across different
  style presets (a lightweight stand-in for Soul ID character consistency).
- **Gallery + persistent history** with one-click "Reuse" of any past
  generation's prompt, preset, and seed.

## Quick start

```bash
cd higgsfield-local
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python -m app.main
```

Open **http://127.0.0.1:8501**. Out of the box the app runs with a
*procedural preview backend* (no ML downloads) so you can explore the whole
UI immediately. To generate real AI images, pick one of the two engines
below — the server auto-detects them at startup.

### Engine A: in-process Stable Diffusion (recommended)

```bash
pip install -r requirements-ml.txt
python -m app.main
```

The first generation downloads the model from Hugging Face and caches it;
afterwards it runs fully offline. The default model is
[`stabilityai/sd-turbo`](https://huggingface.co/stabilityai/sd-turbo), which
is fast even on CPU-only machines. Pick a different model with:

```bash
SOUL_MODEL=stabilityai/stable-diffusion-xl-base-1.0 python -m app.main   # best quality, needs a GPU
SOUL_MODEL=stabilityai/sdxl-turbo python -m app.main                      # fast + good, GPU recommended
SOUL_MODEL=runwayml/stable-diffusion-v1-5 python -m app.main              # classic, light
```

CUDA (NVIDIA), MPS (Apple Silicon), and CPU are detected automatically.

### Engine B: existing AUTOMATIC1111 / SD.Next WebUI

Already running Stable Diffusion WebUI? Start it with `--api` and Soul Local
will use it automatically (default `http://127.0.0.1:7860`, override with
`SOUL_A1111_URL`).

### Forcing a backend

```bash
SOUL_BACKEND=diffusers python -m app.main   # or a1111, mock, auto (default)
```

## How it maps to Higgsfield

| Higgsfield Soul            | Soul Local                                          |
| -------------------------- | --------------------------------------------------- |
| Soul 2.0 model (cloud)     | Any local Stable Diffusion checkpoint               |
| 50+ curated presets        | 21 preset styles as prompt/negative templates       |
| Enhance prompt (LLM)       | Deterministic local prompt enrichment               |
| Soul ID character training | Seed locking + image reference (img2img)            |
| Image reference            | Image reference with creativity/strength slider     |
| Credits & queue            | Your own hardware, unlimited, local job queue       |

## Project layout

```
higgsfield-local/
├── app/
│   ├── main.py              # FastAPI server, job queue, history
│   ├── presets.py           # style preset library + prompt builder
│   ├── backends/
│   │   ├── diffusers_local.py  # in-process Stable Diffusion
│   │   ├── a1111.py            # AUTOMATIC1111 WebUI API client
│   │   └── mock.py             # zero-dependency preview renderer
│   └── static/              # single-page UI (no build step)
├── outputs/                 # generated images + history.json (gitignored)
├── requirements.txt         # core deps
└── requirements-ml.txt      # optional Stable Diffusion deps
```

## API

- `GET  /api/info` — active engine, aspect ratios, quality levels
- `GET  /api/presets` — style preset library
- `POST /api/generate` — start a job `{prompt, preset, aspect_ratio, quality, batch, seed, enhance, reference_image, strength}`
- `GET  /api/jobs/{id}` — poll job status/progress/images
- `GET  /api/history` — past generations (persisted to `outputs/history.json`)
