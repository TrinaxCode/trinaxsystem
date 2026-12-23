<h1 align="center">trinaxsystem</h1>

<p align="center">
  <a href="https://github.com/TrinaxCode/trinaxsystem/stargazers"><img src="https://img.shields.io/github/stars/TrinaxCode/trinaxsystem?style=flat&amp;label=%E2%98%85&amp;color=3d5afe" alt="Estrellas en GitHub"></a>
  <a href="https://github.com/TrinaxCode/trinaxsystem/actions/workflows/check.yml"><img src="https://img.shields.io/github/actions/workflow/status/TrinaxCode/trinaxsystem/check.yml?branch=main&amp;label=CI" alt="Estado de las pruebas"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/licencia-MIT-3d5afe" alt="licencia: MIT"></a>
  <img src="https://img.shields.io/badge/Windows%20%7C%20macOS%20%7C%20Linux-0e7f71" alt="Windows, macOS, Linux">
</p>

<p align="center"><sub><strong>Español</strong> | <a href="README.en.md">English</a></sub></p>

<p align="center">
  <strong>Un agente de IA dirige. Los demás construyen.</strong><br>
  Abre el agente de código que prefieras y escribe <code>/trinaxsystem</code> con tu pedido. Ese agente divide el trabajo, te pregunta qué agentes usar, reparte las tareas entre Claude Code, Codex, Grok, Antigravity, Command Code, OpenCode, Pi, Copilot y DeepSeek Harness, revisa el resultado y hace los commits.
</p>

<h3 align="center"><a href="#instalación">Instalar</a> &nbsp;|&nbsp; <a href="https://trinaxcode.github.io/trinaxsystem/">Página del proyecto</a> &nbsp;|&nbsp; <a href="https://www.youtube.com/shorts/QK8t1lVTyIo">Video de 36 segundos</a></h3>

<p align="center">
  <a href="https://trinaxcode.github.io/trinaxsystem/#corrida"><img src="docs/media/demo/hero-es.webp" alt="trinaxsystem pregunta qué agentes usar; al lado, la página de pedidos que construyeron y la tabla final con cada tarea, su agente y su commit" width="960"></a>
</p>

```bash
git clone https://github.com/TrinaxCode/trinaxsystem.git
cd trinaxsystem
./install.sh
```

En Windows usa `install.ps1`: los pasos están en [Instalación](#instalación). Después abre tu agente en un proyecto y escribe `/trinaxsystem` con tu pedido.

> **Funciona mejor con [Orca](https://github.com/stablyai/orca).** Orca es un IDE de código abierto para trabajar con varios agentes a la vez, cada uno en su propio worktree. Con Orca, trinaxsystem reparte las tareas paralelas sin que los agentes compartan carpeta y las une de a una. Sin Orca también funciona: ver [Con Orca y sin Orca](#con-orca-y-sin-orca).

## En funcionamiento

Grabamos una corrida real. El pedido: agregar a la web de una cafetería la carta con precios y una calculadora de pedidos, con 10 % de descuento desde 3 cafés. La corrida duró 28 minutos con tres agentes; solo la revisión tomó 19.

### Te dice cuántos agentes y tú eliges

Antes de gastar tu cuota anuncia el número: dos para construir y uno para revisar. Marcas los que quieres, cada uno con su modelo y su esfuerzo exactos. Nunca usa uno que no elegiste.

<p align="center"><img src="docs/media/demo/ask-es.webp" alt="El director anuncia 3 agentes y se eligen antigravity, codex y grok de una lista" width="860"></p>

### Construyen a la vez

Codex hace el cálculo y sus pruebas mientras Antigravity hace la página. Cada uno tiene sus propios archivos, así no se pisan. El director ejecuta las pruebas antes de aceptar cada parte.

<p align="center"><img src="docs/media/demo/build-es.webp" alt="Dos agentes trabajan en paralelo y el director comprueba cada entrega" width="860"></p>

### Revisa otro proveedor

Grok no escribió el código, así que lo revisa él. Encontró un defecto real: al navegar con teclado, una barra tapaba el botón enfocado. Se corrigió antes de entregar. Al final ves quién hizo cada tarea y en qué commit quedó.

<p align="center"><img src="docs/media/demo/review-es.webp" alt="Grok entrega la revisión, el director corrige el defecto y muestra la tabla final" width="860"></p>

### Esto entregaron

La página funcionando, con 16 pruebas y 4 commits en una rama. Al tercer café aplica el descuento.

<p align="center"><img src="docs/media/demo/app-es.webp" alt="La página de la cafetería: se agregan tres cafés y aparece el descuento del 10 %" width="860"></p>

### Si un agente no puede, sigue otro

Por cuota, sesión vencida, tiempo agotado o respuesta vacía, la tarea pasa al siguiente agente que elegiste. En esta grabación aparte pedimos a Codex un modelo que no existe para provocar el relevo, y respondió Grok. La mala calidad no cambia de agente: se corrige.

<p align="center"><img src="docs/media/demo/relay-es.webp" alt="ai-fallback avisa que codex no está disponible y grok responde la pregunta" width="860"></p>

<sub>Son grabaciones reales de la terminal y de la página, aceleradas; el reloj muestra el tiempo real. Solo se ocultaron datos de la cuenta usada. Tus tiempos dependerán del pedido y de los agentes. Los modelos que te ofrece son los que tengas instalados.</sub>

## El video

La historia de una IA que dijo «listo» sin que fuera cierto, y de la otra que la descubrió: [TikTok](https://www.tiktok.com/@trinaxcode/video/7718992094190226706) | [YouTube](https://www.youtube.com/shorts/QK8t1lVTyIo) | [Instagram](https://www.instagram.com/reel/Dg6eAjwIJSe/) | [X](https://x.com/TrinaxCode/status/2132311056181793201) | [LinkedIn](https://www.linkedin.com/posts/trinaxcode_una-ia-me-dijo-listo-todo-funciona-no-ugcPost-7538081935982493696-WFQd/)

## Qué hace

- **Te dice el número antes de lanzar.** Si cambia durante el trabajo, te avisa.
- **Tú eliges los agentes; él asigna.** Con modelo y esfuerzo exactos. Nunca usa uno que no elegiste.
- **Si un agente no responde, otro retoma.** Por cuota, sesión vencida, tiempo agotado o respuesta vacía. La mala calidad no cambia de agente: se corrige.
- **Cuida tus cuotas.** Antes de asignar mira cuánto le queda a cada agente. El que está por agotarse recibe tareas livianas o ninguna, y lo pesado va a quien tiene margen.
- **Revisa uno de otro proveedor.** Quien escribió el código no lo aprueba. Si tu equipo tiene un solo proveedor, revisa otro de sus modelos y te avisa que no es independiente.
- **Un solo comando `check` decide.** Si el proyecto no lo tiene, lo crea antes de empezar.
- **Aprende de tus proyectos.** Guarda en tu equipo cómo le fue a cada agente y lo usa para asignar mejor.

## Instalación

### Linux y macOS

```bash
git clone https://github.com/TrinaxCode/trinaxsystem.git
cd trinaxsystem
./install.sh --dry-run   # muestra lo que haría
./install.sh
```

Necesitas `git`, `bash`, `python3` y `jq`. En macOS instala también `coreutils`.

### Windows

En PowerShell:

```powershell
winget install Git.Git Python.Python.3.13 jqlang.jq   # solo lo que te falte
git clone https://github.com/TrinaxCode/trinaxsystem.git
cd trinaxsystem
powershell -ExecutionPolicy Bypass -File install.ps1 -DryRun      # muestra lo que haría
powershell -ExecutionPolicy Bypass -File install.ps1 -AddToPath
```

Usa el Git Bash que viene con Git para Windows; no necesitas WSL ni permisos de administrador. `-AddToPath` agrega `%USERPROFILE%\.local\bin` a tu PATH: abre una terminal nueva después.

### En todos

Necesitas al menos uno de estos programas, con tu propia cuenta: Claude Code, Codex, Grok, Antigravity, Command Code, OpenCode, Pi, GitHub Copilot CLI o DeepSeek Harness. Con Command Code, OpenCode y Pi puedes usar DeepSeek y otros modelos abiertos, incluso locales o gratuitos según cómo los tengas configurados. Cualquiera de ellos puede dirigir y también trabajar.

El instalador guarda en `~/.trinaxsystem-backup/` todo lo que reemplaza.

## Antes de usarlo: seguridad

**Los agentes que escriben código ejecutan comandos en tu computadora sin pedirte permiso.** Es lo que les permite trabajar solos, y también el mayor riesgo:

- Codex y DeepSeek Harness corren limitados a la carpeta del proyecto, y Copilot solo toca archivos de esa carpeta, aunque sus comandos no tienen ese límite. Claude, Grok, Antigravity, Command Code, OpenCode y Pi **no** tienen límite, y Claude corre con sus hooks desactivados.
- Un texto malicioso dentro de un repositorio, una página o una dependencia podría hacerles ejecutar algo.
- Las instrucciones les prohíben hacer commits, push y borrados, pero una instrucción no es una barrera técnica.

Úsalo en proyectos en los que confías, con todo guardado en git y sin claves de producción a mano. Para código ajeno, trabaja dentro de un contenedor o una máquina virtual.

## Costo

Cada agente gasta la cuota de **tus** planes. Lanzar tres agentes consume más que usar uno solo. Para un cambio pequeño, usa un solo agente: trinaxsystem conviene cuando hay varias partes independientes.

## Con Orca y sin Orca

trinaxsystem funciona mejor con [Orca](https://github.com/stablyai/orca) (código abierto). Dentro de Orca, cada tarea paralela trabaja en su propio worktree y el director las une de a una: dos agentes nunca escriben en la misma carpeta. Fuera de Orca usa `ai-fallback`, incluido aquí, y los agentes comparten la carpeta sin tocar los mismos archivos. Sigue siendo completo, pero sin ese aislamiento.

Para instalar Orca, sigue las instrucciones de su [repositorio](https://github.com/stablyai/orca). trinaxsystem no lo necesita para funcionar.

Se integra, si las tienes, con las skills `orchestration` de Orca y `judgment-day` de [gentle-ai](https://github.com/Gentleman-Programming/gentle-ai). No vienen en este repositorio.

## Qué hay adentro

| Ruta | Qué es |
|---|---|
| `skills/trinaxsystem/` | La skill: el flujo, las reglas de reparto y el marcador |
| `bin/ai-fallback` | Pasa una tarea al siguiente agente cuando uno no está disponible |
| `agents/claude/` | Subagentes para Claude Code fuera de Orca |
| `docs/` | La página del proyecto, en español e inglés |
| `tests/` | Pruebas con agentes simulados: no gastan cuota |

`make check` corre todas las verificaciones en Linux y macOS. `tests/windows.ps1` prueba Windows. GitHub Actions corre ambas en cada cambio, siempre con agentes simulados.

## Licencia

[MIT](LICENSE). Hecho por [TrinaxCode](https://trinaxcode.com).
