"""Rotina semanal: ofertas -> seleção -> link -> texto -> imagem -> planilha do Pinterest."""
import os
import sys
from dataclasses import dataclass
from datetime import date, timedelta

from robo.config import Config, load_config
from robo.copywriter import Copywriter
from robo.history import load_history, recently_posted, save_history
from robo.models import Pin, Product
from robo.pin_image import ImageUnavailable, download_image, render_pin
from robo.pinterest_csv import schedule, write_csv
from robo.selection import select_products
from robo.shopee import ShopeeClient, ShopeeError, is_affiliate_link
from robo.shopee_export import load_export

GEMINI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/openai/"


@dataclass
class Summary:
    week_start: date
    pins: int
    skipped_no_image: int
    skipped_no_link: int
    csv_url: str
    approved: int = 0


def next_monday(today: date) -> date:
    return today + timedelta(days=7 - today.weekday())


class ApiSource:
    def __init__(self, client: ShopeeClient):
        self.client = client

    def offers(self, cfg: Config) -> list[Product]:
        products = []
        for niche in cfg.niches:
            for kw in niche.keywords:
                for p in self.client.search_offers(kw):
                    p.niche = niche.name
                    products.append(p)
        return products

    def link(self, p: Product) -> str:
        if is_affiliate_link(p.affiliate_url):
            return p.affiliate_url
        try:
            return self.client.affiliate_link(p.product_url)
        except (ShopeeError, OSError):
            return ""


class ExportSource:
    def __init__(self, path: str, cfg: Config):
        self.path, self.cfg = path, cfg

    def _niche_for(self, name: str) -> str:
        low = name.lower()
        for niche in self.cfg.niches:
            if any(w in low for kw in niche.keywords for w in kw.lower().split() if len(w) > 3):
                return niche.name
        return self.cfg.niches[-1].name

    def offers(self, cfg: Config) -> list[Product]:
        products = load_export(self.path)
        for p in products:
            p.niche = self._niche_for(p.name)
            # coluna ausente no arquivo -> não reprovar por falta de dado
            p.sales = p.sales or cfg.min_sales
            p.rating = p.rating or cfg.min_rating
        return products

    def link(self, p: Product) -> str:
        return p.affiliate_url


def run(cfg: Config, source, copywriter, today: date, out_dir: str, history_path: str,
        image_fetcher=download_image) -> Summary:
    history = load_history(history_path)
    offers = source.offers(cfg)  # erro aqui sobe sem tocar no histórico
    if not offers:
        raise RuntimeError("nenhuma oferta encontrada")
    # lista inteira em ordem de prioridade: quem for pulado é reposto pelo próximo
    ranked = select_products(offers, cfg, recently_posted(history, today, cfg.repeat_days), limit=len(offers))

    week_start = next_monday(today)
    week_dir = os.path.join(out_dir, f"semana-{week_start.isoformat()}")
    os.makedirs(week_dir, exist_ok=True)
    boards = {n.name: n.board for n in cfg.niches}

    ready: list[tuple[Product, object, str]] = []
    no_image = no_link = 0
    for p in ranked:
        if len(ready) >= cfg.pins_per_week:
            break
        p.affiliate_url = source.link(p)
        if not is_affiliate_link(p.affiliate_url):
            no_link += 1
            continue
        try:
            photo = image_fetcher(p.image_url)  # imagem antes da IA: não gasta cota à toa
        except ImageUnavailable:
            no_image += 1
            continue
        copy = copywriter.write(p, p.niche)
        image_file = os.path.join(week_dir, f"pin-{len(ready) + 1:02d}.png")
        try:
            render_pin(photo, copy.title, p.price, image_file)
        except ImageUnavailable:
            no_image += 1
            continue
        ready.append((p, copy, image_file))

    dates = schedule(len(ready), week_start, cfg.pins_per_day, cfg.post_hours)
    pins = [Pin(product=p, copy=c, image_file=f, board=boards.get(p.niche, cfg.niches[-1].board),
                publish_at=d) for (p, c, f), d in zip(ready, dates)]
    write_csv(pins, cfg.site_base_url, os.path.join(week_dir, "pins.csv"), site_dir=out_dir)

    for pin in pins:
        history[pin.product.item_id] = today
    save_history(history_path, history)
    return Summary(week_start, len(pins), no_image, no_link,
                   f"{cfg.site_base_url.rstrip('/')}/semana-{week_start.isoformat()}/pins.csv",
                   approved=len(ranked))


def summary_markdown(s: Summary, source_name: str) -> str:
    lines = [
        f"## Pins da semana de {s.week_start.strftime('%d/%m/%Y')}",
        "",
        f"**{s.pins} pins prontos** (fonte: {source_name}).",
        "",
        f"1. Baixe a planilha: {s.csv_url}",
        "2. No Pinterest: **Criar → Criar Pins em massa → Enviar arquivo .csv**.",
        "3. Pronto. O Pinterest publica sozinho ao longo da semana.",
    ]
    if s.skipped_no_image or s.skipped_no_link:
        lines += ["", f"Pulados: {s.skipped_no_image} sem imagem, {s.skipped_no_link} sem link de afiliada."]
    if s.approved < 30:
        lines += ["", "Poucos produtos passaram no filtro esta semana; não afrouxei as regras."]
    return "\n".join(lines) + "\n"


def _copywriter(cfg: Config) -> Copywriter:
    key = os.environ.get("GEMINI_API_KEY")
    client = None
    if key:
        from openai import OpenAI
        client = OpenAI(api_key=key, base_url=GEMINI_BASE_URL, timeout=30, max_retries=1)
    # sem chave: usa o texto padrão, sem pausas
    return Copywriter(client, cfg.ai_model, pause=6.0 if client else 0)


def main() -> int:
    cfg = load_config("config.yaml")
    if "SEU-USUARIO" in cfg.site_base_url:
        print("Troque SEU-USUARIO pelo seu usuário do GitHub em config.yaml (site_base_url).", file=sys.stderr)
        return 1
    if os.environ.get("SHOPEE_APP_ID"):
        source = ApiSource(ShopeeClient(os.environ["SHOPEE_APP_ID"], os.environ["SHOPEE_APP_SECRET"]))
        source_name = "Open API da Shopee"
    elif os.path.exists("data/export.csv"):
        source, source_name = ExportSource("data/export.csv", cfg), "lista exportada do painel"
    else:
        print("Sem SHOPEE_APP_ID e sem data/export.csv: nada para fazer.", file=sys.stderr)
        return 1
    try:
        s = run(cfg, source, _copywriter(cfg), date.today(), "site", "data/posted.json")
    except Exception as e:  # falha visível: a Action fica vermelha e o GitHub avisa por e-mail
        print(f"Falhou: {e}", file=sys.stderr)
        return 1
    with open("summary.md", "w", encoding="utf-8") as f:
        f.write(summary_markdown(s, source_name))
    print(f"{s.pins} pins gerados para a semana de {s.week_start}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
