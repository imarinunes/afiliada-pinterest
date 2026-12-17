import pytest
from robo.config import load_config

BOARDS = {"Organização da Casa", "Cozinha Prática", "Beleza Barata", "Ideias de Presente"}


def test_load_config_defaults():
    cfg = load_config("config.yaml")
    assert cfg.min_commission == 0.15
    assert cfg.min_sales == 1000
    assert cfg.min_rating == 4.5
    assert (cfg.min_price, cfg.max_price) == (15, 150)
    assert cfg.repeat_days == 60
    assert cfg.pins_per_day == 5
    assert cfg.pins_per_week == 30
    assert len(cfg.niches) == 4
    assert {n.board for n in cfg.niches} == BOARDS
    assert all(len(n.keywords) >= 3 for n in cfg.niches)


def test_pins_per_day_capped(tmp_path):
    text = open("config.yaml", encoding="utf-8").read().replace("pins_per_day: 5", "pins_per_day: 25")
    p = tmp_path / "c.yaml"
    p.write_text(text, encoding="utf-8")
    with pytest.raises(ValueError):
        load_config(str(p))
