# Playbook: build Get Recommended from scratch

**🇧🇷 [Português](PLAYBOOK.md) · 🇺🇸 [English](PLAYBOOK.en.md) · 🇪🇸 [Español](PLAYBOOK.es.md)**

## 1. What you will build

A program that asks AIs what your customer asks, counts who they recommend and tells you whether what you changed made a difference. It runs on your computer, every week.

```text
negocio.json + perguntas.csv → perguntar → rodadas/ → relatorio → three actions
                                              ↑                       ↓
                                           next week ← mudancas.csv
```

## 2. Before you start

- The program and the skills speak Portuguese.
- Python 3.10 or newer and Claude Code, logged in. Codex is optional.
- Cost: free, apart from the AI subscription you already have. Check the price on the official website.
- Tested on Linux, Python 3.12, on December 29, 2026.

## 3. The finished folder

```text
CLAUDE.md, AGENTS.md     rules the AI reads when it opens the folder
.claude/skills/          the four scripts: ia-comecar, ia-medir, ia-corrigir, ia-contato
kit/ciclo.py             perguntar, relatorio, mudanca, mudancas
kit/ler.py               how much text a bot sees on a page
exemplo/                 made-up bakery and ready-made answers
testes/test_kit.py       33 tests
```

## 4. Steps

### Step 1: the business profile and the questions
🧠 You with the AI. Create `negocio.json` and `perguntas.csv` as in [`exemplo/`](exemplo/). `sites` gets everything that is yours; `confunde_com` gets companies with similar names.

> Interview me, one question at a time, and build negocio.json and perguntas.csv. Most of the questions must not include the company name. Don't fill in anything I don't tell you.

Check: `python3 kit/ciclo.py conferir` → with the example, `Padaria Sol: 5 perguntas (4 sem o seu nome), 2 concorrentes` (Padaria Sol: 5 questions (4 without your name), 2 competitors)

### Step 2: ask and save the pages
🤖 Claude Code. The secret is to request the output as events, because that brings the search pages, not just the text:

```bash
claude -p "<pergunta>" --setting-sources "" --strict-mcp-config --tools "WebSearch,WebFetch" \
  --allowedTools WebSearch WebFetch --no-session-persistence --output-format stream-json --verbose
codex --search exec --skip-git-repo-check --ephemeral -s read-only --json - <<< "<pergunta>"
```

> Write kit/ciclo.py with the perguntar command. Run each question in an empty folder, 3 times per AI. Save the text, the pages read and the error for each answer. If Codex executes a command on the computer, discard the answer. A quick test goes to a different folder. Don't overwrite the day's round without --substituir.

Check: `python3 -m unittest testes.test_kit.LerIAs` → `OK`

### Step 3: count correctly
🤖 Claude Code.

> Write relatorio. The main number uses only questions without the company name. Compare names without accents and as whole words. Compare addresses by domain, not by a piece of text. List the pages cited when the company did not appear, starting with those that came with a competitor, and leave out home pages. Failures don't count. Also show the names the AI highlighted that nobody registered.

Check: `python3 -m unittest testes.test_kit.Marcar testes.test_kit.Resumo` → `OK`

### Step 4: the two-round rule
🤖 Claude Code.

> Write mudanca and mudancas. Compare the last round up to the day of the change with the two most recent ones after it, on the same questions and AIs. Only say "melhorou e se manteve" (improved and held) if both are 10 points or more higher. Fewer than two: "cedo demais" (too early).

Check: `bash exemplo/rodar.sh` → `melhorou e se manteve (0% → 67% → 67%)`

### Step 5: the page reader
🤖 Claude Code. Watch out for tags with no closing tag, such as `<img>` inside `<noscript>`: it can zero out the count for a normal page.

Check: `python3 kit/ler.py https://inema.club` → `✅ … palavras sem JavaScript` (words without JavaScript)

### Step 6: the scripts and the rules
🧠 You with the AI. Copy the four skills and `CLAUDE.md`, and adjust them to your business. The rule that doesn't change: the AI prepares, you publish and send.

Check: open the folder in Claude Code and type `/ia-medir` → it runs the measurement and reads the report.

### Step 7: the first real round
⚙️ `python3 kit/ciclo.py perguntar` and `python3 kit/ciclo.py relatorio`

Check: `relatorios/<data>.html` exists, and the first line says in how many answers you appeared.

## 5. Schedule and follow up

The scheduler template is in the [README](README.en.md#technical-installation). The log is kept in `rodada.log`. `perguntar` exits with 1 when some AI didn't answer anything. To stop, delete the line in `crontab -e`.

## 6. When something goes wrong

| Sign | What to do |
|---|---|
| `já existe a rodada …` (the round already exists) | use `--substituir`, or `--teste` if it was just a test |
| `o Codex abriu arquivos do computador` (Codex opened files on the computer) | set up a login just for measuring (README, "Clean Codex") |
| `não deu nenhuma resposta` (gave no answer at all) | check the login and the plan limit |
| all the questions include your name | write the ones asked by people who don't know you yet |
| a similar name counted as yours | put the other company in `confunde_com` |

## 7. Next steps

Connecting another AI means creating a function that returns the text and the pages read, and adding it to `MOTORES`. To serve other companies, use one folder per client with `--pasta`.
