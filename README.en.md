# Get Recommended

[![Get Recommended](guia/assets/banner-en.jpg)](https://inematds.github.io/chat-seo/guia/en/)

**🇧🇷 [Português](README.md) · 🇺🇸 [English](README.en.md) · 🇪🇸 [Español](README.es.md)**

## What it is

**Get Recommended** is a free kit for business owners who want to know whether AI says their name when a customer asks. It puts your customer's questions to AI assistants, counts how many answers you show up in, and shows who appears instead of you and which pages the AI read. Then it helps you fix things: a draft of your page, messages for other people's pages, and a check of what actually worked. You need a Claude Code or Codex subscription. These are AI tools that work with files and run programs with your permission.

## 📖 User guide

Full guide: **https://inematds.github.io/chat-seo/guia/en/** · Build it from scratch: **[PLAYBOOK.en.md](PLAYBOOK.en.md)**

🎬 **[Watch the video (4 min, in Portuguese)](https://www.youtube.com/watch?v=rKiA0ukn71Y)**

## Ask your AI

Open Claude Code or Codex in a folder of yours and paste:

```text
I want to know whether AI assistants recommend my business when a customer asks. Use the kit at https://github.com/inematds/chat-seo.
First, read its README and CLAUDE.md and explain to me, in plain language, what it does, what it doesn't promise, and how much of my plan it uses. Don't install or change anything before I say yes.
Once I say yes: download the kit into a folder of mine, run the tests and the bakery example, and show me the example report.
Then follow the ia-comecar skill: interview me, one question at a time, and put together the list of questions for me to approve. Before measuring, tell me how many answers will be generated.
At the end, tell me how many answers I appeared in, who appeared instead of me, and what the first thing to fix is. Don't publish or send anything on my behalf.
```

## How much it costs

The guide and the kit are free. To measure, you need to already have a Claude Code or Codex subscription: check the price on the official website. There is no per-question charge and no API key; measuring counts toward your plan's usage limit (10 questions, 3 times each, is 30 answers per AI).

## What's in the kit

This kit helps you find out who AI recommends when a customer asks, and work toward being one of those names. Before you start, note that the program and the skills speak Portuguese. Here is what you get:

**The main pieces**

- **[Meter](kit/ciclo.py)**: asks the AI assistants the questions, counts who appears, points out names you haven't registered, and saves the pages that were read and cited.
- **[Report](kit/ciclo.py)**: shows your number, who appears instead of you, and the pages you should get onto, as text and as a page for the browser, with every answer in full at the end.
- **[Change log](kit/ciclo.py)**: keeps track of what you changed and only gives the result after two rounds.
- **[Page reader](kit/ler.py)**: tells you how much text a bot sees on your website, without opening a browser.

**Also included**

- **[Four skills](.claude/skills/)**: `ia-comecar`, `ia-medir`, `ia-corrigir` and `ia-contato`. A skill is a script that your AI follows.
- **[Complete example](exemplo/)**: a made-up bakery, so you can see the whole cycle without using any AI.
- **[Playbook](PLAYBOOK.en.md)**: how to build everything from scratch, with the prompts and the checks.
- **[Automated tests](testes/)**: 34 cases that check the kit's calculations.

## Sister kits

- **[Show Up in AI](https://inematds.github.io/kit-apareca-nas-ias/guia/en/)**: checks whether search and AI bots can get into your website.
- **[Your Company on ChatGPT](https://inematds.github.io/empresa-no-chatgpt/guia/en/)**: registering your company in ChatGPT's central hub.
- **[AI Presence](https://inematds.github.io/presenca-na-ia/guia/en/)**: the same subject as a service for other companies.

---

## Technical setup

Requirements: Python 3.10 or newer (standard library only) and `claude` or `codex` installed and logged in. Tested on Linux, Python 3.12, on December 29, 2026.

```bash
git clone https://github.com/inematds/chat-seo && cd chat-seo
python3 -m unittest discover -s testes      # 34 tests, no AI and no internet
bash exemplo/rodar.sh                       # the whole cycle with the made-up bakery
cp exemplo/negocio.json exemplo/perguntas.csv .   # replace with your own data
python3 kit/ciclo.py conferir
python3 kit/ciclo.py perguntar --teste --prioridade alta --vezes 1   # quick test
python3 kit/ciclo.py perguntar              # the round: each question 3 times in Claude Code
python3 kit/ciclo.py relatorio
```

| `perguntar` option | What it's for |
|---|---|
| `--ias claude,codex` | choose the AI assistants (without this option, it uses `claude`; if that isn't available, `codex`) |
| `--vezes 3` | how many times to repeat each question |
| `--prioridade alta` | only the most important questions |
| `--teste` | saves to `testes-rapidos/`, not counted |
| `--substituir` | redoes today's round |

**Your business files** (they stay only on your computer, protected by `.gitignore`): `negocio.json`, `perguntas.csv`, `mudancas.csv`, `rodadas/`, `relatorios/`.

**Clean Codex:** if your Codex opens files on your computer before answering, the answer is discarded, because it would know who you are. Create a separate login just for measuring: `CODEX_HOME=~/.codex-medir codex login` and run with `MEDIR_CODEX_HOME=~/.codex-medir`.

**Scheduling (Linux, every Monday at 8 a.m.):** the scheduler doesn't know where your programs are. Check with `which claude python3` and add those folders to `PATH`.

```cron
PATH=/usr/local/bin:/usr/bin:/bin:/home/VOCE/.local/bin
0 8 * * 1 cd /home/VOCE/chat-seo && python3 kit/ciclo.py perguntar >> rodada.log 2>&1; python3 kit/ciclo.py relatorio >> rodada.log 2>&1
```

**Limitations:** Claude Code and Codex are not your customer's ChatGPT; the number shows the trend. Gemini and Perplexity are not included in this version. Improvement after a change doesn't prove the change caused it. Nobody can guarantee a recommendation.

## The process, from start to finish

🧠 = you with the AI · ⚙️ = program · 🙋 = you

| # | Step | Command | Who |
|---|---|---|---|
| 1 | Describe your business and approve the questions | `/ia-comecar` | 🧠 |
| 2 | Measure | `python3 kit/ciclo.py perguntar` | ⚙️ |
| 3 | Read the report and pick up to three actions | `/ia-medir` | 🧠 |
| 4 | Check whether your page is readable | `python3 kit/ler.py <address>` | ⚙️ |
| 5 | Prepare the page that answers the question | `/ia-corrigir` | 🧠 |
| 6 | Prepare the messages | `/ia-contato` | 🧠 |
| 7 | Publish and send | — | 🙋 |
| 8 | Log the change | `python3 kit/ciclo.py mudanca "…" --perguntas p01` | ⚙️ |
| 9 | Measure the following week and the one after; see what worked | `python3 kit/ciclo.py mudancas` | ⚙️ |

## License

MIT. Everything is open and free at [inema.club](https://inema.club).
