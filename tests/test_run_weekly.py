import csv
import io
import json
from datetime import date

import pytest
from PIL import Image

from robo.config import load_config
from robo.models import PinCopy
from robo.pin_image import ImageUnavailable
from robo.run_weekly import ExportSource, next_monday, run
from tests.helpers import make_product

TODAY = date(2026, 12, 17)  # quinta


def _png():
    b = io.BytesIO()
    Image.new("RGB", (300, 300), (1, 2, 3)).save(b, "PNG")
    return b.getvalue()


class FakeSource:
    def __init__(self, products, error=None):
        self.products, self.error = products, error

    def offers(self, cfg):
        if self.error:
            raise self.error
        return self.products

    def link(self, p):
        return p.affiliate_url


class FakeWriter:
    def write(self, p, niche):
        return PinCopy(title=p.name, description="desc\n\nlink de afiliada")


@pytest.fixture
def cfg():
    return load_config("config.yaml")


def _products(n, **kw):
    return [make_product(item_id=str(i), affiliate_url=f"https://s.shopee.com.br/{i}", **kw) for i in range(n)]


def _run(cfg, tmp_path, source, fetch=lambda url: _png()):
    return run(cfg, source, FakeWriter(), TODAY, str(tmp_path / "site"), str(tmp_path / "posted.json"),
               image_fetcher=fetch)


def test_week_start_is_next_monday():
    assert next_monday(date(2026, 12, 17)) == date(2026, 12, 21)
    assert next_monday(date(2026, 12, 21)) == date(2026, 12, 28)


def test_run_happy_path(cfg, tmp_path):
    s = _run(cfg, tmp_path, FakeSource(_products(40)))
    assert s.pins == 30 and s.week_start == date(2026, 12, 21)
    week = tmp_path / "site" / "semana-2026-12-21"
    rows = list(csv.DictReader(open(week / "pins.csv", encoding="utf-8")))
    assert len(rows) == 30
    assert len(list(week.glob("*.png"))) == 30
    assert len(json.load(open(tmp_path / "posted.json"))) == 30
    assert s.csv_url.endswith("/semana-2026-12-21/pins.csv")


def test_run_skips_product_without_image(cfg, tmp_path):
    def fetch(url):
        if url == "bad":
            raise ImageUnavailable("404")
        return _png()
    ps = _products(3)
    ps[0].image_url = "bad"
    s = _run(cfg, tmp_path, FakeSource(ps), fetch)
    assert (s.pins, s.skipped_no_image) == (2, 1)


def test_run_drops_non_affiliate_link(cfg, tmp_path):
    ps = _products(3)
    ps[1].affiliate_url = "https://shopee.com.br/product/1/2"
    s = _run(cfg, tmp_path, FakeSource(ps))
    assert (s.pins, s.skipped_no_link) == (2, 1)
    assert "1" not in json.load(open(tmp_path / "posted.json"))


def test_run_source_error_leaves_history_untouched(cfg, tmp_path):
    (tmp_path / "posted.json").write_text('{"x": "2026-12-01"}')
    with pytest.raises(RuntimeError):
        _run(cfg, tmp_path, FakeSource([], error=RuntimeError("shopee fora")))
    assert json.load(open(tmp_path / "posted.json")) == {"x": "2026-12-01"}


def test_run_no_offers_raises(cfg, tmp_path):
    with pytest.raises(RuntimeError):
        _run(cfg, tmp_path, FakeSource([]))


def test_run_excludes_recently_posted(cfg, tmp_path):
    (tmp_path / "posted.json").write_text('{"0": "2026-12-10"}')
    s = _run(cfg, tmp_path, FakeSource(_products(2)))
    assert s.pins == 1


def test_export_source_fills_missing_quality_columns(cfg, tmp_path):
    f = tmp_path / "export.csv"
    f.write_text("Nome do item,Preço,Taxa de comissão,Link da imagem,Link de oferta\n"
                 "Organizador,39.90,20%,https://img/a.jpg,https://s.shopee.com.br/Z\n", encoding="utf-8")
    ps = ExportSource(str(f), cfg).offers(cfg)
    assert ps[0].sales == cfg.min_sales and ps[0].rating == cfg.min_rating
