# Falhas

| Data | O que quebrou | Menor correção | Tipo |
|---|---|---|---|
| 2026-12-29 | Relatório contava concorrente que a própria pergunta já citava ("Alura ou Coursera") e inflava o nome dele | contar na disputa geral só quem a pergunta não citou | prompt |
| 2026-12-29 | "Páginas para você entrar" sugeria a página inicial do ChatGPT | deixar fora endereço sem caminho | prompt |
| 2026-12-29 | Codex lia as instruções pessoais do dono antes de responder e contaminava a medição | descartar a resposta quando houver comando executado; login só para medir | infra |
