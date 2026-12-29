# Playbook: construir o Seja Indicado do zero

**🇧🇷 [Português](PLAYBOOK.md) · 🇺🇸 [English](PLAYBOOK.en.md) · 🇪🇸 [Español](PLAYBOOK.es.md)**

## 1. O que você vai construir

Um programa que pergunta às IAs o que o seu cliente pergunta, conta quem elas indicam e diz se o que você mudou deu resultado. Roda no seu computador, toda semana.

```text
negocio.json + perguntas.csv → perguntar → rodadas/ → relatorio → três ações
                                              ↑                       ↓
                                        semana seguinte ← mudancas.csv
```

## 2. Antes de começar

- Python 3.10 ou mais novo e o Claude Code com login. O Codex é opcional.
- Custo: grátis, fora a assinatura da IA que você já tem. Confira o preço no site oficial.
- Testado em Linux, Python 3.12, em 29/12/2026.

## 3. A pasta pronta

```text
CLAUDE.md, AGENTS.md     regras que a IA lê ao abrir a pasta
.claude/skills/          os quatro roteiros: ia-comecar, ia-medir, ia-corrigir, ia-contato
kit/ciclo.py             perguntar, relatorio, mudanca, mudancas
kit/ler.py               quanto texto um robô vê numa página
exemplo/                 padaria inventada e respostas prontas
testes/test_kit.py       33 testes
```

## 4. Passos

### Passo 1: a ficha e as perguntas
🧠 Você com a IA. Crie `negocio.json` e `perguntas.csv` como em [`exemplo/`](exemplo/). `sites` recebe tudo o que é seu; `confunde_com` recebe empresas de nome parecido.

> Me entreviste, uma pergunta por vez, e monte negocio.json e perguntas.csv. A maioria das perguntas não pode trazer o nome da empresa. Não preencha o que eu não disser.

Conferência: `python3 kit/ciclo.py conferir` → com o exemplo, `Padaria Sol: 5 perguntas (4 sem o seu nome), 2 concorrentes`

### Passo 2: perguntar e guardar as páginas
🤖 Claude Code. O segredo é pedir a saída em eventos, porque ela traz as páginas da busca, não só o texto:

```bash
claude -p "<pergunta>" --setting-sources "" --strict-mcp-config --tools "WebSearch,WebFetch" \
  --allowedTools WebSearch WebFetch --no-session-persistence --output-format stream-json --verbose
codex --search exec --skip-git-repo-check --ephemeral -s read-only --json - <<< "<pergunta>"
```

> Escreva kit/ciclo.py com o comando perguntar. Rode cada pergunta numa pasta vazia, 3 vezes por IA. Guarde o texto, as páginas lidas e o erro de cada resposta. Se o Codex executar comando no computador, descarte a resposta. Teste rápido vai para outra pasta. Não sobrescreva a rodada do dia sem --substituir.

Conferência: `python3 -m unittest testes.test_kit.LerIAs` → `OK`

### Passo 3: contar direito
🤖 Claude Code.

> Escreva o relatorio. O número principal usa só perguntas sem o nome da empresa. Compare nomes sem acento e como palavra inteira. Compare endereço pelo domínio, não por pedaço de texto. Liste as páginas citadas quando a empresa não apareceu, primeiro as que vieram com concorrente, e deixe fora as páginas iniciais. Falha não entra na conta. Mostre também os nomes que a IA destacou e ninguém cadastrou.

Conferência: `python3 -m unittest testes.test_kit.Marcar testes.test_kit.Resumo` → `OK`

### Passo 4: a regra das duas rodadas
🤖 Claude Code.

> Escreva mudanca e mudancas. Compare a última rodada até o dia da mudança com as duas mais recentes depois dela, nas mesmas perguntas e IAs. Só diga "melhorou e se manteve" se as duas ficarem 10 pontos ou mais acima. Menos de duas: "cedo demais".

Conferência: `bash exemplo/rodar.sh` → `melhorou e se manteve (0% → 67% → 67%)`

### Passo 5: o leitor de página
🤖 Claude Code. Cuidado com etiqueta sem fechamento, como `<img>` dentro de `<noscript>`: ela pode zerar a contagem de uma página normal.

Conferência: `python3 kit/ler.py https://inema.club` → `✅ … palavras sem JavaScript`

### Passo 6: os roteiros e as regras
🧠 Você com a IA. Copie as quatro skills e o `CLAUDE.md`, e ajuste ao seu negócio. A regra que não muda: a IA prepara, você publica e envia.

Conferência: abra a pasta no Claude Code e digite `/ia-medir` → ela roda a medição e lê o relatório.

### Passo 7: a primeira rodada de verdade
⚙️ `python3 kit/ciclo.py perguntar` e `python3 kit/ciclo.py relatorio`

Conferência: existe `relatorios/<data>.html`, e a primeira linha diz em quantas respostas você apareceu.

## 5. Agendar e acompanhar

O modelo do agendador está no [README](README.md#instalação-técnica). O registro fica em `rodada.log`. `perguntar` sai com 1 quando alguma IA não respondeu nada. Para parar, apague a linha no `crontab -e`.

## 6. Quando der errado

| Sinal | O que fazer |
|---|---|
| `já existe a rodada …` | use `--substituir`, ou `--teste` se era só um teste |
| `o Codex abriu arquivos do computador` | faça o login só para medir (README, "Codex limpo") |
| `não deu nenhuma resposta` | confira o login e o limite do plano |
| todas as perguntas trazem o seu nome | escreva as de quem ainda não conhece você |
| nome parecido contado como seu | ponha a outra empresa em `confunde_com` |

## 7. Próximos passos

Ligar outra IA é criar uma função que devolva o texto e as páginas lidas, e somá-la a `MOTORES`. Para atender outras empresas, use uma pasta por cliente com `--pasta`.
