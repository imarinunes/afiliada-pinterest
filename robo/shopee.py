"""Cliente da Shopee Affiliate Open API (Brasil).

Fonte: documentação oficial no painel de afiliados (affiliate.shopee.com.br/open_api,
"Open API Document" > Authentication e "Get Product Offer List" v2), consultada em 17/12/2026.
Assinatura: SHA256(AppId + Timestamp + Payload + Secret), hex minúsculo.
Limite oficial: 8000 chamadas por hora.
"""
import hashlib
import json
import time

import requests

from robo.models import Product

ENDPOINT = "https://open-api.affiliate.shopee.com.br/graphql"
SORT_COMMISSION_DESC = 5
RATE_LIMIT_CODE = 10030
AFFILIATE_PREFIXES = ("https://s.shopee.com.br/", "https://shope.ee/")

_OFFER_FIELDS = ("itemId productName priceMin commissionRate sales ratingStar "
                 "imageUrl productLink offerLink shopName")


class ShopeeError(Exception):
    pass


def is_affiliate_link(url: str) -> bool:
    return bool(url) and url.startswith(AFFILIATE_PREFIXES)


def _num(value, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


class ShopeeClient:
    def __init__(self, app_id: str, secret: str, endpoint: str = ENDPOINT, sleep=time.sleep):
        self.app_id, self.secret, self.endpoint, self._sleep = app_id, secret, endpoint, sleep

    def sign(self, payload: str, timestamp: int) -> str:
        factor = f"{self.app_id}{timestamp}{payload}{self.secret}"
        signature = hashlib.sha256(factor.encode("utf-8")).hexdigest()
        return f"SHA256 Credential={self.app_id}, Timestamp={timestamp}, Signature={signature}"

    def _call(self, query: str) -> dict:
        payload = json.dumps({"query": query}, ensure_ascii=False)
        for attempt in range(4):
            headers = {"Authorization": self.sign(payload, int(time.time())),
                       "Content-Type": "application/json"}
            r = requests.post(self.endpoint, data=payload.encode("utf-8"), headers=headers, timeout=30)
            r.raise_for_status()
            body = r.json()
            errors = body.get("errors")
            if not errors:
                return body["data"]
            code = (errors[0].get("extensions") or {}).get("code")
            if code == RATE_LIMIT_CODE and attempt < 3:
                self._sleep(2 ** attempt * 5)
                continue
            raise ShopeeError(f"{code}: {errors[0].get('message')}")
        raise ShopeeError("limite de chamadas excedido")

    def search_offers(self, keyword: str, pages: int = 2, limit: int = 50) -> list[Product]:
        products: list[Product] = []
        for page in range(1, pages + 1):
            query = (f'{{productOfferV2(keyword: {json.dumps(keyword, ensure_ascii=False)}, '
                     f'sortType: {SORT_COMMISSION_DESC}, page: {page}, limit: {limit})'
                     f'{{nodes{{{_OFFER_FIELDS}}} pageInfo{{hasNextPage}}}}}}')
            data = self._call(query)["productOfferV2"]
            for n in data["nodes"]:
                products.append(Product(
                    item_id=str(n["itemId"]), name=n.get("productName") or "",
                    price=_num(n.get("priceMin")), commission=_num(n.get("commissionRate")),
                    sales=int(n.get("sales") or 0), rating=_num(n.get("ratingStar")),
                    image_url=n.get("imageUrl") or "", product_url=n.get("productLink") or "",
                    shop_name=n.get("shopName") or "", affiliate_url=n.get("offerLink") or ""))
            if not data["pageInfo"]["hasNextPage"]:
                break
        return products

    def affiliate_link(self, product_url: str) -> str:
        query = (f'mutation{{generateShortLink(input:{{originUrl: {json.dumps(product_url)}, '
                 f'subIds: ["pinterest"]}}){{shortLink}}}}')
        return self._call(query)["generateShortLink"]["shortLink"]
