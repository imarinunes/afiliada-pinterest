"""Plano B: ler a lista exportada do painel de afiliados ("Obter Link em Massa").

Os nomes das colunas são reconhecidos por palavras-chave, porque o arquivo real
ainda não foi visto. Se reconhecer errado, ajuste COLUMN_RULES.
"""
import csv
import re

from robo.models import Product

# campo -> função que diz se um cabeçalho (minúsculo) corresponde ao campo; ordem importa
COLUMN_RULES = [
    ("affiliate_url", lambda h: "oferta" in h or "afiliad" in h or h in ("link", "short link")),
    ("product_url", lambda h: "produto" in h and "link" in h),
    ("image_url", lambda h: "imagem" in h or "image" in h),
    ("shop_name", lambda h: "loja" in h or "shop" in h),
    ("name", lambda h: "nome" in h or "name" in h),
    ("commission", lambda h: "comiss" in h),
    ("price", lambda h: "preço" in h or "preco" in h or "price" in h),
    ("sales", lambda h: "venda" in h or "sold" in h),
    ("rating", lambda h: "avalia" in h or "nota" in h or "rating" in h),
    ("item_id", lambda h: re.search(r"\bid\b", h) is not None),
]
REQUIRED = ("affiliate_url", "name", "commission", "price", "image_url")


def guess_column_map(headers: list[str]) -> dict[str, str]:
    mapping: dict[str, str] = {}
    for header in headers:
        h = header.strip().lower()
        for field, rule in COLUMN_RULES:
            if field not in mapping and rule(h):
                mapping[field] = header
                break
    missing = [f for f in REQUIRED if f not in mapping]
    if missing:
        names = {"affiliate_url": "link de afiliada", "name": "nome", "commission": "comissão",
                 "price": "preço", "image_url": "imagem"}
        raise ValueError("colunas não encontradas no arquivo: " + ", ".join(names[m] for m in missing))
    return mapping


def _number(raw: str) -> float:
    s = re.sub(r"[^\d,.\-]", "", raw or "")
    if "," in s and "." in s:
        s = s.replace(".", "").replace(",", ".")
    else:
        s = s.replace(",", ".")
    return float(s) if s not in ("", ".", "-") else 0.0


def parse_percent(raw: str) -> float:
    value = _number(raw)
    return value / 100 if ("%" in raw or value > 1) else value


def parse_sales(raw: str) -> int:
    s = (raw or "").lower().replace("+", "").strip()
    mult = 1_000_000 if "mi" in s and "mil" not in s else 1000 if "mil" in s or s.endswith("k") else 1
    return int(round(_number(s.replace(",", ".")) * mult))


def load_export(path: str, column_map: dict[str, str] | None = None) -> list[Product]:
    with open(path, encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        cmap = column_map or guess_column_map(reader.fieldnames or [])
        get = lambda row, field: (row.get(cmap.get(field, ""), "") or "").strip()
        products = []
        for row in reader:
            link = get(row, "affiliate_url")
            if not link:
                continue
            products.append(Product(
                item_id=get(row, "item_id") or get(row, "product_url") or link,
                name=get(row, "name"), price=_number(get(row, "price")),
                commission=parse_percent(get(row, "commission")),
                sales=parse_sales(get(row, "sales")), rating=_number(get(row, "rating")),
                image_url=get(row, "image_url"), product_url=get(row, "product_url"),
                shop_name=get(row, "shop_name"), affiliate_url=link))
        return products
