#!/usr/bin/env python3
"""O que sobra da sua página para um robô que não roda JavaScript.

Uso: python3 kit/ler.py https://seusite.com.br/pagina [outra ...]

Mostra: palavras no HTML que o servidor entrega, título principal, títulos em forma de pergunta e data visível.
Para robots.txt, sitemap e bloqueio de robôs, use o confere.sh do kit-apareca-nas-ias.
Saída: 0 certo; 1 alguma página não abriu ou tem pouco texto; 2 uso errado.
"""
import re
import sys
import urllib.error
import urllib.request
from html.parser import HTMLParser

POUCO = 80
MUDOS = {"script", "style", "noscript", "template", "svg", "title"}
# palavras com que uma pergunta começa em português, inglês e espanhol
PERGUNTA = re.compile(r"^[¿\s]*(como|quanto|quantos|quantas|qual|quais|quem|quando|onde|por ?qu[eê]|o qu[eê]|"
                      r"how|what|why|when|which|who|where|can|does|is|are|should|"
                      r"cómo|cuánto|cuál|quién|cuándo|dónde|qué)\b", re.I)
DATA = re.compile(r"(atualizad[oa]|publicad[oa]|revisad[oa]|updated|published|actualizad[oa])[^\n]{0,60}?\b20\d\d\b", re.I)


class Pagina(HTMLParser):
    """Só conta o texto visível. A contagem de 'mudos' ignora etiquetas sem fechamento, como <img> e <br>."""

    def __init__(self):
        super().__init__()
        self.mudo, self.textos, self.titulos, self.aberto = 0, [], [], None

    def handle_starttag(self, tag, attrs):
        if tag in MUDOS:
            self.mudo += 1
        elif tag in ("h1", "h2", "h3") and not self.mudo:
            self.aberto = [tag, ""]

    def handle_startendtag(self, tag, attrs):
        pass  # <svg/> ou <br/>: abre e fecha no mesmo lugar

    def handle_endtag(self, tag):
        if tag in MUDOS:
            self.mudo = max(0, self.mudo - 1)
        elif self.aberto and tag == self.aberto[0]:
            self.titulos.append((tag, " ".join(self.aberto[1].split())))
            self.aberto = None

    def handle_data(self, dado):
        if self.mudo or not dado.strip():
            return
        self.textos.append(dado.strip())
        if self.aberto:
            self.aberto[1] += dado


def analisar(html):
    p = Pagina()
    p.feed(html)
    p.close()
    texto = "\n".join(p.textos)
    return {"palavras": len(texto.split()), "h1": [t for h, t in p.titulos if h == "h1"],
            "perguntas": [t for _, t in p.titulos if t.endswith("?") or PERGUNTA.match(t)],
            "data": bool(DATA.search(" ".join(texto.split())))}


def baixar(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; seja-indicado/1.0)"})
    with urllib.request.urlopen(req, timeout=25) as r:
        return r.read(3_000_000).decode(r.headers.get_content_charset() or "utf-8", "replace")


def main(argv):
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 2
    ruim = False
    for url in argv:
        url = url if re.match(r"https?://", url) else "https://" + url
        print(f"\n{url}")
        try:
            a = analisar(baixar(url))
        except (urllib.error.URLError, OSError, ValueError) as e:
            print(f"  ❌ não abriu: {e}")
            ruim = True
            continue
        pouco = a["palavras"] < POUCO
        ruim |= pouco
        print(f"  {'❌' if pouco else '✅'} {a['palavras']} palavras sem JavaScript"
              + (": um robô que não roda JavaScript vê quase nada" if pouco else ""))
        print(f"  {'✅' if len(a['h1']) == 1 else '💡'} título principal: {a['h1'][0] if a['h1'] else 'nenhum'}")
        print(f"  {'✅' if a['perguntas'] else '💡'} {len(a['perguntas'])} títulos em forma de pergunta")
        print(f"  {'✅' if a['data'] else '💡'} data de atualização {'visível' if a['data'] else 'não aparece'}")
    return 1 if ruim else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
