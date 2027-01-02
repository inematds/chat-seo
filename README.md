# Seja Indicado

[![Seja Indicado](guia/assets/banner.jpg)](https://inematds.github.io/chat-seo/guia/)

**🇧🇷 [Português](README.md) · 🇺🇸 [English](README.en.md) · 🇪🇸 [Español](README.es.md)**

## O que é

**Seja Indicado** é um kit grátis para quem tem um negócio e quer saber se a IA diz o seu nome quando um cliente pergunta. Ele faz às IAs as perguntas do seu cliente, conta em quantas respostas você aparece, mostra quem aparece no seu lugar e que páginas a IA leu. Depois ajuda a corrigir: rascunho da sua página, recados para as páginas dos outros e a conferência do que deu resultado. Você precisa da assinatura do Claude Code ou do Codex, IAs que mexem em arquivos e rodam programas com a sua licença.

## 📖 Guia de uso

Guia completo: **https://inematds.github.io/chat-seo/guia/** · Construir do zero: **[PLAYBOOK.md](PLAYBOOK.md)**

🎬 **[Veja em vídeo (4 min)](https://www.youtube.com/watch?v=rKiA0ukn71Y)**

## Peça para a sua IA

Abra o Claude Code ou o Codex numa pasta sua e cole:

```text
Quero saber se as IAs indicam o meu negócio quando um cliente pergunta. Use o kit https://github.com/inematds/chat-seo.
Primeiro leia o README e o CLAUDE.md dele e me explique, em linguagem simples, o que ele faz, o que não promete e o que gasta do meu plano. Não instale nem mude nada antes do meu sim.
Com o meu sim: baixe o kit numa pasta minha, rode os testes e o exemplo da padaria e me mostre o relatório do exemplo.
Depois siga a skill ia-comecar: me entreviste, uma pergunta por vez, e monte a lista de perguntas para eu aprovar. Antes de medir, me diga quantas respostas serão feitas.
No fim, me diga em quantas respostas eu apareci, quem apareceu no meu lugar e qual é a primeira coisa a corrigir. Não publique nem envie nada por mim.
```

## Quanto custa

O guia e o kit são grátis. Para medir, você precisa já ter uma assinatura do Claude Code ou do Codex: confira o preço no site oficial. Não há cobrança por pergunta nem chave de API; a medição gasta o limite de uso do seu plano (10 perguntas, 3 vezes cada, são 30 respostas por IA).

## O que vem no kit

Este kit serve para você descobrir quem a IA indica quando o cliente pergunta e trabalhar para ser um desses nomes. Para isso, você recebe:

**As peças principais**

- **[Medidor](kit/ciclo.py)**: faz as perguntas às IAs, conta quem aparece, aponta nomes que você não cadastrou e guarda as páginas lidas e citadas.
- **[Relatório](kit/ciclo.py)**: mostra o seu número, quem aparece no seu lugar e as páginas para você entrar, em texto e em página para o navegador, com todas as respostas inteiras no fim.
- **[Diário de mudanças](kit/ciclo.py)**: guarda o que você mudou e só dá o resultado depois de duas rodadas.
- **[Leitor de página](kit/ler.py)**: diz quanto texto um robô vê no seu site, sem abrir navegador.

**O que vem junto**

- **[Quatro skills](.claude/skills/)**: `ia-comecar`, `ia-medir`, `ia-corrigir` e `ia-contato`. Skill é um roteiro que a sua IA segue.
- **[Exemplo completo](exemplo/)**: uma padaria inventada, para ver o ciclo inteiro sem gastar IA.
- **[Playbook](PLAYBOOK.md)**: como montar tudo do zero, com os pedidos e as conferências.
- **[Testes automáticos](testes/)**: 34 casos que conferem as contas do kit.

## Kits irmãos

- **[Apareça nas IAs](https://inematds.github.io/kit-apareca-nas-ias/guia/)**: confere se robôs de busca e de IA conseguem entrar no seu site.
- **[Empresa no ChatGPT](https://inematds.github.io/empresa-no-chatgpt/guia/)**: cadastro da empresa na central do ChatGPT.
- **[Presença na IA](https://inematds.github.io/presenca-na-ia/guia/)**: o mesmo assunto como serviço para outras empresas.

---

## Instalação técnica

Pré-requisitos: Python 3.10 ou mais novo (só a biblioteca padrão) e o `claude` ou o `codex` instalado e com login. Testado em Linux, Python 3.12, em 29/12/2026.

```bash
git clone https://github.com/inematds/chat-seo && cd chat-seo
python3 -m unittest discover -s testes      # 34 testes, sem IA e sem internet
bash exemplo/rodar.sh                       # o ciclo inteiro com a padaria inventada
cp exemplo/negocio.json exemplo/perguntas.csv .   # troque pelos seus dados
python3 kit/ciclo.py conferir
python3 kit/ciclo.py perguntar --teste --prioridade alta --vezes 1   # teste rápido
python3 kit/ciclo.py perguntar              # a rodada: cada pergunta 3 vezes no Claude Code
python3 kit/ciclo.py relatorio
```

| Opção de `perguntar` | Para quê |
|---|---|
| `--ias claude,codex` | escolher as IAs (sem a opção, usa o `claude`; se não houver, o `codex`) |
| `--vezes 3` | quantas vezes repetir cada pergunta |
| `--prioridade alta` | só as perguntas mais importantes |
| `--teste` | grava em `testes-rapidos/`, fora da conta |
| `--substituir` | refaz a rodada de hoje |

**Arquivos do seu negócio** (ficam só no seu computador, o `.gitignore` protege): `negocio.json`, `perguntas.csv`, `mudancas.csv`, `rodadas/`, `relatorios/`.

**Codex limpo:** se o seu Codex abrir arquivos do computador antes de responder, a resposta é descartada, porque ele saberia quem você é. Faça um login só para medir: `CODEX_HOME=~/.codex-medir codex login` e rode com `MEDIR_CODEX_HOME=~/.codex-medir`.

**Agendar (Linux, toda segunda às 8h):** o agendador não conhece as pastas dos programas. Veja com `which claude python3` e ponha no `PATH`.

```cron
PATH=/usr/local/bin:/usr/bin:/bin:/home/VOCE/.local/bin
0 8 * * 1 cd /home/VOCE/chat-seo && python3 kit/ciclo.py perguntar >> rodada.log 2>&1; python3 kit/ciclo.py relatorio >> rodada.log 2>&1
```

**Limites:** o Claude Code e o Codex não são o ChatGPT do seu cliente; o número mostra a tendência. Gemini e Perplexity ficam fora desta versão. Melhorar depois de uma mudança não prova que ela foi a causa. Ninguém garante indicação.

## O processo, do início ao fim

🧠 = você com a IA · ⚙️ = programa · 🙋 = você

| # | Passo | Comando | Quem |
|---|---|---|---|
| 1 | Contar o negócio e aprovar as perguntas | `/ia-comecar` | 🧠 |
| 2 | Medir | `python3 kit/ciclo.py perguntar` | ⚙️ |
| 3 | Ler o relatório e escolher até três ações | `/ia-medir` | 🧠 |
| 4 | Conferir se a página é legível | `python3 kit/ler.py <endereço>` | ⚙️ |
| 5 | Preparar a página que responde | `/ia-corrigir` | 🧠 |
| 6 | Preparar os recados | `/ia-contato` | 🧠 |
| 7 | Publicar e enviar | — | 🙋 |
| 8 | Anotar a mudança | `python3 kit/ciclo.py mudanca "…" --perguntas p01` | ⚙️ |
| 9 | Medir na semana seguinte e na outra; ver o que valeu | `python3 kit/ciclo.py mudancas` | ⚙️ |

## Licença

MIT. Tudo aberto e grátis em [inema.club](https://inema.club).
