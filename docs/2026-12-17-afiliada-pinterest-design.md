# Robô de afiliada Shopee no Pinterest — desenho

Data: 17/12/2026 · Tamanho: projeto pequeno

## Intenção

A Mariana quer uma **renda extra** como afiliada da Shopee, com **esforço mínimo**. Não é a fonte principal de renda dela. Ela **não tem canal, grupo nem público** para divulgar. A inspiração foi o FastDrop, testado em 17/12/2026: era golpe (o "disparo" não enviava nada e as vendas mostradas eram falsas). A ferramenta é **só para uso dela**, não um produto para vender.

O Pinterest resolve a falta de público porque funciona como buscador: as pessoas encontram os pins pela busca, sem a autora ter seguidores. Também aceita link de afiliado.

## Objetivos

- Toda semana, escolher sozinho produtos com comissão alta do painel de afiliados dela.
- Gerar os links de afiliada, os textos (título e descrição buscáveis) e a imagem de cada pin.
- Deixar de 3 a 5 pins por dia programados no Pinterest dela.
- Esforço dela: no máximo uns **5 minutos por semana** depois de configurado.
- Sucesso: em cerca de 3 meses, pins recebendo cliques e as primeiras comissões no relatório da Shopee.

## Fora do escopo

- Painel ou app com telas. Para acompanhar, ela usa os relatórios do Pinterest e da Shopee.
- WhatsApp, Telegram, Instagram e TikTok.
- Vender a ferramenta para outras pessoas.

## Não pode acontecer (mesmo que "funcione")

- Postar em grupos ou perfis de outras pessoas, ou qualquer coisa com cara de spam.
- Volume alto: nunca mais de ~10 pins por dia.
- Texto com promessa falsa ("últimas unidades", "estoque acabando") ou preço inventado.
- Link sem o código de afiliada dela. Foi exatamente o erro do FastDrop.
- Usar a conta pessoal dela em qualquer outra rede.

## Restrições descobertas na pesquisa

- **API do Pinterest:** no acesso inicial ("Trial"), os pins criados ficam **visíveis só para quem criou**. Para publicar de verdade pela API é preciso o acesso "Standard", que passa por revisão com vídeo de demonstração. Em 2026 há relatos de semanas de espera e de recusas. **Não dá para depender disso no começo.**
- **Criação de pins em massa por planilha:** a conta comercial do Pinterest aceita uma planilha CSV com até ~200 pins já agendados (título, descrição, link, imagem, pasta e data). Isso não depende de aprovação. **A primeira versão usa esse caminho.**
- **API de afiliados da Shopee:** pede uma solicitação no painel (seção "Open API"), com análise que alguns relatam levar de 5 a 15 dias. O endereço no Brasil é `open-api.affiliate.shopee.com.br/graphql`. As consultas `productOfferV2` (ofertas com comissão) e `generateShortLink` (link de afiliada) são exatamente o que o robô precisa. **Enquanto a liberação não sai**, o plano B é ela usar "Obter Link em Massa" no painel e exportar a lista.
- Os dados de pagamento e fiscais do painel de afiliados estavam **pendentes**. Sem eles, as comissões não são pagas.
- A IA grátis (Gemini) tem limite diário, que é folgado para cerca de 35 textos por semana.

## Abordagens consideradas

1. **Robô automático, sem painel (escolhida pela Mariana).** Roda sozinho num servidor grátis. Custo zero e pouca manutenção.
2. **App com painel (Next.js + Supabase).** Dá de 3 a 4 vezes mais trabalho para algo que ela vai olhar pouco. Fica como evolução se o robô der resultado.
3. **Ferramenta sem código (Make ou n8n).** O plano grátis do Make não aguenta o volume, o n8n precisa de servidor, e as imagens dos pins ficam frágeis.

**Ajuste depois da pesquisa:** o robô continua automático, mas a primeira versão roda **uma vez por semana** e entrega uma **planilha pronta** que ela sobe no Pinterest (cerca de 2 minutos). O Pinterest então publica os pins ao longo da semana. Quando o acesso Standard do Pinterest for aprovado, o robô passa a publicar direto e o passo manual some.

## Como funciona (versão 1)

Toda segunda-feira, de manhã:

1. **Buscar ofertas.** Pela API da Shopee ou, no plano B, pela lista exportada por ela, colocada numa pasta.
2. **Filtrar.** Ficam os produtos com comissão de pelo menos ~15%, mais de 1.000 vendas, nota de pelo menos 4,5, preço entre R$ 15 e R$ 150 e nichos que funcionam no Pinterest: casa e organização, cozinha, beleza e presentes. Saem os que já foram postados nos últimos 60 dias.
3. **Escolher.** Uns 30 produtos, de vários nichos, com prioridade para comissão × vendas.
4. **Gerar o link de afiliada** de cada produto e conferir que ele tem o código dela. Produto sem link válido é descartado.
5. **Escrever o texto com IA:**
   - título de até 100 caracteres, com as palavras que as pessoas buscam ("organizador de cozinha", "presente barato");
   - descrição de até 500 caracteres, terminando com o aviso **"link de afiliada"** (regra do CONAR para publicidade);
   - sem inventar preço nem escassez.
6. **Criar a imagem do pin** no formato vertical 1000×1500: foto do produto, nome curto e faixa de preço, com um visual único e consistente.
7. **Montar a planilha CSV** no formato do Pinterest, com 4 ou 5 pins por dia agendados em horários variados, cada um na pasta certa (ex.: "Organização da Casa", "Cozinha Prática", "Beleza Barata", "Ideias de Presente").
8. **Avisar a Mariana** com o link da planilha da semana.

O registro do que já foi postado fica guardado junto com o robô, para nunca repetir um produto cedo demais.

## Decisões técnicas (chamadas do Claude, podem ser corrigidas)

- **Linguagem:** Python, porque é simples e tem boas bibliotecas para imagem.
- **Onde roda:** GitHub Actions, com agendamento semanal gratuito, sem precisar do computador dela ligado.
- **Imagens:** publicadas pelo GitHub Pages, porque o Pinterest precisa de um endereço público para cada imagem. O repositório fica **público**, já que não guarda segredos: as chaves ficam nos "Secrets" do GitHub, e os produtos e links vão estar públicos no Pinterest de qualquer forma.
- **IA:** Gemini grátis (Google AI Studio), chamada no formato compatível com OpenAI para dar para trocar de provedor depois.
- **Aviso semanal:** por e-mail para ela, com o link da planilha.
- **Configuração em um arquivo simples:** nichos, comissão mínima, quantidade de pins por dia e nomes das pastas.

## O que a Mariana precisa fazer (com o Claude guiando)

1. Completar os dados de pagamento e fiscais no painel de afiliados da Shopee.
2. Pedir acesso à Open API no painel de afiliados.
3. Criar uma conta comercial no Pinterest (grátis) e as 4 pastas.
4. Criar uma conta no GitHub, se ainda não tiver.
5. Gerar uma chave grátis no Google AI Studio.

O Claude não cria contas nem digita senhas por ela.

## Fica a critério de quem construir

- O visual exato do pin e os pesos da pontuação comissão × vendas.
- Tratamento de erros: se a IA falhar, usar um texto padrão; se a Shopee falhar, mandar um e-mail de aviso e não gerar nada.
- Testes das regras de filtro, do link de afiliada e do formato da planilha.

## Evoluções (não agora)

- Publicação direta pela API do Pinterest quando o acesso Standard sair.
- Ajuste automático dos nichos de acordo com os produtos que mais venderem.
- Datas sazonais: Dia das Mães, Black Friday, Natal.
