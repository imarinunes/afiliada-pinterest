import io

import pytest
import responses
from PIL import Image

from robo.pin_image import ImageUnavailable, download_image, render_pin


def _png(w, h, color=(200, 30, 30)):
    buf = io.BytesIO()
    Image.new("RGB", (w, h), color).save(buf, "PNG")
    return buf.getvalue()


def test_render_pin_size(tmp_path):
    out = tmp_path / "pin.png"
    render_pin(_png(800, 800), "Organizador de gaveta com divisórias ajustáveis para cozinha", 39.9, str(out))
    img = Image.open(out)
    assert img.format == "PNG"
    assert img.size == (1000, 1500)


def test_render_pin_landscape_photo_not_distorted(tmp_path):
    out = tmp_path / "pin.png"
    render_pin(_png(1600, 400), "Produto", 19.9, str(out))
    img = Image.open(out).convert("RGB")
    # foto 4:1 cabe em 1000 de largura -> 250 de altura; acima e abaixo dela fica o fundo
    assert img.getpixel((500, 500)) == (200, 30, 30)
    assert img.getpixel((500, 300)) != (200, 30, 30)


def test_render_pin_rejects_bad_bytes(tmp_path):
    with pytest.raises(ImageUnavailable):
        render_pin(b"isso nao e imagem", "x", 10, str(tmp_path / "p.png"))


@responses.activate
def test_download_image_404_raises():
    responses.get("https://img.test/x.jpg", status=404)
    with pytest.raises(ImageUnavailable):
        download_image("https://img.test/x.jpg")


@responses.activate
def test_download_image_non_image_raises():
    responses.get("https://img.test/x.jpg", body="<html>", content_type="text/html")
    with pytest.raises(ImageUnavailable):
        download_image("https://img.test/x.jpg")
