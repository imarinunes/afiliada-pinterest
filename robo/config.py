from dataclasses import dataclass

import yaml

MAX_PINS_PER_DAY = 10


@dataclass
class Niche:
    name: str
    board: str
    keywords: list[str]


@dataclass
class Config:
    niches: list[Niche]
    min_commission: float
    min_sales: int
    min_rating: float
    min_price: float
    max_price: float
    repeat_days: int
    pins_per_day: int
    pins_per_week: int
    post_hours: list[int]
    ai_model: str
    site_base_url: str


def load_config(path: str) -> Config:
    with open(path, encoding="utf-8") as f:
        raw = yaml.safe_load(f)
    niches = [Niche(**n) for n in raw.pop("niches")]
    cfg = Config(niches=niches, **raw)
    if not 1 <= cfg.pins_per_day <= MAX_PINS_PER_DAY:
        raise ValueError(f"pins_per_day precisa ficar entre 1 e {MAX_PINS_PER_DAY}")
    if not cfg.post_hours:
        raise ValueError("post_hours não pode ficar vazio")
    return cfg
