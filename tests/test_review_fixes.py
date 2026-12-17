"""Testes das correções da revisão final."""
import io
import json
from datetime import date

import pytest
from PIL import Image

from robo.config import load_config
from robo.copywriter import Copywriter, sanitize
from robo.models import PinCopy
from robo.pin_image import ImageUnavailable
from robo.run_weekly import run
from robo.shopee_export import guess_column_map
from tests.helpers import make_product
from tests.test_copywriter import FakeClient


def _png():
    b = io.BytesIO()
    Image.new("RGB", (50, 50)).save(b, "PNG")
    return b.getvalue()


class Src:
    def __init__(self, ps):
        self.ps = ps

    def offers(self, cfg):
        return self.ps

    def link(self, p):
        return p.affiliate_url


class Writer:
    def __init__(self):
        self.calls = 0

    def write(self, p, niche):
        self.calls += 1
        return PinCopy(p.name, "d\n\nlink de afiliada")


# 1. produtos pulados são repostos
def test_skipped_products_are_replaced(tmp_path):
    cfg = load_config("config.yaml")
    ps = [make_product(item_id=str(i), affiliate_url=f"https://s.shopee.com.br/{i}",
                       image_url="bad" if i < 6 else "ok") for i in range(50)]

    def fetch(url):
        if url == "bad":
            raise ImageUnavailable("x")
        return _png()
    w = Writer()
    s = run(cfg, Src(ps), w, date(2026, 12, 17), str(tmp_path / "site"), str(tmp_path / "h.json"), fetch)
    assert s.pins == 30
    assert w.calls == 30  # 2b. não gasta IA com produto sem imagem


# 2. pausa entre chamadas à IA
def test_copywriter_paces_calls():
    slept = []
    c = Copywriter(FakeClient(content=json.dumps({"title": "T", "description": "D"})), "m",
                   pause=6, sleep=slept.append)
    c.write(make_product(), "Cozinha")
    c.write(make_product(), "Cozinha")
    assert slept == [6]


# 3. desconto, frete e urgência inventados -> texto padrão
@pytest.mark.parametrize("desc", [
    "Agora com 50% OFF!", "Frete grátis para todo o Brasil", "Só R$ 10 hoje",
    "Corra, últimas peças", "Aproveite agora", "Oferta por tempo limitado", "Grande desconto",
])
def test_invented_claims_fall_back(desc):
    p = make_product(name="Organizador de gaveta")
    c = Copywriter(FakeClient(content=json.dumps({"title": "Organizador bonito", "description": desc})), "m",
                   pause=0).write(p, "Casa")
    assert c.title == "Organizador de gaveta"
    assert "boas avaliações" not in c.description


# 4. plano B exige preço e imagem
@pytest.mark.parametrize("headers", [
    ["Nome", "Taxa de comissão", "Link de oferta", "Link da imagem"],
    ["Nome", "Taxa de comissão", "Link de oferta", "Preço"],
])
def test_export_requires_price_and_image(headers):
    with pytest.raises(ValueError):
        guess_column_map(headers)


# 5. configuração impossível falha logo
@pytest.mark.parametrize("old,new", [
    ("post_hours: [9, 12, 15, 18, 21]", "post_hours: [9, 18]"),
    ("pins_per_week: 30", "pins_per_week: 40"),
    ("post_hours: [9, 12, 15, 18, 21]", "post_hours: [9, 12, 15, 18, 25]"),
])
def test_config_capacity_checked(tmp_path, old, new):
    p = tmp_path / "c.yaml"
    p.write_text(open("config.yaml", encoding="utf-8").read().replace(old, new), encoding="utf-8")
    with pytest.raises(ValueError):
        load_config(str(p))


# limites exatos mesmo sem espaço para quebrar
def test_cut_never_exceeds_limit():
    c = sanitize(PinCopy("x" * 150, "y" * 800))
    assert len(c.title) <= 100 and len(c.description) <= 500


# título só com palavras proibidas não fica vazio
def test_title_never_empty():
    p = make_product(name="Porta temperos")
    c = Copywriter(FakeClient(content=json.dumps({"title": "Só hoje! Corre!", "description": "ok"})), "m",
                   pause=0).write(p, "Cozinha")
    assert c.title == "Porta temperos"


def test_export_history_key_is_link_when_no_id(tmp_path):
    from robo.shopee_export import load_export
    f = tmp_path / "e.csv"
    f.write_text("Nome,Preço,Taxa de comissão,Link da imagem,Link de oferta\n"
                 "A,20,20%,https://img/a,https://s.shopee.com.br/AAA\n", encoding="utf-8")
    assert load_export(str(f))[0].item_id == "https://s.shopee.com.br/AAA"


def test_summary_few_products_message_uses_approved_pool():
    from robo.run_weekly import Summary, summary_markdown
    full = Summary(date(2026, 12, 21), 24, 6, 0, "u", approved=50)
    few = Summary(date(2026, 12, 21), 7, 0, 0, "u", approved=7)
    assert "Poucos produtos" not in summary_markdown(full, "x")
    assert "Poucos produtos" in summary_markdown(few, "x")
