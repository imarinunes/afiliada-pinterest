from dataclasses import dataclass
from datetime import datetime


@dataclass
class Product:
    item_id: str
    name: str
    price: float
    commission: float
    sales: int
    rating: float
    image_url: str
    product_url: str
    shop_name: str
    niche: str = ""
    affiliate_url: str = ""


@dataclass
class PinCopy:
    title: str
    description: str


@dataclass
class Pin:
    product: Product
    copy: PinCopy
    image_file: str
    board: str
    publish_at: datetime
