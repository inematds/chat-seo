# Falhas

| Data | O que quebrou | Menor correção | Tipo |
|---|---|---|---|
| 2026-12-29 | Relatório contava concorrente que a própria pergunta já citava ("Alura ou Coursera") e inflava o nome dele | contar na disputa geral só quem a pergunta não citou | prompt |
| 2026-12-29 | "Páginas para você entrar" sugeria a página inicial do ChatGPT | deixar fora endereço sem caminho | prompt |
| 2026-12-29 | Codex lia as instruções pessoais do dono antes de responder e contaminava a medição | descartar a resposta quando houver comando executado; login só para medir | infra |
| 2026-12-29 | Relatório só via concorrente já cadastrado; empresa nova ficava invisível | listar nomes próprios em destaque que ninguém cadastrou e recontar depois de incluir | prompt |
| 2026-12-29 | Quem só tem o Codex recebia falha, porque o padrão era o Claude | sem `--ias`, usar a IA instalada | prompt |
