import csv
from collections import Counter
from datetime import date, datetime

import pytest

from robo.models import Pin, PinCopy
from robo.pinterest_csv import HEADER, schedule, write_csv
from tests.helpers import make_product

MON = date(2026, 12, 21)


def _pin(i=0, link="https://s.shopee.com.br/A"):
    return Pin(product=make_product(item_id=str(i), affiliate_url=link),
               copy=PinCopy("Título", "Descrição\n\nlink de afiliada"),
               image_file=f"site/semana/pin-{i}.png", board="Cozinha Prática",
               publish_at=datetime(2026, 12, 21, 9))


def test_schedule_30_pins_5_per_day():
    ds = schedule(30, MON, 5, [9, 12, 15, 18, 21])
    assert len(ds) == 30
    assert max(Counter(d.date() for d in ds).values()) <= 5
    assert all(MON <= d.date() <= date(2026, 12, 27) for d in ds)
    assert len(set(ds)) == 30


def test_schedule_spreads_few_pins_over_week():
    ds = schedule(7, MON, 5, [9, 12, 15, 18, 21])
    assert len({d.date() for d in ds}) == 7


def test_schedule_rejects_more_than_week_capacity():
    with pytest.raises(ValueError):
        schedule(36, MON, 5, [9, 12, 15, 18, 21])


def test_write_csv_header_exact(tmp_path):
    out = tmp_path / "pins.csv"
    write_csv([_pin()], "https://x.github.io/r", str(out))
    rows = list(csv.reader(open(out, encoding="utf-8")))
    assert rows[0] == HEADER
    row = dict(zip(HEADER, rows[1]))
    assert row["Media URL"] == "https://x.github.io/r/semana/pin-0.png"
    assert row["Link"] == "https://s.shopee.com.br/A"
    assert row["Publish date"] == "2026-12-21T09:00:00"
    assert row["Pinterest board"] == "Cozinha Prática"


def test_write_csv_rejects_over_200(tmp_path):
    with pytest.raises(ValueError):
        write_csv([_pin(i) for i in range(201)], "https://x", str(tmp_path / "p.csv"))


def test_write_csv_rejects_non_affiliate_link(tmp_path):
    with pytest.raises(ValueError):
        write_csv([_pin(link="https://shopee.com.br/product/1/2")], "https://x", str(tmp_path / "p.csv"))
