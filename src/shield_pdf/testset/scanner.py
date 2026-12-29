"""Turns a clean page into a picture that looks scanned: tilt, blur, shadow, noise,
stamps, folds and low quality. Word positions are moved along with the picture."""

import io
import math
import random
from dataclasses import replace

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from shield_pdf.testset.page import Page, TrueWord, load_font

QUALITIES = ("good", "average", "poor")

# tilt (degrees), scale, blur (pixels), noise, shadow, JPEG quality, stamps
_SETTINGS = {
    "good": (0.35, 1.0, 0.5, 4, 0.05, 82, 0.35),
    "average": (0.8, 0.8, 0.8, 9, 0.18, 60, 0.6),
    "poor": (1.4, 0.7, 0.9, 11, 0.35, 40, 0.8),
}


def scan(page: Page, quality: str, rng: random.Random) -> tuple[bytes, list[TrueWord]]:
    """The scanned picture as JPEG, and the words with positions from 0 to 1."""
    tilt, scale, blur, noise, shadow, jpeg, stamps = _SETTINGS[quality]
    image = page.image.copy()
    if rng.random() < stamps:
        _stamp(image, rng)
    if rng.random() < 0.8:
        _scribble(image, page, rng)
    if rng.random() < 0.3:
        _fold(image, rng)

    angle = rng.uniform(-tilt, tilt)
    image = image.rotate(angle, Image.Resampling.BICUBIC, fillcolor="white")
    words = [replace(w, box=_turn(w.box, angle, image.size)) for w in page.words]

    size = (round(image.width * scale), round(image.height * scale))
    image = image.resize(size, Image.Resampling.LANCZOS)
    image = image.filter(ImageFilter.GaussianBlur(blur * rng.uniform(0.7, 1.2)))
    pixels = np.asarray(image, dtype=np.float32)
    dice = np.random.default_rng(rng.getrandbits(32))
    pixels = pixels * _shade(size, shadow, rng)[..., None]
    pixels = pixels + dice.normal(0, noise, pixels.shape[:2])[..., None]
    if quality == "poor":
        specks = dice.random(pixels.shape[:2]) < 0.0006
        pixels[specks] = 60
    image = Image.fromarray(np.clip(pixels, 0, 255).astype(np.uint8))
    if rng.random() < 0.6:
        image = image.convert("L")
    out = io.BytesIO()
    image.save(out, "JPEG", quality=jpeg + rng.randint(-5, 5))
    return out.getvalue(), words


def _turn(box, angle: float, size) -> tuple[float, float, float, float]:
    """Where a box ends up after the page is turned, as shares of the page."""
    a, (width, height) = math.radians(angle), size
    middle_x, middle_y = width / 2, height / 2
    xs, ys = [], []
    for x in (box[0], box[2]):
        for y in (box[1], box[3]):
            dx, dy = x - middle_x, y - middle_y
            xs.append(middle_x + dx * math.cos(a) + dy * math.sin(a))
            ys.append(middle_y - dx * math.sin(a) + dy * math.cos(a))
    return min(xs) / width, min(ys) / height, max(xs) / width, max(ys) / height


def _shade(size, strength: float, rng: random.Random) -> np.ndarray:
    width, height = size
    across = np.linspace(rng.uniform(-1, 1), rng.uniform(-1, 1), width)
    down = np.linspace(rng.uniform(-1, 1), rng.uniform(-1, 1), height)
    slope = (across[None, :] + down[:, None]) / 4 + 0.5
    return (1 - strength * np.clip(slope, 0, 1)).astype(np.float32)


def _stamp(image: Image.Image, rng: random.Random) -> None:
    """A round office stamp. It may land on top of text, as real ones do."""
    side = rng.randint(210, 290)
    stamp = Image.new("RGBA", (side, side), (0, 0, 0, 0))
    draw = ImageDraw.Draw(stamp)
    color = rng.choice([(40, 60, 160), (150, 40, 60), (70, 50, 130)])
    ink = (*color, rng.randint(120, 200))
    draw.ellipse([5, 5, side - 5, side - 5], outline=ink, width=6)
    draw.ellipse([28, 28, side - 28, side - 28], outline=ink, width=3)
    font = load_font("sans", 24, True)
    lines = [rng.choice(["RECEIVED", "VERIFIED", "OFFICE", "COPY"]), "SPECIMEN"]
    for at, text in enumerate(lines):
        draw.text((side / 2, side / 2 - 18 + 36 * at), text, ink, font, anchor="mm")
    stamp = stamp.rotate(rng.uniform(-35, 35), Image.Resampling.BICUBIC)
    place = (
        rng.randint(150, image.width - side - 100),
        rng.randint(300, image.height - side - 400),
    )
    image.paste(stamp, place, stamp)


def _scribble(image: Image.Image, page: Page, rng: random.Random) -> None:
    """A wavy line where a signature would be. It is nobody's signature."""
    lowest = max(w.box[3] for w in page.words if w.box[3] < image.height - 150)
    x, y = rng.randint(200, 1000), lowest - rng.randint(40, 110)
    points = []
    for step in range(60):
        points.append(
            (
                x + step * 5 + rng.uniform(-5, 5),
                y + 26 * math.sin(step / 2.3) * math.cos(step / 9) + rng.uniform(-5, 5),
            )
        )
    ImageDraw.Draw(image).line(points, fill=(30, 40, 110), width=4, joint="curve")


def _fold(image: Image.Image, rng: random.Random) -> None:
    y = rng.randint(400, image.height - 400)
    ImageDraw.Draw(image).line(
        [(0, y), (image.width, y + rng.randint(-15, 15))], fill=(205, 205, 205), width=5
    )
