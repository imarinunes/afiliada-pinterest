"""Planilha CSV de "Criar Pins em massa" do Pinterest."""
import csv
import os
from datetime import date, datetime, time, timedelta

from robo.models import Pin
from robo.shopee import is_affiliate_link

HEADER = ["Title", "Media URL", "Pinterest board", "Thumbnail", "Description", "Link",
          "Publish date", "Keywords"]
MAX_ROWS = 200
SITE_DIR = "site"


def schedule(n: int, week_start: date, per_day: int, hours: list[int]) -> list[datetime]:
    """Espalha n pins de segunda a domingo: rodízio entre os dias, horários diferentes no mesmo dia."""
    per_day = min(per_day, len(hours))
    if n > 7 * per_day:
        raise ValueError(f"{n} pins não cabem em 7 dias com {per_day} por dia")
    return [datetime.combine(week_start + timedelta(days=i % 7), time(hours[i // 7]))
            for i in range(n)]


def _media_url(base: str, image_file: str, site_dir: str) -> str:
    rel = os.path.relpath(image_file, site_dir).replace(os.sep, "/")
    return base.rstrip("/") + "/" + rel


def write_csv(pins: list[Pin], media_base_url: str, path: str, site_dir: str = SITE_DIR) -> None:
    if len(pins) > MAX_ROWS:
        raise ValueError(f"o Pinterest aceita no máximo {MAX_ROWS} pins por planilha")
    for pin in pins:
        if not is_affiliate_link(pin.product.affiliate_url):
            raise ValueError(f"link sem código de afiliada: {pin.product.affiliate_url!r}")
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(HEADER)
        for pin in pins:
            w.writerow([pin.copy.title, _media_url(media_base_url, pin.image_file, site_dir), pin.board, "",
                        pin.copy.description, pin.product.affiliate_url,
                        pin.publish_at.strftime("%Y-%m-%dT%H:%M:%S"), ""])
