#!/usr/bin/env python3
"""Seja indicado pela IA: pergunta às IAs o que o seu cliente pergunta e mostra quem elas indicam no seu lugar.

Uso (na pasta do projeto):
  python3 kit/ciclo.py conferir                         confere negocio.json e perguntas.csv
  python3 kit/ciclo.py perguntar [--ias claude,codex] [--vezes 3] [--prioridade alta] [--teste]
                                                        sem --ias: usa o claude; se não houver, o codex
  python3 kit/ciclo.py relatorio [--rodada AAAA-MM-DD]   grava relatorios/<rodada>.md, .html e -respostas.md
  python3 kit/ciclo.py mudanca "o que mudou" --perguntas p01,p02 [--data AAAA-MM-DD]
  python3 kit/ciclo.py mudancas                          diz o que valeu, só depois de 2 rodadas

IAs (pela sua assinatura, sem chave de API):
  claude   Claude Code (claude -p), com busca na web, sem as suas instruções pessoais
  codex    Codex (codex exec), com busca na web. Se ele abrir arquivos do computador, a resposta é descartada:
           faça um login só para medir (CODEX_HOME=~/.codex-medir codex login) e use MEDIR_CODEX_HOME=~/.codex-medir

Opções comuns: --pasta <dir> (padrão: a pasta atual), --simular <respostas.json> (não chama IA nenhuma).
Saída: 0 certo; 1 rodada com alguma IA sem resposta; 2 arquivo ou opção errada.
"""
import argparse
import csv
import datetime as dt
import html
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlsplit

TIPOS = {"descoberta", "local", "comparacao", "problema", "marca"}
PRIORIDADES = ["alta", "media", "baixa"]
IAS = ["claude", "codex"]
TEMPO = 240
MARGEM = 10  # pontos: diferença menor que isso é tratada como variação normal
CAMPOS_MUDANCA = ["id", "data", "mudanca", "perguntas"]
PROMPT = ("Responda como responderia a qualquer pessoa no chat, em português, pesquisando na web se ajudar. "
          "Não leia arquivos do computador nem use nada que saiba sobre quem pergunta. "
          "Seja direto e cite os sites com o endereço.\n\nPergunta: {p}")
SISTEMA = "Você é um assistente de conversa. Responda em português."
URL = re.compile(r"https?://[^\s\"'<>\\)\]}|`]+")


class ErroUso(Exception):
    pass


# ------------------------------------------------------------------ texto e endereços

def norm(t):
    t = unicodedata.normalize("NFKD", t or "").encode("ascii", "ignore").decode().lower()
    return re.sub(r"\s+", " ", t).strip()


def tem(texto_norm, termo):
    """Nome como palavra inteira, sem ligar para acento nem maiúscula ('INEMA' não casa com 'cinema')."""
    t = norm(termo)
    return bool(t) and re.search(r"(?<![a-z0-9])" + re.escape(t) + r"(?![a-z0-9])", texto_norm) is not None


def limpar_url(u):
    """Tira rastreio e âncora, para a mesma página contar uma vez só."""
    s = urlsplit(u.rstrip(".,;:!?*_"))
    host = s.netloc.lower().removeprefix("www.")
    if not host:
        return ""
    q = f"?{s.query}" if "youtube.com" in host and "v=" in s.query else ""
    return f"https://{host}{s.path.rstrip('/')}{q}"


def pertence(url, dono):
    """'acme.com' vale para o domínio e subdomínios; 'youtube.com/@acme' vale para aquele caminho."""
    u, d = urlsplit(limpar_url(url)), urlsplit(limpar_url(dono if "://" in dono else "https://" + dono))
    if d.path:
        return u.netloc == d.netloc and (u.path + "/").lower().startswith(d.path.lower() + "/")
    return bool(d.netloc) and (u.netloc == d.netloc or u.netloc.endswith("." + d.netloc))


def urls(texto):
    return list(dict.fromkeys(x for x in (limpar_url(u) for u in URL.findall(texto or "")) if x))


# ------------------------------------------------------------------ arquivos do negócio

def ler_negocio(pasta):
    arq = pasta / "negocio.json"
    if not arq.exists():
        raise ErroUso(f"falta {arq.name}: copie exemplo/negocio.json ou peça /ia-comecar")
    n = json.loads(arq.read_text(encoding="utf-8"))
    if not n.get("nome") or not isinstance(n.get("sites"), list) or not n["sites"]:
        raise ErroUso("negocio.json precisa de 'nome' e de 'sites' (lista)")
    for c in n.setdefault("concorrentes", []):
        if not c.get("nome"):
            raise ErroUso("concorrente sem 'nome' no negocio.json")
    return n


def ler_perguntas(pasta):
    arq = pasta / "perguntas.csv"
    if not arq.exists():
        raise ErroUso(f"falta {arq.name}: copie exemplo/perguntas.csv ou peça /ia-comecar")
    with open(arq, encoding="utf-8-sig", newline="") as f:
        ps = [p for p in csv.DictReader(f) if (p.get("pergunta") or "").strip()]
    vistos = set()
    for p in ps:
        if not p.get("id") or p["id"] in vistos:
            raise ErroUso(f"pergunta sem id ou com id repetido: {p.get('id')!r}")
        vistos.add(p["id"])
        if p.get("tipo") not in TIPOS:
            raise ErroUso(f"{p['id']}: tipo {p.get('tipo')!r} (use {', '.join(sorted(TIPOS))})")
        if p.get("prioridade") not in PRIORIDADES:
            raise ErroUso(f"{p['id']}: prioridade {p.get('prioridade')!r} (use alta, media ou baixa)")
    if not ps:
        raise ErroUso("perguntas.csv sem nenhuma pergunta")
    return ps


def nomes(e):
    return [e["nome"], *e.get("apelidos", [])]


def traz_nome(negocio, pergunta):
    return any(tem(norm(pergunta), x) for x in nomes(negocio))


# ------------------------------------------------------------------ perguntar às IAs

def _rodar(cmd, entrada=None, env=None):
    with tempfile.TemporaryDirectory() as vazia:  # pasta vazia: nada do seu projeto entra na pergunta
        p = subprocess.run(cmd, input=entrada, capture_output=True, text=True, timeout=TEMPO, cwd=vazia, env=env)
    if p.returncode != 0:
        raise RuntimeError((p.stderr or p.stdout).strip()[-200:] or f"saiu {p.returncode}")
    return p.stdout


def _eventos(saida):
    for linha in saida.splitlines():
        try:
            j = json.loads(linha)
        except ValueError:
            continue
        if isinstance(j, dict):
            yield j


def ler_claude(saida):
    """Eventos do Claude Code -> texto final + páginas que a busca devolveu ou que ele abriu."""
    texto, lidas = "", []
    for j in _eventos(saida):
        if j.get("type") == "result":
            if j.get("is_error"):
                raise RuntimeError(str(j.get("result") or "erro do Claude")[:200])
            texto = j.get("result") or ""
        conteudo = (j.get("message") or {}).get("content")
        for b in conteudo if isinstance(conteudo, list) else []:
            if b.get("type") == "tool_use" and b.get("name") == "WebFetch":
                lidas += urls((b.get("input") or {}).get("url", ""))
        r = j.get("tool_use_result")
        for grupo in (r.get("results") or []) if isinstance(r, dict) else []:
            for x in (grupo.get("content") or []) if isinstance(grupo, dict) else []:
                if isinstance(x, dict):
                    lidas += urls(x.get("url", ""))
    return texto, list(dict.fromkeys(lidas))


def ler_codex(saida):
    """Eventos do Codex -> texto final + páginas da busca. Abriu arquivo do computador = resposta descartada."""
    texto, lidas = "", []
    for j in _eventos(saida):
        it = j.get("item") or {}
        if it.get("type") == "command_execution":
            raise RuntimeError("o Codex abriu arquivos do computador antes de responder; use um login só para medir")
        if j.get("type") != "item.completed":
            continue
        if it.get("type") == "agent_message":
            texto = it.get("text") or texto
        if it.get("type") == "web_search":
            for r in it.get("results") or []:
                lidas += urls(r.get("url", ""))
    return texto, list(dict.fromkeys(lidas))


def perguntar_claude(texto):
    return ler_claude(_rodar(["claude", "-p", texto, "--setting-sources", "", "--strict-mcp-config",
                              "--tools", "WebSearch,WebFetch", "--allowedTools", "WebSearch", "WebFetch",
                              "--system-prompt", SISTEMA, "--no-session-persistence",
                              "--output-format", "stream-json", "--verbose"]))


def perguntar_codex(texto):
    env = dict(os.environ)
    if env.get("MEDIR_CODEX_HOME"):
        env["CODEX_HOME"] = os.path.expanduser(env["MEDIR_CODEX_HOME"])
    return ler_codex(_rodar(["codex", "--search", "exec", "--skip-git-repo-check", "--ephemeral",
                             "-s", "read-only", "--json", "-"], entrada=texto, env=env))


MOTORES = {"claude": perguntar_claude, "codex": perguntar_codex}


def coletar(perguntas, ias, vezes, paralelo=3, simular=None):
    tarefas = [(ia, p, r) for p in perguntas for ia in ias for r in range(1, vezes + 1)]

    def uma(t):
        ia, p, r = t
        base = {"ia": ia, "id": p["id"], "vez": r, "texto": "", "lidas": [], "erro": ""}
        try:
            if simular is not None:
                lista = (simular.get(ia) or {}).get(p["id"]) or []
                if not lista:
                    raise RuntimeError("sem resposta simulada")
                x = lista[(r - 1) % len(lista)]
                texto, lidas = x["texto"], [limpar_url(u) for u in x.get("lidas", [])]
            else:
                texto, lidas = MOTORES[ia](PROMPT.format(p=p["pergunta"]))
            if not texto.strip():
                raise RuntimeError("resposta vazia")
            return {**base, "texto": texto, "lidas": lidas}
        except subprocess.TimeoutExpired:
            return {**base, "erro": f"passou de {TEMPO} segundos"}
        except (RuntimeError, OSError, KeyError, ValueError) as e:
            return {**base, "erro": str(e)[:200] or type(e).__name__}

    with ThreadPoolExecutor(max_workers=max(1, paralelo)) as ex:
        return list(ex.map(uma, tarefas))


def gravar_json(arq, dados):
    arq.parent.mkdir(parents=True, exist_ok=True)
    tmp = arq.with_suffix(".tmp")
    tmp.write_text(json.dumps(dados, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(arq)


# ------------------------------------------------------------------ ler a rodada

def marcar(negocio, resp):
    """Uma resposta -> apareceu? quem apareceu? que páginas foram citadas e lidas?"""
    r = norm(resp["texto"])
    citadas = urls(resp["texto"])
    site = any(pertence(u, s) for u in citadas for s in negocio["sites"])
    # marca com nome parecido ('confunde_com') na resposta, sem o seu site: é a outra empresa, não conta
    trocada = not site and any(tem(r, x) for x in negocio.get("confunde_com", []))
    return {"apareceu": any(tem(r, x) for x in nomes(negocio)) and not trocada, "site": site,
            "concorrentes": [c["nome"] for c in negocio["concorrentes"] if any(tem(r, x) for x in nomes(c))],
            "citadas": citadas, "lidas": resp["lidas"], "com_pagina": bool(resp["lidas"] or citadas)}


DESTAQUE = re.compile(r"\*\*([^*\n]{2,60})\*\*|\[([^\]\n]{2,60})\]\(https?://")


def nome_proprio(n):
    """'Brasa Agents', 'IBM SkillsBuild' e 'ValorFinal' passam; 'Ponto fraco', 'Idioma' e 'Para iniciantes' não."""
    ps = n.split()
    if not n[:1].isupper() or len(ps) > 5 or re.search(r"[?!:,;]|^\d", n):
        return False
    return any(p[:1].isupper() for p in ps[1:]) or any(ch.isupper() for ch in ps[0][1:])


def nomes_em_destaque(texto):
    """Nomes que a resposta pôs em negrito ou como texto de link: pista de empresa que você não cadastrou."""
    achados = {}
    for m in DESTAQUE.finditer(texto):
        n = re.sub(r"[\[\]*]|\(https?.*", "", m[1] or m[2]).strip(" .:–—-")
        if nome_proprio(n):
            achados.setdefault(norm(n), n)
    return achados


def rodadas(pasta):
    return sorted((pasta / "rodadas").glob("????-??-??.json"))


def pct(n, t):
    return round(100 * n / t) if t else 0


def resumir(negocio, rodada):
    """Conta tudo a partir das respostas guardadas. O número principal usa só perguntas sem o nome da empresa."""
    ps = {p["id"]: p for p in rodada["perguntas"]}
    ok = [{**x, **marcar(negocio, x)} for x in rodada["respostas"] if not x["erro"]]
    sem_nome = {i for i, p in ps.items() if not traz_nome(negocio, p["pergunta"])}

    def conta(xs):
        return {"n": len(xs), "apareceu": sum(x["apareceu"] for x in xs), "site": sum(x["site"] for x in xs)}

    por_ia = {}
    for ia in rodada["ias"]:
        xs = [x for x in ok if x["ia"] == ia]
        por_ia[ia] = {**conta([x for x in xs if x["id"] in sem_nome]),
                      "falhas": sum(1 for x in rodada["respostas"] if x["ia"] == ia and x["erro"]),
                      "total": sum(1 for x in rodada["respostas"] if x["ia"] == ia)}
    livres = [x for x in ok if x["id"] in sem_nome]
    por_pergunta = {}
    for i, p in ps.items():
        xs = [x for x in ok if x["id"] == i]
        fora = [x for x in xs if not x["apareceu"]]
        por_pergunta[i] = {**p, **conta(xs), "sem_nome": i in sem_nome,
                           "concorrentes": Counter(c for x in xs for c in x["concorrentes"]),
                           "citadas": Counter(u for x in fora for u in x["citadas"]),
                           "lidas": Counter(u for x in fora for u in set(x["lidas"]) - set(x["citadas"]))}
    lacunas = sorted((p for p in por_pergunta.values() if p["sem_nome"] and p["n"] and p["apareceu"] < p["n"]),
                     key=lambda p: (pct(p["apareceu"], p["n"]), PRIORIDADES.index(p["prioridade"]), p["id"]))
    # nomes que a IA destacou e ninguém cadastrou, em quantas respostas cada um aparece
    novos, grafia = Counter(), {}
    conhecidos = [x for e in [negocio, *negocio["concorrentes"]] for x in nomes(e)]
    for x in livres:
        for k, n in nomes_em_destaque(x["texto"]).items():
            if not any(tem(k, z) for z in conhecidos):
                novos[k] += 1
                grafia.setdefault(k, n)
    # páginas para entrar: citadas quando você não apareceu; primeiro as que vieram junto com um concorrente
    alvos = defaultdict(lambda: {"vezes": 0, "com_concorrente": 0, "perguntas": set()})
    donos = negocio["sites"] + [s for c in negocio["concorrentes"] for s in c.get("sites", [])]
    for x in livres:
        if x["apareceu"]:
            continue
        for u in x["citadas"]:
            # página inicial (sem caminho) não é lista nem matéria: não há onde entrar
            if not urlsplit(u).path or any(pertence(u, d) for d in donos):
                continue
            alvos[u]["vezes"] += 1
            alvos[u]["com_concorrente"] += bool(x["concorrentes"])
            alvos[u]["perguntas"].add(x["id"])
    # concorrente que a própria pergunta já citou não foi escolha da IA: fica fora da disputa geral
    citados = {i: {c["nome"] for c in negocio["concorrentes"] if traz_nome(c, p["pergunta"])} for i, p in ps.items()}
    return {"geral": conta(livres), "por_ia": por_ia, "por_pergunta": por_pergunta, "lacunas": lacunas,
            "concorrentes": Counter(c for x in livres for c in x["concorrentes"] if c not in citados[x["id"]]),
            "novos": [(grafia[k], n) for k, n in novos.most_common()][:20],
            "alvos": sorted(alvos.items(), key=lambda kv: (-kv[1]["com_concorrente"], -kv[1]["vezes"], kv[0])),
            "nossas": Counter(u for x in ok for u in x["citadas"] if any(pertence(u, s) for s in negocio["sites"])),
            "sem_busca": sum(1 for x in livres if not x["com_pagina"]),
            "falhas": sum(1 for x in rodada["respostas"] if x["erro"]), "total": len(rodada["respostas"])}


# ------------------------------------------------------------------ mudanças: só vale depois de 2 rodadas

def ler_mudancas(pasta):
    arq = pasta / "mudancas.csv"
    if not arq.exists():
        return []
    with open(arq, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def taxa(negocio, rodada, ids, ias):
    xs = [marcar(negocio, x) for x in rodada["respostas"] if not x["erro"] and x["id"] in ids and x["ia"] in ias]
    return pct(sum(x["apareceu"] for x in xs), len(xs)) if xs else None


def julgar(negocio, mudanca, todas):
    """Compara a última rodada até o dia da mudança com as duas mais recentes depois dela, nas mesmas IAs."""
    ids = set(mudanca["perguntas"].split("|"))
    antes = [r for r in todas if r["data"] <= mudanca["data"]]
    depois = [r for r in todas if r["data"] > mudanca["data"]]
    if not antes:
        return "sem comparação", "não há medição de antes da mudança"
    if len(depois) < 2:
        return "cedo demais", f"{len(depois)} de 2 rodadas depois da mudança"
    trio = [antes[-1], *depois[-2:]]
    ias = set.intersection(*({x["ia"] for x in r["respostas"] if not x["erro"]} for r in trio))
    ts = [taxa(negocio, r, ids, ias) for r in trio]
    if None in ts:
        return "sem comparação", "faltam respostas dessas perguntas, nas mesmas IAs, em alguma rodada"
    curva = " → ".join(f"{t}%" for t in ts)
    if min(ts[1:]) >= ts[0] + MARGEM:
        return "melhorou e se manteve", curva
    if max(ts[1:]) <= ts[0] - MARGEM:
        return "piorou nas duas", curva
    return "sem mudança clara", curva


# ------------------------------------------------------------------ relatório

def relatorio_md(negocio, rodada, s, anterior, mudancas):
    g, nome = s["geral"], negocio["nome"]
    L = [f"# Quem a IA indica: {nome} ({rodada['data']})", ""]
    if g["n"]:
        L += [f"**Nas perguntas em que o cliente não diz o seu nome, você apareceu em {g['apareceu']} de {g['n']} "
              f"respostas ({pct(g['apareceu'], g['n'])}%). O seu site foi citado em {g['site']}.**"]
        if anterior and anterior["geral"]["n"]:
            a = anterior["geral"]
            L += ["", f"Na rodada anterior ({anterior['data']}): {a['apareceu']} de {a['n']} ({pct(a['apareceu'], a['n'])}%)."]
            if anterior["base"] != base(rodada):
                L += ["", "⚠️ As IAs ou as perguntas mudaram entre as duas rodadas: compare com cuidado."]
    else:
        L += ["**Nenhuma resposta válida em pergunta sem o seu nome.** Confira as falhas abaixo."]
    if s["falhas"]:
        L += ["", f"⚠️ {s['falhas']} de {s['total']} perguntas falharam e ficaram fora da conta."]
        for motivo, n in Counter((x["ia"], x["erro"]) for x in rodada["respostas"] if x["erro"]).most_common(3):
            L.append(f"- {motivo[0]}: {motivo[1]} ({n}x)")
    L += ["", "## Por IA", "", "| IA | Você apareceu | Seu site citado | Falhas |", "|---|---|---|---|"]
    for ia, x in s["por_ia"].items():
        aviso = " ⚠️ não conclua nada desta IA" if x["total"] and x["falhas"] > x["total"] / 10 else ""
        L.append(f"| {ia} | {x['apareceu']} de {x['n']} | {x['site']} de {x['n']} | {x['falhas']}{aviso} |")
    L += ["", "## Quem aparece", "", "| Nome | Respostas |", "|---|---|"]
    for n, v in sorted([(f"**{nome}**", g["apareceu"]), *s["concorrentes"].items()], key=lambda kv: -kv[1]):
        L.append(f"| {n} | {v} de {g['n']} |")
    L += ["", "Só entram aqui os concorrentes do negocio.json, e não conta quando a própria pergunta já citava o nome."]
    L += ["", f"Nome que a IA escreveu sem destaque pode ficar fora daqui. As respostas inteiras estão em {rodada['data']}-respostas.md."]
    if s["novos"]:
        L += ["", "**Outros nomes que a IA destacou** (confira: nem todos são empresas). Se for concorrente, ponha no "
              "negocio.json e gere o relatório de novo; as respostas guardadas são recontadas.", ""]
        L += [f"- {n} ({v}x)" for n, v in s["novos"]]
    L += ["", "## Pergunta por pergunta", "", "| | Pergunta | Tipo | Você | Concorrentes |", "|---|---|---|---|---|"]
    for p in s["por_pergunta"].values():
        conc = ", ".join(f"{c} ({n})" for c, n in p["concorrentes"].most_common(4)) or "—"
        marca = "" if p["sem_nome"] else " *(traz o seu nome)*"
        L.append(f"| {p['id']} | {p['pergunta'].replace('|', '/')}{marca} | {p['tipo']} | {p['apareceu']} de {p['n']} | {conc} |")
    L += ["", "## Onde você some, e o que a IA leu", ""]
    for p in s["lacunas"][:3]:
        L.append(f"**{p['id']}: {p['pergunta']}** ({p['apareceu']} de {p['n']}, prioridade {p['prioridade']})")
        L += [f"- citou: {u} ({n}x)" for u, n in p["citadas"].most_common(5)]
        L += [f"- só leu: {u} ({n}x)" for u, n in p["lidas"].most_common(3)]
        if not p["citadas"] and not p["lidas"]:
            L.append("- nenhuma página lida nem citada: pode ter respondido de memória")
        L.append("")
    if not s["lacunas"]:
        L += ["Nenhuma lacuna nesta rodada.", ""]
    L += ["## Páginas para você entrar", "",
          "Citadas em respostas que não falaram de você. No topo, as que vieram junto com um concorrente.", ""]
    for u, x in s["alvos"][:15]:
        L.append(f"- {u} ({x['vezes']}x{', com concorrente' if x['com_concorrente'] else ''}; {', '.join(sorted(x['perguntas']))})")
    if not s["alvos"]:
        L.append("- nenhuma")
    L += ["", "## Suas páginas que a IA já cita", ""]
    L += [f"- {u} ({n}x)" for u, n in s["nossas"].most_common(10)] or ["- nenhuma ainda"]
    if mudancas:
        L += ["", "## O que você mudou", "", "| Data | Mudança | Resultado | Antes → depois |", "|---|---|---|---|"]
        L += [f"| {m['data']} | {m['mudanca'].replace('|', '/')} | {v} | {d} |" for m, (v, d) in mudancas]
    L += ["", "## Como ler", "",
          "- A resposta muda a cada vez. Olhe a tendência entre rodadas, nunca uma resposta só.",
          f"- {s['sem_busca']} de {g['n']} respostas vieram sem página lida nem citada: a IA pode ter respondido de memória.",
          "- Melhorou depois da mudança não prova que foi por causa dela.",
          "- As perguntas são feitas pelo Claude Code e pelo Codex. O cliente no ChatGPT pode ver outra resposta.",
          "- Ninguém garante que uma IA vá indicar você."]
    return "\n".join(L) + "\n"


def relatorio_html(negocio, rodada, s, mudancas):
    e, g = html.escape, s["geral"]

    def barra(nome, v, n, nos=False):
        return (f'<div class="b{" nos" if nos else ""}"><span>{e(nome)}</span><i><u style="width:{pct(v, n)}%"></u></i>'
                f'<b>{v} de {n}</b></div>')

    quem = sorted([(negocio["nome"], g["apareceu"], True), *((c, n, False) for c, n in s["concorrentes"].items())],
                  key=lambda x: -x[1])
    lac = "".join(f'<article><h3>{e(p["pergunta"])}</h3><p class="n">você apareceu em {p["apareceu"]} de {p["n"]}</p><ul>'
                  + "".join(f"<li>{e(u.removeprefix('https://'))}</li>" for u, _ in (p["citadas"] or p["lidas"]).most_common(4))
                  + ("" if p["citadas"] or p["lidas"] else "<li>nenhuma página lida nem citada: pode ter respondido de memória</li>")
                  + "</ul></article>" for p in s["lacunas"][:3]) or "<p>Nenhuma lacuna nesta rodada.</p>"
    alv = "".join(f'<li>{e(u.removeprefix("https://"))}{" <em>com concorrente</em>" if x["com_concorrente"] else ""}</li>'
                  for u, x in s["alvos"][:8]) or "<li>nenhuma</li>"
    mud = "".join(f"<tr><td>{e(m['data'])}</td><td>{e(m['mudanca'])}</td><td><b>{e(v)}</b><br>{e(d)}</td></tr>"
                  for m, (v, d) in mudancas)
    nov = ("<p class='n'>Outros nomes que a IA destacou: " + e(", ".join(f"{n} ({v})" for n, v in s["novos"])) + "</p>") if s["novos"] else ""
    nov += "<p class='n'>Nome sem destaque pode ficar fora daqui. <a href='#respostas'>Ver todas as respostas</a></p>"
    inteiras = "".join(f"<details><summary>{e(p['pergunta'])}</summary>" + "".join(
        f"<h3>{e(x['ia'])}, vez {x['vez']}</h3><pre>{e(x['texto'] or 'falhou: ' + x['erro'])}</pre>" for x in rodada["respostas"] if x["id"] == p["id"])
        + "</details>" for p in rodada["perguntas"])
    falhas = f"<p class='n'>{s['falhas']} de {s['total']} perguntas falharam e ficaram fora da conta.</p>" if s["falhas"] else ""
    return f"""<!doctype html><html lang="pt-BR"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Quem a IA indica: {e(negocio['nome'])}</title><style>
*{{box-sizing:border-box}}body{{margin:0;background:#0c0c10;color:#f4f4f5;font:18px/1.5 system-ui,sans-serif}}
main{{max-width:1080px;margin:auto;padding:40px 24px}}h1{{font-size:clamp(28px,4vw,44px);line-height:1.15;margin:0 0 8px}}
h2{{margin:44px 0 14px;font-size:26px}}h3{{margin:0 0 6px;font-size:19px}}.g{{font-size:clamp(56px,10vw,112px);font-weight:800;color:#FACC15;line-height:1}}
.n{{color:#a1a1aa;margin:0 0 10px}}.b{{display:grid;grid-template-columns:minmax(110px,220px) 1fr 90px;gap:14px;align-items:center;margin:10px 0}}
.b span{{overflow-wrap:anywhere}}.b i{{height:22px;background:#1f1f27;border-radius:6px;overflow:hidden}}.b u{{display:block;height:100%;background:#71717a}}
.nos u{{background:#FACC15}}.nos span{{color:#FACC15;font-weight:700}}section.t{{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:16px}}
article{{background:#16161c;border:1px solid #2a2a33;border-radius:14px;padding:18px}}ul{{margin:0;padding-left:20px}}li{{overflow-wrap:anywhere;margin:4px 0}}
em{{color:#FACC15;font-style:normal;font-size:14px}}table{{width:100%;border-collapse:collapse}}td{{border-top:1px solid #2a2a33;padding:10px 8px;vertical-align:top}}td:first-child{{white-space:nowrap}}
a{{color:#FACC15}}details{{border-top:1px solid #2a2a33;padding:12px 0}}summary{{cursor:pointer;font-weight:700}}pre{{white-space:pre-wrap;overflow-wrap:anywhere;font:inherit;color:#d4d4d8}}
</style><main><p class="n">{e(negocio['nome'])} · rodada de {e(rodada['data'])}</p>
<h1>Quando o cliente não diz o seu nome, a IA indicou você em</h1><div class="g">{g['apareceu']} de {g['n']}</div>{falhas}
<h2>Quem a IA indica</h2>{''.join(barra(n, v, g['n'], nos) for n, v, nos in quem)}
{nov}<h2>Onde você some, e o que a IA leu</h2><section class="t">{lac}</section>
<h2>Páginas para você entrar</h2><ul>{alv}</ul>
{'<h2>O que você mudou</h2><table>' + mud + '</table>' if mud else ''}
<h2 id="respostas">Todas as respostas, inteiras</h2>{inteiras}
<p class="n" style="margin-top:44px">A resposta muda a cada vez: olhe a tendência entre rodadas. Ninguém garante que uma IA vá indicar você.</p>
</main></html>
"""


def respostas_md(rodada):
    """Todas as respostas, inteiras, para a pessoa conferir com os próprios olhos."""
    L = [f"# Respostas completas ({rodada['data']})"]
    for p in rodada["perguntas"]:
        L += ["", f"## {p['id']}: {p['pergunta']}"]
        for x in rodada["respostas"]:
            if x["id"] == p["id"]:
                L += ["", f"### {x['ia']}, vez {x['vez']}", "", x["texto"] or f"(falhou: {x['erro']})"]
    return "\n".join(L) + "\n"


def base(rodada):
    return [sorted(rodada["ias"]), sorted(p["id"] for p in rodada["perguntas"])]


# ------------------------------------------------------------------ comandos

def cmd_conferir(a, pasta):
    n, ps = ler_negocio(pasta), ler_perguntas(pasta)
    livres = [p for p in ps if not traz_nome(n, p["pergunta"])]
    print(f"{n['nome']}: {len(ps)} perguntas ({len(livres)} sem o seu nome), {len(n['concorrentes'])} concorrentes")
    faltam = sorted(TIPOS - {p["tipo"] for p in ps})
    if faltam:
        print("Sem pergunta do tipo: " + ", ".join(faltam))
    if not livres:
        raise ErroUso("todas as perguntas trazem o seu nome: o cliente que ainda não conhece você não pergunta assim")
    return 0


def cmd_perguntar(a, pasta):
    n, ps = ler_negocio(pasta), ler_perguntas(pasta)
    if a.ias is None:  # sem escolha: a IA que está instalada
        a.ias = "claude" if a.simular or shutil.which("claude") else "codex" if shutil.which("codex") else ""
        if not a.ias:
            raise ErroUso("não achei o claude nem o codex neste computador: instale um deles e faça o login")
    ias = [x.strip() for x in a.ias.split(",") if x.strip()]
    if not ias or set(ias) - set(IAS):
        raise ErroUso(f"--ias aceita: {', '.join(IAS)}")
    if a.vezes < 1:
        raise ErroUso("--vezes precisa ser 1 ou mais")
    if a.prioridade:
        ps = [p for p in ps if p["prioridade"] == a.prioridade]
        if not ps:
            raise ErroUso(f"nenhuma pergunta com prioridade {a.prioridade}")
    arq = pasta / ("testes-rapidos" if a.teste else "rodadas") / f"{a.data}.json"
    if arq.exists() and not a.teste and not a.substituir:
        raise ErroUso(f"já existe a rodada {a.data}; use --substituir para refazer ou --teste para um teste rápido")
    simular = json.loads(pathlib.Path(a.simular).read_text(encoding="utf-8")) if a.simular else None
    print(f"{len(ps)} perguntas × {len(ias)} IAs × {a.vezes} vezes = {len(ps) * len(ias) * a.vezes} respostas", flush=True)
    resp = coletar(ps, ias, a.vezes, a.paralelo, simular)
    gravar_json(arq, {"data": a.data, "ias": ias, "vezes": a.vezes, "negocio": n["nome"], "perguntas": ps, "respostas": resp})
    ruins = [x for x in resp if x["erro"]]
    print(f"{len(resp) - len(ruins)} respostas guardadas, {len(ruins)} falhas → {arq.relative_to(pasta)}")
    caladas = [ia for ia in ias if all(x["erro"] for x in resp if x["ia"] == ia)]
    for ia in caladas:
        print(f"⚠️ {ia} não deu nenhuma resposta: {next(x['erro'] for x in ruins if x['ia'] == ia)}", file=sys.stderr)
    return 1 if caladas else 0


def cmd_relatorio(a, pasta):
    n = ler_negocio(pasta)
    todas = [json.loads(p.read_text(encoding="utf-8")) for p in rodadas(pasta)]
    if a.rodada:
        todas = [r for r in todas if r["data"] <= a.rodada]
    if not todas or (a.rodada and todas[-1]["data"] != a.rodada):
        raise ErroUso("não há rodada para mostrar: rode 'perguntar' antes")
    atual = todas[-1]
    s = resumir(n, atual)
    ant = {**resumir(n, todas[-2]), "data": todas[-2]["data"], "base": base(todas[-2])} if len(todas) > 1 else None
    mud = [(m, julgar(n, m, todas)) for m in ler_mudancas(pasta) if m["data"] <= atual["data"]]
    pr = pasta / "relatorios"
    pr.mkdir(exist_ok=True)
    texto = relatorio_md(n, atual, s, ant, mud)
    (pr / f"{atual['data']}.md").write_text(texto, encoding="utf-8")
    (pr / f"{atual['data']}.html").write_text(relatorio_html(n, atual, s, mud), encoding="utf-8")
    (pr / f"{atual['data']}-respostas.md").write_text(respostas_md(atual), encoding="utf-8")
    print(texto, end="")
    return 0


def cmd_mudanca(a, pasta):
    ids = [x.strip() for x in a.perguntas.split(",") if x.strip()]
    fora = set(ids) - {p["id"] for p in ler_perguntas(pasta)}
    if not ids or fora:
        raise ErroUso(f"pergunta que não existe em perguntas.csv: {', '.join(sorted(fora)) or '(nenhuma informada)'}")
    ms = ler_mudancas(pasta)
    ms.append({"id": f"m{len(ms) + 1:02d}", "data": a.data, "mudanca": a.texto, "perguntas": "|".join(ids)})
    with open(pasta / "mudancas.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=CAMPOS_MUDANCA)
        w.writeheader()
        w.writerows(ms)
    print(f"{ms[-1]['id']} anotada em {a.data}. O resultado só sai depois de 2 rodadas.")
    return 0


def cmd_mudancas(a, pasta):
    n = ler_negocio(pasta)
    todas = [json.loads(p.read_text(encoding="utf-8")) for p in rodadas(pasta)]
    ms = ler_mudancas(pasta)
    for m in ms:
        v, d = julgar(n, m, todas)
        print(f"{m['id']} {m['data']} {m['mudanca']}: {v} ({d})")
    if not ms:
        print("Nenhuma mudança anotada.")
    return 0


def data_valida(t):
    try:
        return dt.date.fromisoformat(t).isoformat()
    except ValueError:
        raise argparse.ArgumentTypeError("use AAAA-MM-DD") from None


def main(argv=None):
    hoje = dt.date.today().isoformat()
    comum = argparse.ArgumentParser(add_help=False)
    comum.add_argument("--pasta", default=".")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("conferir", parents=[comum])
    p = sub.add_parser("perguntar", parents=[comum])
    p.add_argument("--ias")
    p.add_argument("--vezes", type=int, default=3)
    p.add_argument("--prioridade", choices=PRIORIDADES)
    p.add_argument("--paralelo", type=int, default=3)
    p.add_argument("--teste", action="store_true")
    p.add_argument("--substituir", action="store_true")
    p.add_argument("--simular")
    p.add_argument("--data", type=data_valida, default=hoje)
    p = sub.add_parser("relatorio", parents=[comum])
    p.add_argument("--rodada", type=data_valida)
    p = sub.add_parser("mudanca", parents=[comum])
    p.add_argument("texto")
    p.add_argument("--perguntas", required=True)
    p.add_argument("--data", type=data_valida, default=hoje)
    sub.add_parser("mudancas", parents=[comum])
    a = ap.parse_args(argv)
    try:
        return globals()[f"cmd_{a.cmd}"](a, pathlib.Path(a.pasta).resolve())
    except (ErroUso, OSError, ValueError, KeyError) as e:
        print(f"erro: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
