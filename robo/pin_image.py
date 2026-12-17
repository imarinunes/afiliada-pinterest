"""Imagem vertical do pin (1000x1500): foto do produto em cima, título e preço embaixo."""
import glob
import io
import textwrap

import requests
from PIL import Image, ImageDraw, ImageFont, UnidentifiedImageError

W, H = 1000, 1500
PHOTO_BOX = 1000
BG = (250, 246, 240)
INK = (40, 32, 28)
ACCENT = (238, 77, 45)  # laranja Shopee

_FONT_CANDIDATES = [
    *sorted(glob.glob("assets/fonts/*Bold*.ttf")),
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",   # Ubuntu (GitHub Actions)
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",       # macOS
]


class ImageUnavailable(Exception):
    pass


def _font(size: int):
    for path in _FONT_CANDIDATES:
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            continue
    return ImageFont.load_default(size)


def download_image(url: str) -> bytes:
    try:
        r = requests.get(url, timeout=20)
    except requests.RequestException as e:
        raise ImageUnavailable(str(e)) from e
    if r.status_code != 200 or not r.headers.get("content-type", "").startswith("image/"):
        raise ImageUnavailable(f"{url}: HTTP {r.status_code} {r.headers.get('content-type')}")
    return r.content


def _price(value: float) -> str:
    return "R$ " + f"{value:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def render_pin(product_image: bytes, title: str, price: float, out_path: str) -> None:
    try:
        photo = Image.open(io.BytesIO(product_image)).convert("RGB")
    except (UnidentifiedImageError, OSError) as e:
        raise ImageUnavailable(str(e)) from e

    canvas = Image.new("RGB", (W, H), BG)
    photo.thumbnail((PHOTO_BOX, PHOTO_BOX))
    canvas.paste(photo, ((W - photo.width) // 2, (PHOTO_BOX - photo.height) // 2))

    draw = ImageDraw.Draw(canvas)
    lines = textwrap.wrap(title, width=26)[:2]
    if len(textwrap.wrap(title, width=26)) > 2:
        lines[-1] = lines[-1].rstrip(" ,.") + "…"
    y = PHOTO_BOX + 60
    title_font = _font(56)
    for line in lines:
        draw.text((60, y), line, font=title_font, fill=INK)
        y += 72

    price_font = _font(64)
    label = _price(price)
    box = draw.textbbox((0, 0), label, font=price_font)
    pw, ph = box[2] - box[0] + 80, box[3] - box[1] + 50
    top = H - ph - 70
    draw.rounded_rectangle((60, top, 60 + pw, top + ph), radius=24, fill=ACCENT)
    draw.text((100, top + 25 - box[1]), label, font=price_font, fill=(255, 255, 255))

    canvas.save(out_path, "PNG", optimize=True)
