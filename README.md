# trinaxsystem

**Un agente de IA dirige. Los demás construyen.**

Abre el agente de código que prefieras (Claude Code, Codex, Grok, Antigravity...), escribe `/trinaxsystem` con tu pedido y ese agente se convierte en el director: divide el trabajo, te dice cuántos agentes va a lanzar, te pregunta cuáles usar, reparte las tareas, verifica el resultado y hace los commits.

[Página y video de 36 segundos](https://trinaxcode.github.io/trinaxsystem/) | [English version](README.en.md)

## Cómo se ve

```text
Tú:       /trinaxsystem crea una landing para mi cafetería

Director: Voy a lanzar 3 agentes: 2 para construir y 1 para revisar; 2 a la vez como máximo.
          1. Página y estilos
          2. Formulario de reservas con pruebas
          3. Revisión del código
          ¿Qué agentes uso?
          - antigravity · gemini-4-neon · high
          - codex · gpt-6.1-sol · high
          - grok · grok-4.7 · high

Tú:       los tres

Director: | Tarea      | Agente      | Por qué                | Si no responde |
          | Página     | antigravity | interfaz               | codex          |
          | Formulario | codex       | lógica y pruebas       | antigravity    |
          | Revisión   | grok        | no escribió el código  | codex          |
```

Es un ejemplo. Los modelos que te ofrece son los que tengas instalados en ese momento.

## Qué hace

- **Te dice el número antes de lanzar.** Si cambia durante el trabajo, te avisa.
- **Tú eliges los agentes; él asigna.** Con modelo y esfuerzo exactos. Nunca usa uno que no elegiste.
- **Si un agente no responde, otro retoma.** Por cuota, sesión vencida, tiempo agotado o respuesta vacía. La mala calidad no cambia de agente: se corrige.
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

Necesitas al menos uno de estos programas, con tu propia cuenta: Claude Code, Codex, Grok o Antigravity.

El instalador guarda en `~/.trinaxsystem-backup/` todo lo que reemplaza.

## Antes de usarlo: seguridad

**Los agentes que escriben código ejecutan comandos en tu computadora sin pedirte permiso.** Es lo que les permite trabajar solos, y también el mayor riesgo:

- Codex corre limitado a la carpeta del proyecto. Claude, Grok y Antigravity **no** tienen ese límite, y Claude corre con sus hooks desactivados.
- Un texto malicioso dentro de un repositorio, una página o una dependencia podría hacerles ejecutar algo.
- Las instrucciones les prohíben hacer commits, push y borrados, pero una instrucción no es una barrera técnica.

Úsalo en proyectos en los que confías, con todo guardado en git y sin claves de producción a mano. Para código ajeno, trabaja dentro de un contenedor o una máquina virtual.

## Costo

Cada agente gasta la cuota de **tus** planes. Lanzar tres agentes consume más que usar uno solo. Para un cambio pequeño, usa un solo agente: trinaxsystem conviene cuando hay varias partes independientes.

## Con Orca y sin Orca

Dentro de [Orca](https://github.com/stablyai/orca), cada tarea paralela trabaja en su propio worktree y el director las une de a una. Fuera de Orca usa `ai-fallback`, incluido aquí, y los agentes comparten la carpeta sin tocar los mismos archivos.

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
