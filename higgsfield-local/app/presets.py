"""Style presets modeled on Higgsfield Soul's curated aesthetic library.

Each preset contributes prompt fragments (and a negative prompt) that are
merged with the user's prompt, plus two colors used to render its card in
the UI.
"""

PRESETS = [
    {
        "id": "none",
        "name": "No Style",
        "description": "Raw prompt, no styling applied.",
        "prompt": "",
        "negative": "",
        "colors": ["#3a3a42", "#17171b"],
    },
    {
        "id": "iphone",
        "name": "iPhone Photo",
        "description": "Casual smartphone realism with natural light.",
        "prompt": "candid iphone photo, natural lighting, slight motion blur, "
                  "realistic skin texture, everyday snapshot, shallow depth of field",
        "negative": "illustration, painting, cartoon, 3d render, studio lighting",
        "colors": ["#8fa8c8", "#2b3a4e"],
    },
    {
        "id": "tokyo-street",
        "name": "Tokyo Street Style",
        "description": "Neon-soaked street fashion in Tokyo at night.",
        "prompt": "tokyo street style photography, neon signs, night city bokeh, "
                  "street fashion editorial, reflective wet asphalt, cinematic color grade",
        "negative": "daylight, rural, plain background",
        "colors": ["#ff4fa0", "#131b3a"],
    },
    {
        "id": "y2k",
        "name": "Y2K",
        "description": "Glossy early-2000s aesthetic with flash and chrome.",
        "prompt": "y2k aesthetic, direct flash photography, glossy chrome accents, "
                  "low-rise fashion, digicam look, early 2000s magazine style",
        "negative": "modern minimalism, muted tones",
        "colors": ["#c9c9ff", "#5f2a8e"],
    },
    {
        "id": "fisheye",
        "name": "Fisheye",
        "description": "Ultra-wide fisheye lens distortion.",
        "prompt": "fisheye lens photo, ultra wide angle distortion, dynamic perspective, "
                  "skate culture photography, close-up foreground",
        "negative": "flat perspective, telephoto",
        "colors": ["#4fd7ff", "#0e3a46"],
    },
    {
        "id": "medieval",
        "name": "Medieval",
        "description": "Dark-age oil painting fantasy.",
        "prompt": "medieval period scene, oil painting texture, candlelit interior, "
                  "ornate armor and tapestry, renaissance chiaroscuro lighting",
        "negative": "modern clothing, cars, electricity, neon",
        "colors": ["#c8973f", "#2e1b0e"],
    },
    {
        "id": "flash-editorial",
        "name": "Flash Editorial",
        "description": "High-fashion direct flash magazine look.",
        "prompt": "flash editorial photography, direct on-camera flash, hard shadows, "
                  "high fashion magazine cover, bold styling, sharp details",
        "negative": "soft light, matte, low contrast",
        "colors": ["#f5f5f5", "#1a1a1a"],
    },
    {
        "id": "subtle-flash",
        "name": "Subtle Flash",
        "description": "Soft fill-flash with ambient warmth.",
        "prompt": "subtle fill flash photography, warm ambient light mix, film grain, "
                  "intimate candid mood, soft shadow falloff",
        "negative": "harsh shadows, overexposed",
        "colors": ["#ffd9a0", "#4a3626"],
    },
    {
        "id": "warm-ambient",
        "name": "Warm Ambient",
        "description": "Golden interior glow, cozy tones.",
        "prompt": "warm ambient lighting, golden interior glow, cozy atmosphere, "
                  "soft tungsten light, gentle color grade, lifestyle photography",
        "negative": "cold tones, blue light, clinical",
        "colors": ["#ffb45e", "#5e2f14"],
    },
    {
        "id": "theatrical",
        "name": "Theatrical Light",
        "description": "Dramatic stage spotlight and deep shadow.",
        "prompt": "theatrical stage lighting, single dramatic spotlight, deep black shadows, "
                  "volumetric haze, operatic mood, fine art photography",
        "negative": "flat lighting, daylight",
        "colors": ["#e8484f", "#12060a"],
    },
    {
        "id": "mystique-city",
        "name": "Mystique City",
        "description": "Moody foggy metropolis at blue hour.",
        "prompt": "moody city at blue hour, fog between skyscrapers, mysterious atmosphere, "
                  "cinematic teal shadows, rain-slick streets, noir undertone",
        "negative": "sunny, cheerful, saturated daylight",
        "colors": ["#5e7cff", "#0b0f24"],
    },
    {
        "id": "candy-pop",
        "name": "Candy Pop",
        "description": "Saturated pastel pop-art sweetness.",
        "prompt": "candy pop aesthetic, saturated pastel colors, glossy plastic textures, "
                  "playful studio set design, pop art photography, bubblegum palette",
        "negative": "dark, gritty, desaturated",
        "colors": ["#ff8ad4", "#7adfff"],
    },
    {
        "id": "siren",
        "name": "Siren",
        "description": "Sultry red-lit glamour with cinematic haze.",
        "prompt": "siren aesthetic, sultry red and crimson lighting, cinematic haze, "
                  "glamour portrait, silk and shadow, dramatic beauty lighting",
        "negative": "bright daylight, casual snapshot",
        "colors": ["#ff2e4d", "#26060d"],
    },
    {
        "id": "retro-bw",
        "name": "Retro B&W",
        "description": "Timeless black-and-white film photography.",
        "prompt": "black and white film photography, 35mm tri-x grain, timeless composition, "
                  "high contrast monochrome, classic documentary style",
        "negative": "color, digital sharpness",
        "colors": ["#e8e8e8", "#151515"],
    },
    {
        "id": "high-fashion",
        "name": "High Fashion",
        "description": "Vogue-grade studio editorial.",
        "prompt": "high fashion editorial, vogue magazine style, professional studio lighting, "
                  "designer couture, elegant pose, medium format camera quality",
        "negative": "casual clothing, amateur photo",
        "colors": ["#d9c8b8", "#241f1a"],
    },
    {
        "id": "golden-hour",
        "name": "Golden Hour",
        "description": "Sun-kissed warm backlight at dusk.",
        "prompt": "golden hour photography, warm sun backlight, lens flare, glowing rim light, "
                  "dreamy atmosphere, sunset color palette",
        "negative": "midday sun, overcast, flat light",
        "colors": ["#ffcc4f", "#8e3c14"],
    },
    {
        "id": "cinematic",
        "name": "Cinematic",
        "description": "Anamorphic movie-still color grade.",
        "prompt": "cinematic film still, anamorphic lens, teal and orange color grade, "
                  "2.39:1 composition feel, dramatic depth of field, movie production quality",
        "negative": "snapshot, flat colors",
        "colors": ["#ff9d4f", "#0d3038"],
    },
    {
        "id": "analog-film",
        "name": "Analog Film",
        "description": "Kodak Portra grain and halation.",
        "prompt": "analog film photography, kodak portra 400, natural grain, halation glow, "
                  "soft organic colors, light leaks, nostalgic mood",
        "negative": "digital, oversharpened, hdr",
        "colors": ["#c8b08e", "#3c4a3a"],
    },
    {
        "id": "neon-noir",
        "name": "Neon Noir",
        "description": "Cyberpunk noir with electric accents.",
        "prompt": "neon noir, cyberpunk city night, electric magenta and cyan rim lighting, "
                  "rain and reflections, blade runner atmosphere, moody silhouettes",
        "negative": "daylight, pastoral, warm cozy",
        "colors": ["#ff2ee6", "#0a1440"],
    },
    {
        "id": "vaporwave",
        "name": "Vaporwave",
        "description": "Retro-futurist pink/teal dreamscape.",
        "prompt": "vaporwave aesthetic, pink and teal gradient sky, retro futurism, "
                  "chrome statue, palm trees, 80s grid horizon, dreamlike surrealism",
        "negative": "realistic documentary, muted colors",
        "colors": ["#ff7edb", "#16c9c4"],
    },
    {
        "id": "studio-portrait",
        "name": "Studio Portrait",
        "description": "Clean seamless-backdrop portraiture.",
        "prompt": "professional studio portrait, seamless backdrop, softbox key light, "
                  "catchlights in eyes, sharp focus, commercial photography quality",
        "negative": "busy background, harsh shadows",
        "colors": ["#9aa4ad", "#23272b"],
    },
    {
        "id": "macro",
        "name": "Macro Detail",
        "description": "Extreme close-up with razor-thin focus.",
        "prompt": "macro photography, extreme close-up detail, razor thin depth of field, "
                  "intricate texture, focus stacking sharpness, studio macro lighting",
        "negative": "wide shot, landscape",
        "colors": ["#7dd87d", "#12301a"],
    },
]

PRESET_INDEX = {p["id"]: p for p in PRESETS}

# Fragments appended when the "Enhance prompt" toggle is on, similar in
# spirit to Soul's prompt enhancer but fully deterministic and local.
ENHANCE_FRAGMENTS = (
    "ultra-detailed, masterful composition, professional color grading, "
    "natural textures, coherent lighting, high dynamic range"
)

BASE_NEGATIVE = (
    "low quality, worst quality, blurry, deformed, extra limbs, extra fingers, "
    "watermark, text, signature, jpeg artifacts"
)


def build_prompt(user_prompt: str, preset_id: str, enhance: bool) -> tuple[str, str]:
    """Merge the user prompt with preset fragments; return (prompt, negative)."""
    preset = PRESET_INDEX.get(preset_id, PRESET_INDEX["none"])
    parts = [user_prompt.strip()]
    if preset["prompt"]:
        parts.append(preset["prompt"])
    if enhance:
        parts.append(ENHANCE_FRAGMENTS)
    negative_parts = [BASE_NEGATIVE]
    if preset["negative"]:
        negative_parts.append(preset["negative"])
    return ", ".join(p for p in parts if p), ", ".join(negative_parts)
