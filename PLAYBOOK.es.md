# Playbook: construir Que te recomienden desde cero

**🇧🇷 [Português](PLAYBOOK.md) · 🇺🇸 [English](PLAYBOOK.en.md) · 🇪🇸 [Español](PLAYBOOK.es.md)**

## 1. Lo que vas a construir

Un programa que les pregunta a las IA lo mismo que pregunta tu cliente, cuenta a quién recomiendan y dice si lo que cambiaste dio resultado. Corre en tu computadora, cada semana.

```text
negocio.json + perguntas.csv → perguntar → rodadas/ → relatorio → tres acciones
                                              ↑                       ↓
                                       semana siguiente ← mudancas.csv
```

## 2. Antes de empezar

- Python 3.10 o más nuevo y Claude Code con la sesión iniciada. Codex es opcional.
- El programa y las skills hablan portugués.
- Costo: gratis, aparte de la suscripción a la IA que ya tienes. Revisa el precio en el sitio oficial.
- Probado en Linux, Python 3.12, el 29/12/2026.

## 3. La carpeta terminada

```text
CLAUDE.md, AGENTS.md     reglas que la IA lee al abrir la carpeta
.claude/skills/          las cuatro guías: ia-comecar, ia-medir, ia-corrigir, ia-contato
kit/ciclo.py             perguntar, relatorio, mudanca, mudancas
kit/ler.py               cuánto texto ve un robot en una página
exemplo/                 panadería inventada y respuestas listas
testes/test_kit.py       34 pruebas
```

## 4. Pasos

### Paso 1: la ficha y las preguntas
🧠 Tú con la IA. Crea `negocio.json` y `perguntas.csv` como en [`exemplo/`](exemplo/). `sites` recibe todo lo que es tuyo; `confunde_com` recibe empresas con nombres parecidos.

> Entrevístame, una pregunta a la vez, y arma negocio.json y perguntas.csv. La mayoría de las preguntas no puede incluir el nombre de la empresa. No completes lo que yo no te diga.

Verificación: `python3 kit/ciclo.py conferir` → con el ejemplo, `Padaria Sol: 5 perguntas (4 sem o seu nome), 2 concorrentes` (Padaria Sol: 5 preguntas, 4 sin tu nombre, 2 competidores)

### Paso 2: preguntar y guardar las páginas
🤖 Claude Code. El secreto es pedir la salida en eventos, porque trae las páginas de la búsqueda, no solo el texto:

```bash
claude -p "<pergunta>" --setting-sources "" --strict-mcp-config --tools "WebSearch,WebFetch" \
  --allowedTools WebSearch WebFetch --no-session-persistence --output-format stream-json --verbose
codex --search exec --skip-git-repo-check --ephemeral -s read-only --json - <<< "<pergunta>"
```

> Escribe kit/ciclo.py con el comando perguntar. Ejecuta cada pregunta en una carpeta vacía, 3 veces por IA. Guarda el texto, las páginas leídas y el error de cada respuesta. Si Codex ejecuta un comando en la computadora, descarta la respuesta. La prueba rápida va a otra carpeta. No sobrescribas la ronda del día sin --substituir.

Verificación: `python3 -m unittest testes.test_kit.LerIAs` → `OK`

### Paso 3: contar bien
🤖 Claude Code.

> Escribe el relatorio. El número principal usa solo preguntas sin el nombre de la empresa. Compara nombres sin acentos y como palabra completa. Compara direcciones por el dominio, no por fragmentos de texto. Haz una lista de las páginas citadas cuando la empresa no apareció, primero las que vinieron con un competidor, y deja fuera las páginas de inicio. Las fallas no entran en la cuenta. Muestra también los nombres que la IA destacó y que nadie registró.

Verificación: `python3 -m unittest testes.test_kit.Marcar testes.test_kit.Resumo` → `OK`

### Paso 4: la regla de las dos rondas
🤖 Claude Code.

> Escribe mudanca y mudancas. Compara la última ronda hasta el día del cambio con las dos más recientes posteriores a él, en las mismas preguntas e IA. Di "melhorou e se manteve" (mejoró y se mantuvo) solo si las dos quedan 10 puntos o más arriba. Con menos de dos: "cedo demais" (demasiado pronto).

Verificación: `bash exemplo/rodar.sh` → `melhorou e se manteve (0% → 67% → 67%)`

### Paso 5: el lector de páginas
🤖 Claude Code. Cuidado con las etiquetas sin cierre, como `<img>` dentro de `<noscript>`: pueden dejar en cero el conteo de una página normal.

Verificación: `python3 kit/ler.py https://inema.club` → `✅ … palavras sem JavaScript` (palabras sin JavaScript)

### Paso 6: las guías y las reglas
🧠 Tú con la IA. Copia las cuatro skills y el `CLAUDE.md`, y ajústalos a tu negocio. La regla que no cambia: la IA prepara, tú publicas y envías.

Verificación: abre la carpeta en Claude Code y escribe `/ia-medir` → ejecuta la medición y lee el informe.

### Paso 7: la primera ronda de verdad
⚙️ `python3 kit/ciclo.py perguntar` y `python3 kit/ciclo.py relatorio`

Verificación: existe `relatorios/<data>.html`, y la primera línea dice en cuántas respuestas apareciste.

## 5. Programar y dar seguimiento

El modelo para el programador de tareas está en el [README](README.es.md#instalación-técnica). El registro queda en `rodada.log`. `perguntar` termina con código 1 cuando alguna IA no respondió nada. Para detenerlo, borra la línea en `crontab -e`.

## 6. Cuando algo salga mal

| Señal | Qué hacer |
|---|---|
| `já existe a rodada …` (ya existe la ronda) | usa `--substituir`, o `--teste` si era solo una prueba |
| `o Codex abriu arquivos do computador` (Codex abrió archivos de la computadora) | inicia una sesión solo para medir (README, "Codex limpio") |
| `não deu nenhuma resposta` (no dio ninguna respuesta) | revisa la sesión y el límite del plan |
| todas las preguntas incluyen tu nombre | escribe las de quienes todavía no te conocen |
| un nombre parecido se contó como tuyo | pon la otra empresa en `confunde_com` |

## 7. Próximos pasos

Conectar otra IA es crear una función que devuelva el texto y las páginas leídas, y sumarla a `MOTORES`. Para atender a otras empresas, usa una carpeta por cliente con `--pasta`.
