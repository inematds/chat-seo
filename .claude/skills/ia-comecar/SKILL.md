---
name: ia-comecar
description: Primeira vez neste kit. Entrevista o dono, monta negocio.json e perguntas.csv com as palavras do cliente e faz a primeira medição. Use em "começar", "configurar o meu negócio", "quero ser indicado pela IA" ou quando faltar negocio.json.
---

# Começar

No fim, as outras skills trabalham sem perguntar o básico de novo.

## 1. Entrevista (uma pergunta por vez)
Grave cada resposta em `negocio.json` na hora (modelo: `exemplo/negocio.json`).
- O que vende, para quem e o que o cliente quer resolver quando compra?
- Atende uma cidade ou o país todo?
- Com quem o cliente compara você? Para quem você perde venda?
- Que prova existe: avaliações (onde e quantas), casos, prêmios, dados que só você tem?
- Qual é o site e onde mais você tem página própria (Instagram, YouTube, loja)? Vai em `sites`.
- Alguma empresa de nome parecido confunde as pessoas? Vai em `confunde_com`.
- Me dê 5 frases reais que o cliente escreve antes de comprar. Tire nome e dado pessoal: as perguntas vão para as IAs.

Não preencha o que a pessoa não disse.

## 2. Perguntas de compra
Escreva 10 a 20 em `perguntas.csv` (`id,pergunta,tipo,prioridade`), do jeito que gente digita, não palavra-chave solta.

| tipo | exemplo |
|---|---|
| descoberta | Qual programa de gestão serve para uma oficina pequena? |
| local | Qual dentista atende sábado em Porto Alegre? |
| comparacao | X ou Y: qual compensa para quem está começando? |
| problema | Meu ar-condicionado pinga dentro de casa. O que faço? |
| marca | A empresa X é boa? |

A maioria **sem o nome da empresa**: é assim que pergunta quem ainda não a conhece. Marque `alta` nas que mais levam à venda.
Mostre a lista e espere o "sim".

## 3. Primeira medição
1. `python3 kit/ciclo.py conferir`
2. `python3 kit/ciclo.py perguntar --teste --prioridade alta --vezes 1`: diga antes quantas respostas são; gasta o limite do plano.
3. Deu certo: `python3 kit/ciclo.py perguntar` e `python3 kit/ciclo.py relatorio`.
4. `python3 kit/ler.py <página principal> <2 a 4 páginas que vendem>`: a IA consegue ler o site?

5. Leia as respostas em `rodadas/`. Apareceu empresa que não está em `concorrentes`? Mostre ao dono, inclua as que ele confirmar e gere o
   relatório de novo: as respostas guardadas são recontadas, sem gastar IA.

Só tem o Codex? O programa usa o que estiver instalado; para escolher, `--ias codex`.

Conte o resultado em até 5 frases, começando por "você apareceu em X de N". Esse é o ponto de partida.
