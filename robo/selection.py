import math

from robo.config import Config
from robo.models import Product


def passes_filters(p: Product, cfg: Config) -> bool:
    return (p.commission >= cfg.min_commission
            and p.sales >= cfg.min_sales
            and p.rating >= cfg.min_rating
            and cfg.min_price <= p.price <= cfg.max_price)


def score(p: Product) -> float:
    return p.commission * math.log10(p.sales + 1)


def select_products(products: list[Product], cfg: Config, exclude: set[str]) -> list[Product]:
    seen: set[str] = set()
    by_niche: dict[str, list[Product]] = {}
    for p in products:
        if p.item_id in seen or p.item_id in exclude or not passes_filters(p, cfg):
            continue
        seen.add(p.item_id)
        by_niche.setdefault(p.niche, []).append(p)
    queues = [sorted(ps, key=score, reverse=True) for ps in by_niche.values()]
    chosen: list[Product] = []
    while len(chosen) < cfg.pins_per_week and any(queues):
        for q in queues:
            if q and len(chosen) < cfg.pins_per_week:
                chosen.append(q.pop(0))
    return chosen
