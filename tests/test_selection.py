import pytest

from robo.config import load_config
from robo.selection import passes_filters, select_products
from tests.helpers import make_product


@pytest.fixture
def cfg():
    return load_config("config.yaml")


def test_filters_accept_base(cfg):
    assert passes_filters(make_product(), cfg)


@pytest.mark.parametrize("change", [
    {"commission": 0.14}, {"sales": 999}, {"rating": 4.4},
    {"price": 14.99}, {"price": 150.01},
])
def test_filters_reject_each_rule(cfg, change):
    assert not passes_filters(make_product(**change), cfg)


def test_select_dedupes_same_item_in_two_niches(cfg):
    ps = [make_product(item_id="9", niche="Cozinha"), make_product(item_id="9", niche="Presentes")]
    assert [p.item_id for p in select_products(ps, cfg, set())] == ["9"]


def test_select_round_robin_niches(cfg):
    ps = []
    for n in cfg.niches:
        for i in range(5):
            ps.append(make_product(item_id=f"{n.name}-{i}", niche=n.name, sales=1000 + i))
    chosen = select_products(ps, cfg, set())
    assert len({p.niche for p in chosen[:4]}) == 4
    assert len(chosen) == 20


def test_select_respects_week_limit_and_exclude(cfg):
    ps = [make_product(item_id=str(i)) for i in range(50)]
    chosen = select_products(ps, cfg, {"0", "1"})
    assert len(chosen) == 30
    assert not {"0", "1"} & {p.item_id for p in chosen}


def test_select_returns_fewer_when_not_enough(cfg):
    ps = [make_product(item_id=str(i)) for i in range(7)]
    assert len(select_products(ps, cfg, set())) == 7


def test_select_orders_by_score_within_niche(cfg):
    low = make_product(item_id="low", commission=0.15, sales=2000)
    high = make_product(item_id="high", commission=0.30, sales=2000)
    assert select_products([low, high], cfg, set())[0].item_id == "high"
