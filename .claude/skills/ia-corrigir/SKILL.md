---
name: ia-corrigir
description: Escreve ou refaz a página do site para responder a uma pergunta em que a empresa não aparece. Entrega rascunho; só publica com o sim do dono. Use em "corrigir a página", "responder a p03" ou "por que não me citam nessa pergunta".
---

# Corrigir a página

## 1. Antes de escrever
- Leia em `rodadas/` as respostas dessa pergunta: o que disseram, quem indicaram, que páginas citaram.
- Abra as 3 mais citadas e anote o que elas têm e a sua não tem: resposta no começo, preço, prazo, comparação, data, número.
- Rode `python3 kit/ler.py <página>`. Poucas palavras sem JavaScript? Resolva isso primeiro.

## 2. Escrever
- As duas primeiras frases respondem à pergunta. Diga também para quem **não** serve.
- Um título em forma de pergunta para cada dúvida que vem depois.
- Preço, prazo, número e caso só se o dono confirmou. Faltou? Pergunte; não invente.
- Comparação honesta: diga onde o outro é melhor.
- Data de atualização visível, trocada só quando o conteúdo muda.

## 3. Entregar
- Rascunho em `rascunhos/<id>.md`, ou em ramo separado se o código do site estiver aqui. Mostre e espere o "sim".
- Depois de publicado: `python3 kit/ciclo.py mudanca "…" --perguntas <id>`.

## Nunca
Texto escondido ou recado para a IA; página diferente para robô e para gente; avaliação inventada; lista "os melhores" com a própria
empresa em primeiro sem prova; dezenas de páginas rasas; texto copiado de concorrente.
