"""Texto dos pins: IA (Gemini via formato OpenAI) + regras que nunca podem ser quebradas."""
import json
import re

from robo.models import PinCopy, Product

END = "link de afiliada"
TITLE_MAX = 100
DESC_MAX = 500
BANNED = ["últimas unidades", "estoque acabando", "antes que acabe", "corre", "só hoje"]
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
    cut = text[:limit + 1].rsplit(" ", 1)[0]
    return cut.rstrip(" ,;:-")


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
    return PinCopy(title=p.name, description=f"{p.name}. Achadinho da Shopee com boas avaliações.")


def _parse(content: str) -> PinCopy:
    content = re.sub(r"^```(?:json)?\s*|\s*```$", "", content.strip())
    data = json.loads(content)
    return PinCopy(title=str(data["title"]), description=str(data["description"]))


class Copywriter:
    def __init__(self, client, model: str):
        self.client = client
        self.model = model

    def write(self, p: Product, niche: str) -> PinCopy:
        try:
            resp = self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": PROMPT.format(
                    niche=niche, name=p.name, price=f"{p.price:.2f}".replace(".", ","))}],
            )
            copy = _parse(resp.choices[0].message.content)
            if not copy.title.strip():
                raise ValueError("título vazio")
            return sanitize(copy)
        except Exception:
            return sanitize(fallback_copy(p))
