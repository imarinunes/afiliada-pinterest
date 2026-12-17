"""Texto dos pins: IA (Gemini via formato OpenAI) + regras que nunca podem ser quebradas."""
import json
import re
import time

from robo.models import PinCopy, Product

END = "link de afiliada"
TITLE_MAX = 100
DESC_MAX = 500
BANNED = ["últimas unidades", "estoque acabando", "antes que acabe", "corre", "só hoje"]
# texto da IA com qualquer destes sinais é descartado (preço, desconto, frete ou urgência inventados)
_REJECT_RE = re.compile(
    r"%|r\$|\bdesconto|\bfrete\b|\bcorr[ae]\b|últimas (unidades|peças)|\baproveite\b"
    r"|tempo limitado|só hoje|estoque acabando|antes que acabe|\bpromoç", re.IGNORECASE)
_BANNED_RE = re.compile(r"\b(" + "|".join(re.escape(b) for b in BANNED) + r")\b[!.,:]*", re.IGNORECASE)

PROMPT = """Você escreve pins do Pinterest em português do Brasil para um produto da Shopee.
Nicho: {niche}
Produto: {name}
Preço: R$ {price}

Regras:
- Título com no máximo 90 caracteres, usando palavras que as pessoas buscam no Pinterest
  (ex.: "organizador de cozinha", "ideia de presente barato").
- Descrição com no máximo 400 caracteres: para quem é, que problema resolve, 2 ou 3 palavras-chave.
- Não invente preço, desconto, frete ou prazo. Não use urgência nem escassez
  ("últimas unidades", "corre", "só hoje", "antes que acabe").
- Sem hashtags e sem emojis em excesso (no máximo 1).
Responda só com JSON: {{"title": "...", "description": "..."}}"""


def _cut(text: str, limit: int) -> str:
    text = text.strip()
    if len(text) <= limit:
        return text
    head = text[:limit + 1]
    cut = head.rsplit(" ", 1)[0] if " " in head else text[:limit]
    return cut[:limit].rstrip(" ,;:-")


def _clean(text: str) -> str:
    text = _BANNED_RE.sub("", text)
    text = re.sub(r"\s{2,}", " ", text)
    text = re.sub(r"\s+([!.,:;])", r"\1", text)
    return text.strip(" ,;:-")


def sanitize(copy: PinCopy) -> PinCopy:
    title = _cut(_clean(copy.title), TITLE_MAX)
    body = _clean(copy.description)
    body = re.sub(re.escape(END) + r"[.!\s]*$", "", body, flags=re.IGNORECASE).strip()
    body = _cut(body, DESC_MAX - len(END) - 2)
    description = f"{body}\n\n{END}" if body else END
    return PinCopy(title=title, description=description)


def fallback_copy(p: Product) -> PinCopy:
    return PinCopy(title=p.name, description=f"{p.name}. Achadinho da Shopee.")


def _parse(content: str) -> PinCopy:
    content = re.sub(r"^```(?:json)?\s*|\s*```$", "", content.strip())
    data = json.loads(content)
    return PinCopy(title=str(data["title"]), description=str(data["description"]))


class Copywriter:
    def __init__(self, client, model: str, pause: float = 6.0, sleep=time.sleep):
        # pausa entre chamadas: o plano grátis do Gemini aceita ~10 pedidos por minuto
        self.client, self.model, self.pause, self._sleep = client, model, pause, sleep
        self._calls = 0

    def write(self, p: Product, niche: str) -> PinCopy:
        fallback = sanitize(fallback_copy(p))
        if self._calls and self.pause:
            self._sleep(self.pause)
        self._calls += 1
        try:
            resp = self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": PROMPT.format(
                    niche=niche, name=p.name, price=f"{p.price:.2f}".replace(".", ","))}],
            )
            copy = _parse(resp.choices[0].message.content)
            if _REJECT_RE.search(copy.title + " " + copy.description):
                return fallback
            clean = sanitize(copy)
            return clean if clean.title else fallback
        except Exception:
            return fallback
