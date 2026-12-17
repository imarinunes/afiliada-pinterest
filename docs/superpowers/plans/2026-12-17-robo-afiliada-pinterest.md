# Robô de afiliada Shopee no Pinterest — Plano de construção

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Objetivo:** um robô semanal que escolhe produtos de comissão alta no Shopee Afiliados, gera link de afiliada, texto (IA) e imagem de cada pin, e entrega uma planilha CSV de criação em massa do Pinterest, com ~30 pins agendados para a semana.

**Arquitetura:** pipeline Python em módulos pequenos (config → ofertas → seleção → texto → imagem → CSV), orquestrado por `run_weekly.py`. Roda toda segunda no GitHub Actions. As imagens e o CSV são publicados pelo GitHub Pages, o histórico de postagens fica num JSON versionado no repositório, e o aviso chega por e-mail através de uma issue do GitHub.

**Stack:** Python 3.12, `requests`, `Pillow`, `openai` (SDK, apontando para o endpoint do Gemini compatível com OpenAI), `PyYAML`, `pytest`, `responses` (para simular HTTP nos testes).

**Spec:** `docs/2026-12-17-afiliada-pinterest-design.md`

## Restrições globais

- No máximo **10 pins por dia**. O padrão é **5 por dia** e ~30 por semana.
- Todo link precisa ser de afiliada (`https://s.shopee.com.br/...`). Produto sem link válido é **descartado**, nunca publicado.
- Título com **até 100 caracteres**. Descrição com **até 500 caracteres**, terminando exatamente com `link de afiliada`.
- Proibido no texto: escassez ou urgência falsas ("últimas unidades", "estoque acabando", "corre", "antes que acabe") e preço que não veio da Shopee.
- Filtro padrão: comissão de pelo menos **15%**, mais de **1.000** vendas, nota de pelo menos **4,5**, preço de **R$ 15 a R$ 150**. Não repetir produto postado nos últimos **60 dias**.
- Nichos e pastas: Casa e organização → "Organização da Casa"; Cozinha → "Cozinha Prática"; Beleza → "Beleza Barata"; Presentes → "Ideias de Presente".
- Imagem do pin: PNG vertical **1000×1500**.
- Planilha CSV do Pinterest: no máximo **200** linhas.
- Segredos só nos Secrets do GitHub: `SHOPEE_APP_ID`, `SHOPEE_APP_SECRET`, `GEMINI_API_KEY`. Nada de segredo no repositório, que é público.
- IA: Gemini pelo endpoint compatível com OpenAI (`https://generativelanguage.googleapis.com/v1beta/openai/`), com modelo configurável em `config.yaml`.

## Pontos de atenção na revisão

1. **Semana com menos de 30 produtos aprovados:** gerar só o que passou, sem afrouxar o filtro, e dizer na issue quantos saíram.
2. **Gemini com limite estourado (HTTP 429) ou fora do ar:** usar o texto padrão (`fallback_copy`), sem derrubar a semana inteira.
3. **Produto sem imagem ou com URL de imagem quebrada:** pular o produto, sem gerar pin com imagem vazia.
4. **IA devolvendo texto longo demais ou com palavra proibida:** cortar ou limpar, e garantir que o final continua sendo `link de afiliada`.
5. **Mesmo produto aparecendo em dois nichos na mesma semana:** entra uma vez só.

---

## Estrutura de arquivos

```
afiliada-pinterest/
  config.yaml                 # nichos, filtros, pins/dia, modelo de IA
  requirements.txt
  robo/__init__.py
  robo/config.py              # load_config -> Config
  robo/models.py              # Product, PinCopy, Pin
  robo/history.py             # histórico do que já foi postado
  robo/selection.py           # filtrar, pontuar, escolher
  robo/shopee.py              # cliente da Open API de afiliados
  robo/shopee_export.py       # plano B: ler o CSV exportado do painel
  robo/copywriter.py          # texto com IA + validação + texto padrão
  robo/pin_image.py           # gera a imagem 1000x1500
  robo/pinterest_csv.py       # agenda e escreve o CSV do Pinterest
  robo/run_weekly.py          # orquestra tudo
  data/posted.json            # histórico (versionado)
  site/                       # saída publicada no GitHub Pages
  assets/fonts/               # fonte livre (Inter ou Poppins, licença OFL)
  tests/...
  .github/workflows/semanal.yml
  README.md                   # guia de configuração para a Mariana
```

---

### Tarefa 1: Base do projeto e configuração

**Arquivos:** criar `requirements.txt`, `config.yaml`, `robo/__init__.py`, `robo/config.py`, `robo/models.py` e `tests/test_config.py`. Rodar `git init`.

**Interfaces:**
- Produz:
  - `Niche(name: str, board: str, keywords: list[str])`
  - `Config(niches: list[Niche], min_commission: float, min_sales: int, min_rating: float, min_price: float, max_price: float, repeat_days: int, pins_per_day: int, pins_per_week: int, post_hours: list[int], ai_model: str, site_base_url: str)`
  - `load_config(path: str) -> Config`
  - em `models.py`, os dataclasses:
    - `Product(item_id: str, name: str, price: float, commission: float, sales: int, rating: float, image_url: str, product_url: str, shop_name: str, niche: str = "", affiliate_url: str = "")`
    - `PinCopy(title: str, description: str)`
    - `Pin(product: Product, copy: PinCopy, image_file: str, board: str, publish_at: datetime)`

- [ ] **Passo 1:** escrever `test_load_config_defaults`. Carregar o `config.yaml` real e verificar que `min_commission == 0.15`, `min_sales == 1000`, `min_rating == 4.5`, `(min_price, max_price) == (15, 150)`, `repeat_days == 60`, `pins_per_day == 5`, `pins_per_week == 30`, que existem 4 nichos com as pastas da lista de restrições globais, e que cada nicho tem pelo menos 3 `keywords`.
- [ ] **Passo 2:** escrever `test_pins_per_day_capped`. Um YAML com `pins_per_day: 25` tem que gerar `ValueError`, porque o máximo é 10.
- [ ] **Passo 3:** rodar `pytest tests/test_config.py -v` e confirmar que falha.
- [ ] **Passo 4:** implementar `config.yaml`, `load_config` (PyYAML, validação do teto de 10) e `models.py`.
- [ ] **Passo 5:** rodar `pytest tests/test_config.py -v` e confirmar que passa.
- [ ] **Passo 6:** commit com a mensagem `feat: base do projeto e configuração`.

### Tarefa 2: Histórico e seleção de produtos

**Arquivos:** criar `robo/history.py`, `robo/selection.py`, `tests/test_history.py` e `tests/test_selection.py`.

**Interfaces:**
- Consome: `Config`, `Product`.
- Produz:
  - `load_history(path: str) -> dict[str, date]` (item_id → data da postagem; arquivo inexistente vira `{}`)
  - `save_history(path: str, history: dict[str, date]) -> None`
  - `recently_posted(history, today: date, days: int) -> set[str]`
  - `passes_filters(p: Product, cfg: Config) -> bool`
  - `score(p: Product) -> float`, calculado como `p.commission * math.log10(p.sales + 1)`
  - `select_products(products: list[Product], cfg: Config, exclude: set[str]) -> list[Product]`, que deduplica por `item_id`, filtra, ordena por `score` dentro de cada nicho, intercala os nichos em rodízio e devolve até `cfg.pins_per_week` produtos.

- [ ] **Passo 1:** escrever os testes:
  - `test_filters_reject_each_rule`: um produto de base válido, com uma variação por regra violada (comissão 0,14; vendas 999; nota 4,4; preço 14,99; preço 150,01), e todas as variações reprovadas;
  - `test_recently_posted_60_days`: postado há 59 dias está no conjunto, há 61 dias não está;
  - `test_select_dedupes_same_item_in_two_niches`;
  - `test_select_round_robin_niches`: com 4 nichos, os 4 primeiros escolhidos são de nichos diferentes;
  - `test_select_returns_fewer_when_not_enough`: 7 produtos válidos dão 7 escolhidos, sem erro;
  - `test_history_roundtrip`: salvar e carregar de volta dá o mesmo resultado.
- [ ] **Passo 2:** rodar `pytest tests/test_history.py tests/test_selection.py -v` e confirmar que falha.
- [ ] **Passo 3:** implementar.
- [ ] **Passo 4:** rodar `pytest tests/test_history.py tests/test_selection.py -v` e confirmar que passa.
- [ ] **Passo 5:** commit com a mensagem `feat: histórico e seleção de produtos`.

### Tarefa 3: Cliente da Open API de afiliados da Shopee

**Arquivos:** criar `robo/shopee.py`, `tests/test_shopee.py` e `tests/fixtures/product_offer_v2.json`.

**Interfaces:**
- Consome: `Product`.
- Produz:
  - `ShopeeClient(app_id: str, secret: str, endpoint: str = "https://open-api.affiliate.shopee.com.br/graphql")`
  - `ShopeeClient.sign(payload: str, timestamp: int) -> str`: devolve o cabeçalho `SHA256 Credential={app_id}, Timestamp={ts}, Signature={sha256_hex(app_id + str(ts) + payload + secret)}`
  - `ShopeeClient.search_offers(keyword: str, pages: int = 2, limit: int = 50) -> list[Product]`: usa a query `productOfferV2` com `keyword`, `sortType` de comissão e os campos `itemId productName priceMin commissionRate sales ratingStar imageUrl productLink offerLink shopName`. Converte `commissionRate` (string como `"0.15"`) em float.
  - `ShopeeClient.affiliate_link(product_url: str) -> str`: usa a mutation `generateShortLink`.
  - `is_affiliate_link(url: str) -> bool`: verdadeiro se começar com `https://s.shopee.com.br/`.
  - `ShopeeError(Exception)`: lançado quando a resposta vem com `errors`. O código 10030 (limite de uso) tem 3 novas tentativas, com espera crescente.

- [ ] **Passo 1 (verificação manual, antes de codar):** com a Mariana logada, abrir a documentação da Open API no painel de afiliados e confirmar três coisas: o formato da assinatura, os nomes dos campos de `productOfferV2` e o valor de `sortType` para ordenar por comissão. Ajustar as interfaces acima se algo divergir, e anotar a fonte num comentário no topo de `shopee.py`.
- [ ] **Passo 2:** escrever os testes, usando `responses` para simular o HTTP:
  - `test_sign_matches_known_vector`: com app_id `"123"`, secret `"abc"`, ts `1700000000` e payload `"{}"`, a assinatura bate com o sha256 calculado no teste;
  - `test_search_offers_parses_fixture`: 2 produtos, `commission == 0.23`, `price == 39.9`;
  - `test_affiliate_link_returns_short_link`;
  - `test_is_affiliate_link`: `https://shopee.com.br/product/1/2` dá False, `https://s.shopee.com.br/AbC123` dá True;
  - `test_error_response_raises`;
  - `test_rate_limit_retries_then_succeeds`.
- [ ] **Passo 3:** rodar `pytest tests/test_shopee.py -v` e confirmar que falha.
- [ ] **Passo 4:** implementar.
- [ ] **Passo 5:** rodar `pytest tests/test_shopee.py -v` e confirmar que passa.
- [ ] **Passo 6:** commit com a mensagem `feat: cliente da Open API de afiliados Shopee`.

### Tarefa 4: Plano B — lista exportada do painel

Esta tarefa serve para quando a Open API ainda não foi liberada.

**Arquivos:** criar `robo/shopee_export.py`, `tests/test_shopee_export.py` e `tests/fixtures/export_sample.csv`.

**Interfaces:**
- Produz:
  - `load_export(path: str, column_map: dict[str, str]) -> list[Product]`: o `affiliate_url` já vem preenchido pela própria exportação.
  - `DEFAULT_COLUMN_MAP` com os nomes reais das colunas do arquivo exportado.

- [ ] **Passo 1 (manual):** pedir à Mariana que exporte uma amostra em "Obter Link em Massa". Copiar os cabeçalhos reais para `DEFAULT_COLUMN_MAP` e criar a fixture a partir dela, com dados trocados.
- [ ] **Passo 2:** escrever os testes:
  - `test_load_export_maps_columns`;
  - `test_load_export_skips_rows_without_link`;
  - `test_commission_percent_string`: `"23%"` vira 0,23.
- [ ] **Passo 3:** rodar e confirmar que falha. **Passo 4:** implementar. **Passo 5:** rodar e confirmar que passa.
- [ ] **Passo 6:** commit com a mensagem `feat: leitura da lista exportada do painel`.

### Tarefa 5: Texto do pin com IA

**Arquivos:** criar `robo/copywriter.py` e `tests/test_copywriter.py`.

**Interfaces:**
- Consome: `Product`, `PinCopy`.
- Produz:
  - `BANNED = ["últimas unidades", "estoque acabando", "antes que acabe", "corre", "só hoje"]`
  - `sanitize(copy: PinCopy) -> PinCopy`: remove frases proibidas, corta o título em 100 caracteres sem quebrar palavra, corta a descrição em 500 com espaço garantido para o final, e garante que ela termina exatamente com `link de afiliada`.
  - `fallback_copy(p: Product) -> PinCopy`
  - `Copywriter(client, model: str)`, em que `client` é um objeto com a interface `chat.completions.create` do SDK `openai`.
  - `Copywriter.write(p: Product, niche: str) -> PinCopy`: pede um JSON `{"title","description"}` em português, focado em palavras que as pessoas buscam no Pinterest, sem preço inventado e sem urgência. Aplica `sanitize`. Em qualquer exceção ou JSON inválido, devolve `sanitize(fallback_copy(p))`.

- [ ] **Passo 1:** escrever os testes, com um cliente falso:
  - `test_sanitize_limits`: um título de 150 caracteres sai com no máximo 100, e uma descrição de 800 sai com no máximo 500, terminando em `link de afiliada`;
  - `test_sanitize_removes_banned`;
  - `test_write_uses_ai_json`;
  - `test_write_falls_back_on_429`: o cliente falso lança erro e o resultado é igual a `sanitize(fallback_copy(p))`;
  - `test_write_falls_back_on_bad_json`.
- [ ] **Passo 2:** rodar e confirmar que falha. **Passo 3:** implementar. **Passo 4:** rodar e confirmar que passa.
- [ ] **Passo 5:** commit com a mensagem `feat: texto do pin com IA e validação`.

### Tarefa 6: Imagem do pin

**Arquivos:** criar `robo/pin_image.py`, `tests/test_pin_image.py` e `assets/fonts/` (fonte OFL).

**Interfaces:**
- Produz:
  - `ImageUnavailable(Exception)`
  - `render_pin(product_image: bytes, title: str, price: float, out_path: str) -> None`: gera um PNG de 1000×1500 com fundo claro, a foto do produto centralizada na área de cima (cerca de 1000×1000, sem distorcer), o título curto (no máximo 2 linhas) e a faixa `R$ 39,90` embaixo.
  - `download_image(url: str) -> bytes`: lança `ImageUnavailable` em erro HTTP ou se o conteúdo não for imagem.

- [ ] **Passo 1:** escrever os testes:
  - `test_render_pin_size`: a saída tem 1000×1500, formato PNG;
  - `test_render_pin_landscape_photo_not_distorted`;
  - `test_download_image_404_raises`, com `responses`.
- [ ] **Passo 2:** rodar e confirmar que falha. **Passo 3:** implementar. **Passo 4:** rodar e confirmar que passa.
- [ ] **Passo 5:** gerar uma imagem de exemplo, abrir e conferir o visual com a Mariana.
- [ ] **Passo 6:** commit com a mensagem `feat: imagem vertical do pin`.

### Tarefa 7: Planilha CSV do Pinterest

**Arquivos:** criar `robo/pinterest_csv.py` e `tests/test_pinterest_csv.py`.

**Interfaces:**
- Consome: `Pin`.
- Produz:
  - `HEADER = ["Title", "Media URL", "Pinterest board", "Thumbnail", "Description", "Link", "Publish date", "Keywords"]`
  - `schedule(n: int, week_start: date, per_day: int, hours: list[int]) -> list[datetime]`: distribui de segunda a domingo, no máximo `per_day` por dia, alternando os horários de `hours` (padrão `[9, 12, 15, 18, 21]`).
  - `write_csv(pins: list[Pin], media_base_url: str, path: str) -> None`: a coluna Media URL recebe `media_base_url + "/" + basename(image_file)`, Link recebe `product.affiliate_url`, e Publish date vai no formato `YYYY-MM-DDTHH:MM:SS`.

- [ ] **Passo 1 (verificação manual):** conferir no Pinterest (Criar → Criar Pins em massa → baixar modelo) os cabeçalhos e o formato de data do modelo oficial. Ajustar `HEADER` e o formato se divergirem.
- [ ] **Passo 2:** escrever os testes:
  - `test_schedule_30_pins_5_per_day`: 30 datas, nenhum dia com mais de 5, todas dentro da semana;
  - `test_write_csv_header_exact`;
  - `test_write_csv_rejects_over_200`: gera `ValueError`;
  - `test_write_csv_rejects_non_affiliate_link`: gera `ValueError`.
- [ ] **Passo 3:** rodar e confirmar que falha. **Passo 4:** implementar. **Passo 5:** rodar e confirmar que passa.
- [ ] **Passo 6:** commit com a mensagem `feat: planilha de criação em massa do Pinterest`.

### Tarefa 8: Orquestração semanal

**Arquivos:** criar `robo/run_weekly.py` e `tests/test_run_weekly.py`.

**Interfaces:**
- Consome tudo o que foi feito nas tarefas anteriores.
- Produz:
  - `run(cfg: Config, source, copywriter, today: date, out_dir: str, history_path: str, image_fetcher=download_image) -> Summary`, em que `source` é qualquer objeto com `offers(cfg) -> list[Product]` e `link(p) -> str`. Há dois adaptadores para `source`: `ApiSource(ShopeeClient)` e `ExportSource(path)`.
  - `Summary(week_start: date, pins: int, skipped_no_image: int, skipped_no_link: int, csv_url: str)`
  - `main()`: lê o ambiente. Usa a API se `SHOPEE_APP_ID` existir; senão, usa `data/export.csv`. Grava em `site/semana-YYYY-MM-DD/` (o `pins.csv` e as imagens), atualiza `data/posted.json` e escreve `summary.md`, que vira o corpo da issue.
  - Se a Shopee falhar ou não vier nenhuma oferta, sai com código 1 **sem** mexer no histórico. A Action falha, e o GitHub avisa por e-mail.

- [ ] **Passo 1:** escrever os testes, com fontes, IA e downloader falsos:
  - `test_run_happy_path`: o CSV é gerado, o número de pins está certo e o histórico foi atualizado;
  - `test_run_skips_product_without_image`;
  - `test_run_drops_non_affiliate_link`;
  - `test_run_source_error_leaves_history_untouched`;
  - `test_week_start_is_next_monday`: chamado numa segunda, agenda a partir da segunda seguinte.
- [ ] **Passo 2:** rodar e confirmar que falha. **Passo 3:** implementar. **Passo 4:** rodar a suíte inteira com `pytest -v` e confirmar que tudo passa.
- [ ] **Passo 5:** commit com a mensagem `feat: orquestração semanal`.

### Tarefa 9: Automação no GitHub e guia da Mariana

**Arquivos:** criar `.github/workflows/semanal.yml` e `README.md`.

- [ ] **Passo 1:** escrever o workflow com:
  - `on: schedule: cron "0 10 * * 1"` (segunda, 7h em Brasília) e `workflow_dispatch`;
  - Python 3.12, `pip install -r requirements.txt`, `pytest`, `python -m robo.run_weekly` com os Secrets;
  - commit de `site/` e `data/posted.json` de volta ao repositório;
  - publicação de `site/` no GitHub Pages;
  - `gh issue create` com o título `Pins da semana DD/MM` e o corpo vindo de `summary.md`. Isso gera o aviso por e-mail da issue.
- [ ] **Passo 2:** escrever o `README.md` em português simples, como guia passo a passo:
  1. dados fiscais na Shopee;
  2. pedir a Open API;
  3. conta comercial no Pinterest e as 4 pastas;
  4. conta no GitHub, repositório público e como cadastrar os Secrets;
  5. chave do Gemini;
  6. como subir a planilha no Pinterest toda semana;
  7. como usar o plano B.
- [ ] **Passo 3 (verificação real):** com a Mariana, rodar o workflow manualmente (`workflow_dispatch`) e conferir três coisas: a issue chegou por e-mail, o link do CSV abre, e as imagens abrem pelo endereço do Pages.
- [ ] **Passo 4 (verificação real):** a Mariana sobe o CSV no Pinterest. Conferir no painel do Pinterest que os pins aparecem agendados e que um pin aberto leva a um link `s.shopee.com.br`.
- [ ] **Passo 5:** commit com a mensagem `feat: automação semanal no GitHub Actions e guia`.
