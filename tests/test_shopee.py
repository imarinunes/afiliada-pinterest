import hashlib
import json

import pytest
import responses

from robo.shopee import ENDPOINT, ShopeeClient, ShopeeError, is_affiliate_link

FIX = json.load(open("tests/fixtures/product_offer_v2.json", encoding="utf-8"))


def test_sign_matches_official_example():
    # exemplo da documentação oficial (Open API Document > Authentication)
    payload = ('{"query":"{\\nbrandOffer{\\n    nodes{\\n        commissionRate\\n'
               '        offerName\\n    }\\n}\\n}"}')
    c = ShopeeClient("123456", "demo")
    assert c.sign(payload, 1577836800) == (
        "SHA256 Credential=123456, Timestamp=1577836800, "
        "Signature=dc88d72feea70c80c52c3399751a7d34966763f51a7f056aa070a5e9df645412")


@responses.activate
def test_search_offers_parses_fixture():
    responses.post(ENDPOINT, json=FIX)
    ps = ShopeeClient("1", "s", sleep=lambda s: None).search_offers("xícara", pages=1)
    assert [p.item_id for p in ps] == ["111", "222"]
    assert ps[0].commission == 0.33 and ps[0].price == 38.39 and ps[0].sales == 4000
    assert ps[0].affiliate_url == "https://s.shopee.com.br/AbC111"
    assert ps[1].rating == 0.0  # nota vazia vira 0 e é reprovada no filtro


@responses.activate
def test_request_is_signed_with_sent_body():
    responses.post(ENDPOINT, json=FIX)
    ShopeeClient("1", "s", sleep=lambda s: None).search_offers("x", pages=1)
    req = responses.calls[0].request
    auth = req.headers["Authorization"]
    ts = auth.split("Timestamp=")[1].split(",")[0]
    body = req.body.decode() if isinstance(req.body, bytes) else req.body
    expected = hashlib.sha256(f"1{ts}{body}s".encode()).hexdigest()
    assert auth.endswith(f"Signature={expected}")


@responses.activate
def test_affiliate_link_returns_short_link():
    responses.post(ENDPOINT, json={"data": {"generateShortLink": {"shortLink": "https://s.shopee.com.br/Q1"}}})
    assert ShopeeClient("1", "s").affiliate_link("https://shopee.com.br/product/9/1") == "https://s.shopee.com.br/Q1"


@pytest.mark.parametrize("url,ok", [
    ("https://shopee.com.br/product/1/2", False),
    ("https://s.shopee.com.br/AbC123", True),
    ("https://shope.ee/AbC123", True),
    ("", False),
])
def test_is_affiliate_link(url, ok):
    assert is_affiliate_link(url) is ok


@responses.activate
def test_error_response_raises():
    responses.post(ENDPOINT, json={"errors": [{"message": "Invalid Signature", "extensions": {"code": 10020}}]})
    with pytest.raises(ShopeeError):
        ShopeeClient("1", "s", sleep=lambda s: None).search_offers("x", pages=1)


@responses.activate
def test_rate_limit_retries_then_succeeds():
    responses.post(ENDPOINT, json={"errors": [{"message": "Rate limit", "extensions": {"code": 10030}}]})
    responses.post(ENDPOINT, json=FIX)
    ps = ShopeeClient("1", "s", sleep=lambda s: None).search_offers("x", pages=1)
    assert len(ps) == 2
