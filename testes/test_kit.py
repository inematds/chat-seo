"""python3 -m unittest discover -s testes   (não chama nenhuma IA nem a internet)"""
import json
import pathlib
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

RAIZ = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "kit"))
import ciclo as c  # noqa: E402
import ler  # noqa: E402

NEG = {"nome": "Clínica São José", "apelidos": [], "sites": ["acme.com", "youtube.com/@acme"], "confunde_com": ["Hospital São José"],
       "concorrentes": [{"nome": "Rival", "sites": ["rival.com"]}]}


def resp(texto, i="p1", ia="claude", lidas=(), erro=""):
    return {"ia": ia, "id": i, "vez": 1, "texto": texto, "lidas": list(lidas), "erro": erro}


def rodada(data, respostas, ps=None, ias=("claude",)):
    ps = ps or [{"id": "p1", "pergunta": "Qual a melhor clínica?", "tipo": "local", "prioridade": "alta"}]
    return {"data": data, "ias": list(ias), "vezes": 1, "perguntas": ps, "respostas": respostas}


class Marcar(unittest.TestCase):
    def test_nome_sem_acento_conta(self):
        self.assertTrue(c.marcar(NEG, resp("Recomendo a clinica sao jose."))["apareceu"])

    def test_palavra_inteira(self):
        self.assertFalse(c.tem(c.norm("vou ao cinema"), "INEMA"))

    def test_marca_parecida_nao_conta_sem_o_site(self):
        t = "Clínica São José? Talvez o Hospital São José."
        self.assertFalse(c.marcar(NEG, resp(t))["apareceu"])
        self.assertTrue(c.marcar(NEG, resp(t + " https://acme.com"))["apareceu"])

    def test_dominio_parecido_nao_e_nosso(self):
        self.assertFalse(c.pertence("https://notacme.com/x", "acme.com"))
        self.assertFalse(c.pertence("https://lista.com/melhores?ref=acme.com", "acme.com"))
        self.assertTrue(c.pertence("https://www.blog.acme.com/x", "acme.com"))

    def test_caminho_so_vale_inteiro(self):
        self.assertTrue(c.pertence("https://youtube.com/@acme/videos", "youtube.com/@acme"))
        self.assertFalse(c.pertence("https://youtube.com/@acmeoutro", "youtube.com/@acme"))

    def test_mesma_pagina_conta_uma_vez(self):
        t = "[a](https://x.com/p?utm_source=openai) e https://www.x.com/p/."
        self.assertEqual(c.urls(t), ["https://x.com/p"])


class LerIAs(unittest.TestCase):
    def test_claude_separa_texto_e_paginas(self):
        ev = [{"type": "user", "message": {"content": [{"type": "tool_result", "content": "..."}]},
               "tool_use_result": {"results": [{"content": [{"title": "a", "url": "https://a.com/1"}]}, "texto solto"]}},
              {"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "WebFetch", "input": {"url": "https://b.com"}}]}},
              {"type": "result", "is_error": False, "result": "Vá na Rival."}]
        self.assertEqual(c.ler_claude("\n".join(map(json.dumps, ev))), ("Vá na Rival.", ["https://a.com/1", "https://b.com"]))

    def test_claude_com_erro_vira_falha(self):
        with self.assertRaises(RuntimeError):
            c.ler_claude(json.dumps({"type": "result", "is_error": True, "result": "limite"}))

    def test_codex_separa_texto_e_paginas(self):
        ev = [{"type": "item.completed", "item": {"type": "agent_message", "text": "vou buscar"}},
              {"type": "item.completed", "item": {"type": "web_search", "results": [{"url": "https://a.com/1"}]}},
              {"type": "item.completed", "item": {"type": "agent_message", "text": "Rival."}}]
        self.assertEqual(c.ler_codex("\n".join(map(json.dumps, ev))), ("Rival.", ["https://a.com/1"]))

    def test_codex_que_abre_arquivo_e_descartado(self):
        with self.assertRaisesRegex(RuntimeError, "arquivos do computador"):
            c.ler_codex(json.dumps({"type": "item.started", "item": {"type": "command_execution", "command": "cat x"}}))

    def test_tempo_esgotado_nao_derruba_a_rodada(self):
        with mock.patch.dict(c.MOTORES, {"claude": mock.Mock(side_effect=subprocess.TimeoutExpired("x", 1))}):
            r = c.coletar([{"id": "p1", "pergunta": "?"}], ["claude"], 2)
        self.assertEqual([bool(x["erro"]) for x in r], [True, True])


class Resumo(unittest.TestCase):
    PS = [{"id": "p1", "pergunta": "Qual a melhor clínica?", "tipo": "local", "prioridade": "alta"},
          {"id": "p2", "pergunta": "A Clinica Sao Jose é boa?", "tipo": "marca", "prioridade": "alta"}]

    def test_pergunta_com_o_nome_fica_fora_do_numero_principal(self):
        s = c.resumir(NEG, rodada("2026-01-01", [resp("Rival"), resp("Clínica São José é boa", "p2")], self.PS))
        self.assertEqual((s["geral"]["apareceu"], s["geral"]["n"]), (0, 1))

    def test_paginas_para_entrar(self):
        rs = [resp("Veja https://lista.com/a"), resp("Rival https://guia.com/b https://rival.com/c https://acme.com"),
              resp("Clínica São José https://boa.com")]
        self.assertEqual([u for u, _ in c.resumir(NEG, rodada("2026-01-01", rs))["alvos"]],
                         ["https://guia.com/b", "https://lista.com/a"])

    def test_pagina_inicial_nao_e_lugar_para_entrar(self):
        self.assertEqual(c.resumir(NEG, rodada("2026-01-01", [resp("Use https://chatgpt.com")]))["alvos"], [])

    def test_concorrente_citado_na_pergunta_nao_disputa(self):
        ps = [{"id": "p1", "pergunta": "A Rival compensa?", "tipo": "comparacao", "prioridade": "alta"}]
        s = c.resumir(NEG, rodada("2026-01-01", [resp("A Rival é boa.")], ps))
        self.assertEqual((s["concorrentes"]["Rival"], s["por_pergunta"]["p1"]["concorrentes"]["Rival"]), (0, 1))

    def test_nome_que_ninguem_cadastrou_aparece(self):
        rs = [resp("Vá na **Clínica Nova** e na **Rival**. **Dica: ligue antes** **Ponto fraco**"), resp("**Ponto fraco** [Clínica Nova](https://x.com/a)"), resp("**Só Uma Vez**")]
        self.assertEqual(c.resumir(NEG, rodada("2026-01-01", rs))["novos"], [("Clínica Nova", 2), ("Só Uma Vez", 1)])

    def test_resposta_com_pagina_citada_nao_e_de_memoria(self):
        s = c.resumir(NEG, rodada("2026-01-01", [resp("Veja https://lista.com/a"), resp("Rival")]))
        self.assertEqual(s["sem_busca"], 1)

    def test_falha_nao_entra_na_conta(self):
        s = c.resumir(NEG, rodada("2026-01-01", [resp("Rival"), resp("", erro="x")]))
        self.assertEqual((s["geral"]["n"], s["falhas"]), (1, 1))


class Mudancas(unittest.TestCase):
    M = {"data": "2026-01-02", "perguntas": "p1", "mudanca": "x"}
    SIM, NAO = "Clínica São José", "Rival"

    def j(self, *rs, ias=None):
        return c.julgar(NEG, self.M, [rodada(f"2026-01-{d:02d}", [resp(t) for t in ts]) for d, ts in rs])[0]

    def test_uma_rodada_e_cedo(self):
        self.assertEqual(self.j((1, [self.NAO]), (9, [self.SIM])), "cedo demais")

    def test_duas_rodadas_acima(self):
        self.assertEqual(self.j((1, [self.NAO]), (9, [self.SIM]), (16, [self.SIM])), "melhorou e se manteve")

    def test_melhora_que_nao_segura(self):
        self.assertEqual(self.j((1, [self.NAO]), (9, [self.SIM]), (16, [self.NAO])), "sem mudança clara")

    def test_piora(self):
        self.assertEqual(self.j((1, [self.SIM]), (9, [self.NAO]), (16, [self.NAO])), "piorou nas duas")

    def test_sem_medicao_de_antes(self):
        self.assertEqual(self.j((9, [self.SIM]), (16, [self.SIM])), "sem comparação")

    def test_compara_so_as_mesmas_ias(self):
        rs = [rodada("2026-01-01", [resp(self.NAO), resp(self.SIM, ia="codex")]),
              rodada("2026-01-09", [resp(self.NAO)]), rodada("2026-01-16", [resp(self.NAO)])]
        self.assertEqual(c.julgar(NEG, self.M, rs), ("sem mudança clara", "0% → 0% → 0%"))


class Comandos(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.p = pathlib.Path(t.name)
        for f in ("negocio.json", "perguntas.csv"):
            (self.p / f).write_text((RAIZ / "exemplo" / f).read_text(encoding="utf-8"), encoding="utf-8")

    def cli(self, *a):
        return subprocess.run([sys.executable, str(RAIZ / "kit/ciclo.py"), *a, "--pasta", str(self.p)], capture_output=True, text=True)

    def sim(self, data, *extra):
        return self.cli("perguntar", "--data", data, "--simular", str(RAIZ / "exemplo/respostas-1-antes.json"), *extra)

    def test_exemplo_inteiro(self):
        r = subprocess.run(["bash", str(RAIZ / "exemplo/rodar.sh"), str(self.p / "x")], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("0 de 2 rodadas", r.stdout)
        self.assertIn("melhorou e se manteve (0% → 67% → 67%)", r.stdout)
        h = (self.p / "x/relatorios/2026-12-21.html").read_text(encoding="utf-8")
        self.assertIn("guiadepaes.example", h)
        self.assertIn("href='#respostas'", h)
        self.assertEqual(h.count("<pre>"), 30)  # todas as respostas da rodada estão na página
        self.assertIn("### codex, vez 3", (self.p / "x/relatorios/2026-12-21-respostas.md").read_text(encoding="utf-8"))

    def test_nao_mistura_teste_com_rodada(self):
        self.assertEqual(self.sim("2026-01-01", "--teste").returncode, 0)
        self.assertEqual(self.cli("relatorio").returncode, 2)

    def test_nao_sobrescreve_rodada_sem_pedir(self):
        self.assertEqual(self.sim("2026-01-01").returncode, 0)
        r = self.sim("2026-01-01")
        self.assertEqual(r.returncode, 2)
        self.assertIn("--substituir", r.stderr)

    def test_sem_escolha_usa_a_ia_instalada(self):
        for tem_ia, esperado in ({"codex"}, ["codex"]), ({"claude", "codex"}, ["claude"]):
            with mock.patch.object(c.shutil, "which", lambda x: x if x in tem_ia else None), \
                 mock.patch.object(c, "coletar", side_effect=lambda ps, ias, *a: [resp("oi", ia=ias[0])]) as col:
                c.main(["perguntar", "--teste", "--pasta", str(self.p)])
            self.assertEqual(col.call_args[0][1], esperado)

    def test_ia_calada_sai_com_1(self):
        (self.p / "s.json").write_text("{}")
        self.assertEqual(self.cli("perguntar", "--simular", str(self.p / "s.json")).returncode, 1)

    def test_mudanca_com_pergunta_que_nao_existe(self):
        self.assertEqual(self.cli("mudanca", "x", "--perguntas", "p99").returncode, 2)

    def test_so_perguntas_com_o_nome_e_recusado(self):
        (self.p / "perguntas.csv").write_text("id,pergunta,tipo,prioridade\np1,A Padaria Sol é boa?,marca,alta\n")
        self.assertEqual(self.cli("conferir").returncode, 2)


class LerPagina(unittest.TestCase):
    def test_pixel_sem_fechar_nao_zera_a_pagina(self):
        h = '<body><noscript><img src="x"></noscript><h1>Oi</h1><p>' + "palavra " * 100 + "</p>"
        self.assertEqual(ler.analisar(h)["palavras"], 101)

    def test_pagina_so_javascript(self):
        self.assertEqual(ler.analisar('<div id="root"></div><script>var a="muitas palavras"</script>')["palavras"], 0)

    def test_pergunta_e_data_em_portugues(self):
        a = ler.analisar("<h2>Quanto custa trocar o piso</h2><h2>Nossos serviços</h2><p>Atualizado em <b>12/12/2026</b></p>")
        self.assertEqual((a["perguntas"], a["data"]), (["Quanto custa trocar o piso"], True))


if __name__ == "__main__":
    unittest.main()
