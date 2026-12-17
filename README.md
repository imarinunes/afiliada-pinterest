# Robô de pins de afiliada (Shopee → Pinterest)

Toda segunda às 7h, o robô:
1. busca na Shopee os produtos com comissão alta, que vendem bem e têm boa avaliação;
2. pega o **seu** link de afiliada de cada um;
3. escreve título e descrição com IA (Gemini grátis);
4. cria a imagem vertical do pin;
5. monta uma planilha com uns 30 pins agendados para a semana;
6. te avisa por e-mail com o link da planilha.

**Seu trabalho por semana:** abrir o e-mail, baixar a planilha e subir no Pinterest (uns 2 minutos).

---

## Configuração (uma vez só)

### 1. Shopee Afiliados
- Em [affiliate.shopee.com.br](https://affiliate.shopee.com.br), complete **Informações de Pagamento e Fiscais**. Sem isso a Shopee não paga as comissões.
- Peça acesso à **Open API** neste formulário: https://help.shopee.com.br/portal/webform/bbce78695c364ba18c9cbceb74ec9091 . Diga que é afiliada e quer gerar links para divulgar no Pinterest.
- Quando liberar, o menu **Abrir API** mostra o **AppID** e a **Senha**. Guarde os dois para o passo 4.

### 2. Pinterest
- Crie uma **conta comercial** (grátis) em [business.pinterest.com](https://business.pinterest.com).
- Crie 4 pastas com exatamente estes nomes: **Organização da Casa**, **Cozinha Prática**, **Beleza Barata**, **Ideias de Presente**.

### 3. Chave da IA (grátis)
- Em [aistudio.google.com](https://aistudio.google.com), clique em **Get API key** e crie uma chave.

### 4. GitHub
- Crie uma conta em [github.com](https://github.com) e um repositório **público** chamado `afiliada-pinterest`. Envie este projeto para ele (o Claude faz esse passo com você).
- Em **Settings → Secrets and variables → Actions → New repository secret**, cadastre:
  - `SHOPEE_APP_ID` e `SHOPEE_APP_SECRET`, que vêm do passo 1;
  - `GEMINI_API_KEY`, que vem do passo 3.
- Em **Settings → Pages**, escolha **Source: GitHub Actions**.
- No `config.yaml`, troque `SEU-USUARIO` pelo seu nome de usuário do GitHub.
- Para receber o e-mail semanal, clique em **Watch** no repositório (ou deixe o padrão, se você for a dona).

### 5. Primeiro teste
- Em **Actions → Pins da semana → Run workflow**.
- Em uns 5 minutos chega o e-mail com o link da planilha.

---

## Toda semana
1. Abra o e-mail "Pins da semana DD/MM".
2. Clique no link e baixe o `pins.csv`.
3. No Pinterest: **Criar → Criar Pins em massa → Enviar arquivo .csv**.

## Plano B (enquanto a Open API não for liberada)
1. No painel de afiliados, em **Oferta → Oferta de produto**, selecione os produtos que quiser e clique em **Obter Link em Massa**. Baixe o arquivo.
2. Envie o arquivo para o repositório com o nome `data/export.csv`. O robô usa esse arquivo enquanto não houver a chave da Open API.

## Ajustes
Tudo fica no `config.yaml`: comissão mínima, vendas, nota, faixa de preço, quantos pins por dia (máximo 10) e as palavras de busca de cada nicho.

## Regras que o robô nunca quebra
- Só publica link com o seu código de afiliada.
- Toda descrição termina com "link de afiliada" (regra do CONAR).
- Nada de urgência falsa ("últimas unidades", "corre", "só hoje").
- Não repete o mesmo produto antes de 60 dias.
