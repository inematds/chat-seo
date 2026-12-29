# Playbook: building Get Recommended from scratch

**🇧🇷 [Português](PLAYBOOK.md) · 🇺🇸 [English](PLAYBOOK.en.md) · 🇪🇸 [Español](PLAYBOOK.es.md)**

## 1. What you're going to build

A program that asks AIs what your customers ask them, counts who they recommend, and tells you whether what you changed made a difference. It runs on your computer, every week.

```text
negocio.json + perguntas.csv → perguntar → rodadas/ → relatorio → three actions
                                              ↑                       ↓
                                           next week ← mudancas.csv
```

## 2. Before you start

- Python 3.10 or newer, and Claude Code with you logged in. Codex is optional.
- The program and the skills speak Portuguese.
- Cost: free, apart from the AI subscription you already have. Check the price on the official website.
- Tested on Linux, Python 3.12, on December 29, 2026.

## 3. The finished folder

```text
CLAUDE.md, AGENTS.md     rules the AI reads when it opens the folder
.claude/skills/          the four playbooks: ia-comecar, ia-medir, ia-corrigir, ia-contato
kit/ciclo.py             perguntar, relatorio, mudanca, mudancas
kit/ler.py               how much text a bot sees on a page
exemplo/                 made-up bakery and canned answers
testes/test_kit.py       34 tests
```

## 4. Steps

### Step 1: the business profile and the questions
🧠 You with the AI. Create `negocio.json` and `perguntas.csv` like the ones in [`exemplo/`](exemplo/). `sites` gets everything that belongs to you; `confunde_com` gets businesses with similar names.

> Interview me, one question at a time, and build negocio.json and perguntas.csv. Most of the questions must not include the business name. Don't fill in anything I don't tell you.

Check: `python3 kit/ciclo.py conferir` → with the example, `Padaria Sol: 5 perguntas (4 sem o seu nome), 2 concorrentes` (Padaria Sol: 5 questions (4 without your name), 2 competitors)

### Step 2: ask and save the pages
🤖 Claude Code. The secret is to request event output, because it includes the pages from the search, not just the text:

```bash
claude -p "<pergunta>" --setting-sources "" --strict-mcp-config --tools "WebSearch,WebFetch" \
  --allowedTools WebSearch WebFetch --no-session-persistence --output-format stream-json --verbose
codex --search exec --skip-git-repo-check --ephemeral -s read-only --json - <<< "<pergunta>"
```

> Write kit/ciclo.py with the perguntar command. Run each question in an empty folder, 3 times per AI. Save the text, the pages read, and the error for each answer. If Codex runs a command on the computer, discard the answer. A quick test goes to a separate folder. Don't overwrite the day's run without --substituir.

Check: `python3 -m unittest testes.test_kit.LerIAs` → `OK`

### Step 3: count correctly
🤖 Claude Code.

> Write relatorio. The headline number uses only questions without the business name. Compare names ignoring accents and as whole words. Compare addresses by domain, not by a fragment of text. List the pages cited when the business didn't show up, starting with the ones that came with a competitor, and leave out home pages. Failures don't count. Also show the names the AI highlighted that nobody registered.

Check: `python3 -m unittest testes.test_kit.Marcar testes.test_kit.Resumo` → `OK`

### Step 4: the two-run rule
🤖 Claude Code.

> Write mudanca and mudancas. Compare the last run up to the day of the change with the two most recent runs after it, on the same questions and AIs. Only say "melhorou e se manteve" (improved and held) if both are 10 points or more higher. Fewer than two: "cedo demais" (too early).

Check: `bash exemplo/rodar.sh` → `melhorou e se manteve (0% → 67% → 67%)`

### Step 5: the page reader
🤖 Claude Code. Watch out for tags with no closing tag, such as `<img>` inside `<noscript>`: it can zero out the count on a normal page.

Check: `python3 kit/ler.py https://inema.club` → `✅ … palavras sem JavaScript` (words without JavaScript)

### Step 6: the playbooks and the rules
🧠 You with the AI. Copy the four skills and `CLAUDE.md`, and adapt them to your business. The rule that doesn't change: the AI prepares, you publish and send.

Check: open the folder in Claude Code and type `/ia-medir` → it runs the measurement and reads the report.

### Step 7: the first real run
⚙️ `python3 kit/ciclo.py perguntar` and `python3 kit/ciclo.py relatorio`

Check: `relatorios/<data>.html` exists, and the first line says in how many answers you showed up.

## 5. Scheduling and monitoring

The scheduler template is in the [README](README.en.md#technical-installation). The log is kept in `rodada.log`. `perguntar` exits with 1 when any AI didn't answer anything. To stop it, delete the line in `crontab -e`.

## 6. When something goes wrong

| Sign | What to do |
|---|---|
| `já existe a rodada …` (the run already exists) | use `--substituir`, or `--teste` if it was just a test |
| `o Codex abriu arquivos do computador` (Codex opened files on the computer) | set up a login just for measuring (README, "Clean Codex") |
| `não deu nenhuma resposta` (gave no answer at all) | check your login and your plan's limit |
| all the questions include your name | write the ones asked by people who don't know you yet |
| a similar name counted as yours | put the other business in `confunde_com` |

## 7. Next steps

Connecting another AI means creating a function that returns the text and the pages read, and adding it to `MOTORES`. To serve other businesses, use one folder per client with `--pasta`.
