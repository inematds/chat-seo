# Que te recomienden

[![Que te recomienden](guia/assets/banner-es.jpg)](https://inematds.github.io/chat-seo/guia/es/)

**🇧🇷 [Português](README.md) · 🇺🇸 [English](README.en.md) · 🇪🇸 [Español](README.es.md)**

## Qué es

**Que te recomienden** es un kit gratuito para quien tiene un negocio y quiere saber si la IA dice su nombre cuando un cliente pregunta. Les hace a las IA las preguntas de tu cliente, cuenta en cuántas respuestas apareces, muestra quién aparece en tu lugar y qué páginas leyó la IA. Después ayuda a corregir: borrador de tu página, mensajes para las páginas de otros y la verificación de lo que dio resultado. Necesitas la suscripción de Claude Code o de Codex, IA que trabajan con archivos y ejecutan programas con tu permiso.

## 📖 Guía de uso

Guía completa: **https://inematds.github.io/chat-seo/guia/es/** · Construir desde cero: **[PLAYBOOK.es.md](PLAYBOOK.es.md)**

🎬 **[Mira el video (4 min, en portugués)](https://www.youtube.com/watch?v=rKiA0ukn71Y)**

## Pídeselo a tu IA

Antes de empezar: el programa y las skills hablan portugués.

Abre Claude Code o Codex en una carpeta tuya y pega:

```text
Quiero saber si las IA recomiendan mi negocio cuando un cliente pregunta. Usa el kit https://github.com/inematds/chat-seo.
Primero lee su README y su CLAUDE.md y explícame, en lenguaje sencillo, qué hace, qué no promete y cuánto gasta de mi plan. No instales ni cambies nada antes de que te diga que sí.
Cuando te diga que sí: descarga el kit en una carpeta mía, ejecuta las pruebas y el ejemplo de la panadería y muéstrame el informe del ejemplo.
Después sigue la skill ia-comecar: entrevístame, una pregunta a la vez, y arma la lista de preguntas para que yo la apruebe. Antes de medir, dime cuántas respuestas se van a generar.
Al final, dime en cuántas respuestas aparecí, quién apareció en mi lugar y qué es lo primero que hay que corregir. No publiques ni envíes nada por mí.
```

## Cuánto cuesta

La guía y el kit son gratuitos. Para medir, necesitas tener ya una suscripción de Claude Code o de Codex: consulta el precio en el sitio oficial. No hay cobro por pregunta ni clave de API; la medición consume el límite de uso de tu plan (10 preguntas, 3 veces cada una, son 30 respuestas por IA).

## Qué incluye el kit

Este kit te sirve para descubrir a quién recomienda la IA cuando el cliente pregunta y trabajar para ser uno de esos nombres. Para eso, recibes:

**Las piezas principales**

- **[Medidor](kit/ciclo.py)**: les hace las preguntas a las IA, cuenta quién aparece, señala nombres que no registraste y guarda las páginas leídas y citadas.
- **[Informe](kit/ciclo.py)**: muestra tu número, quién aparece en tu lugar y las páginas donde podrías aparecer, en texto y en una página para el navegador, con todas las respuestas completas al final.
- **[Diario de cambios](kit/ciclo.py)**: guarda lo que cambiaste y solo da el resultado después de dos rondas.
- **[Lector de páginas](kit/ler.py)**: dice cuánto texto ve un robot en tu sitio, sin abrir el navegador.

**Lo que viene incluido**

- **[Cuatro skills](.claude/skills/)**: `ia-comecar`, `ia-medir`, `ia-corrigir` y `ia-contato`. Una skill es un guion que tu IA sigue.
- **[Ejemplo completo](exemplo/)**: una panadería inventada, para ver el ciclo entero sin gastar IA.
- **[Playbook](PLAYBOOK.es.md)**: cómo armar todo desde cero, con los pedidos y las verificaciones.
- **[Pruebas automáticas](testes/)**: 34 casos que verifican las cuentas del kit.

## Kits hermanos

- **[Aparece en las IA](https://inematds.github.io/kit-apareca-nas-ias/guia/es/)**: verifica si los robots de búsqueda y de IA pueden entrar a tu sitio.
- **[Empresa en ChatGPT](https://inematds.github.io/empresa-no-chatgpt/guia/es/)**: registro de la empresa en la central de ChatGPT.
- **[Presencia en la IA](https://inematds.github.io/presenca-na-ia/guia/es/)**: el mismo tema como servicio para otras empresas.

---

## Instalación técnica

Requisitos previos: Python 3.10 o más reciente (solo la biblioteca estándar) y `claude` o `codex` instalado y con la sesión iniciada. Probado en Linux, Python 3.12, el 29/12/2026.

```bash
git clone https://github.com/inematds/chat-seo && cd chat-seo
python3 -m unittest discover -s testes      # 34 pruebas, sin IA y sin internet
bash exemplo/rodar.sh                       # el ciclo completo con la panadería inventada
cp exemplo/negocio.json exemplo/perguntas.csv .   # reemplaza con tus datos
python3 kit/ciclo.py conferir
python3 kit/ciclo.py perguntar --teste --prioridade alta --vezes 1   # prueba rápida
python3 kit/ciclo.py perguntar              # la ronda: cada pregunta 3 veces en Claude Code
python3 kit/ciclo.py relatorio
```

| Opción de `perguntar` | Para qué |
|---|---|
| `--ias claude,codex` | elegir las IA (sin la opción, usa `claude`; si no está, `codex`) |
| `--vezes 3` | cuántas veces repetir cada pregunta |
| `--prioridade alta` | solo las preguntas más importantes |
| `--teste` | guarda en `testes-rapidos/`, fuera de la cuenta |
| `--substituir` | rehace la ronda de hoy |

**Archivos de tu negocio** (quedan solo en tu computadora, `.gitignore` los protege): `negocio.json`, `perguntas.csv`, `mudancas.csv`, `rodadas/`, `relatorios/`.

**Codex limpio:** si tu Codex abre archivos de la computadora antes de responder, la respuesta se descarta, porque sabría quién eres. Inicia una sesión solo para medir: `CODEX_HOME=~/.codex-medir codex login` y ejecuta con `MEDIR_CODEX_HOME=~/.codex-medir`.

**Programar (Linux, todos los lunes a las 8 h):** el programador de tareas no conoce las carpetas de los programas. Revísalas con `which claude python3` y ponlas en el `PATH`.

```cron
PATH=/usr/local/bin:/usr/bin:/bin:/home/VOCE/.local/bin
0 8 * * 1 cd /home/VOCE/chat-seo && python3 kit/ciclo.py perguntar >> rodada.log 2>&1; python3 kit/ciclo.py relatorio >> rodada.log 2>&1
```

**Límites:** Claude Code y Codex no son el ChatGPT de tu cliente; el número muestra la tendencia. Gemini y Perplexity quedan fuera de esta versión. Mejorar después de un cambio no prueba que ese cambio haya sido la causa. Nadie garantiza que te recomienden.

## El proceso, de principio a fin

🧠 = tú con la IA · ⚙️ = programa · 🙋 = tú

| # | Paso | Comando | Quién |
|---|---|---|---|
| 1 | Contar de qué trata el negocio y aprobar las preguntas | `/ia-comecar` | 🧠 |
| 2 | Medir | `python3 kit/ciclo.py perguntar` | ⚙️ |
| 3 | Leer el informe y elegir hasta tres acciones | `/ia-medir` | 🧠 |
| 4 | Verificar si la página es legible | `python3 kit/ler.py <dirección>` | ⚙️ |
| 5 | Preparar la página que responde | `/ia-corrigir` | 🧠 |
| 6 | Preparar los mensajes | `/ia-contato` | 🧠 |
| 7 | Publicar y enviar | — | 🙋 |
| 8 | Anotar el cambio | `python3 kit/ciclo.py mudanca "…" --perguntas p01` | ⚙️ |
| 9 | Medir la semana siguiente y la otra; ver qué funcionó | `python3 kit/ciclo.py mudancas` | ⚙️ |

## Licencia

MIT. Todo abierto y gratuito en [inema.club](https://inema.club).
