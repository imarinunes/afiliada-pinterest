import json
from types import SimpleNamespace

from robo.copywriter import BANNED, END, Copywriter, fallback_copy, sanitize
from robo.models import PinCopy
from tests.helpers import make_product


class FakeClient:
    def __init__(self, content=None, error=None):
        self.content, self.error = content, error
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))
        self.calls = []

    def _create(self, **kw):
        self.calls.append(kw)
        if self.error:
            raise self.error
        msg = SimpleNamespace(content=self.content)
        return SimpleNamespace(choices=[SimpleNamespace(message=msg)])


def test_sanitize_limits():
    c = sanitize(PinCopy(title="palavra " * 20, description="texto " * 140))
    assert len(c.title) <= 100
    assert not c.title.endswith(" ")
    assert len(c.description) <= 500
    assert c.description.endswith(END)


def test_sanitize_keeps_single_ending():
    c = sanitize(PinCopy(title="Organizador", description=f"Bonito e útil. {END}"))
    assert c.description.count(END) == 1


def test_sanitize_removes_banned():
    desc = "Lindo! Últimas unidades, corre antes que acabe. Estoque acabando. Só hoje!"
    c = sanitize(PinCopy(title="Só hoje: organizador", description=desc))
    low = (c.title + " " + c.description).lower()
    assert not any(b in low for b in BANNED)


def test_write_uses_ai_json():
    client = FakeClient(content=json.dumps({"title": "Organizador de gaveta prático",
                                            "description": "Deixa a gaveta em ordem."}))
    c = Copywriter(client, "m").write(make_product(), "Casa e organização")
    assert c.title == "Organizador de gaveta prático"
    assert c.description.startswith("Deixa a gaveta em ordem.")
    assert c.description.endswith(END)
    assert client.calls[0]["model"] == "m"


def test_write_accepts_fenced_json():
    client = FakeClient(content='```json\n{"title": "T", "description": "D"}\n```')
    assert Copywriter(client, "m").write(make_product(), "Cozinha").title == "T"


def test_write_falls_back_on_429():
    p = make_product()
    c = Copywriter(FakeClient(error=RuntimeError("429")), "m").write(p, "Cozinha")
    assert c == sanitize(fallback_copy(p))


def test_write_falls_back_on_bad_json():
    p = make_product()
    c = Copywriter(FakeClient(content="não é json"), "m").write(p, "Cozinha")
    assert c == sanitize(fallback_copy(p))
