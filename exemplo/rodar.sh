#!/usr/bin/env bash
# Mostra o ciclo inteiro com uma padaria inventada e respostas inventadas. Não chama nenhuma IA.
set -eu
raiz="$(cd "$(dirname "$0")/.." && pwd)"
p="${1:-$(mktemp -d)}"; mkdir -p "$p"
cp "$raiz/exemplo/negocio.json" "$raiz/exemplo/perguntas.csv" "$p/"
c() { python3 "$raiz/kit/ciclo.py" "$@" --pasta "$p"; }
c conferir
c perguntar --ias claude,codex --substituir --data 2026-12-07 --simular "$raiz/exemplo/respostas-1-antes.json"
rm -f "$p/mudancas.csv"
c mudanca "Página de fermentação natural refeita, com preço e resposta no começo" --perguntas p01 --data 2026-12-08
c mudancas
c perguntar --ias claude,codex --substituir --data 2026-12-14 --simular "$raiz/exemplo/respostas-2-depois.json"
c mudancas
c perguntar --ias claude,codex --substituir --data 2026-12-21 --simular "$raiz/exemplo/respostas-2-depois.json"
c mudancas
c relatorio
echo "Relatório: $p/relatorios/2026-12-21.html"
