# trinaxsystem

**One AI agent leads. The others build.**

Open the coding agent you prefer (Claude Code, Codex, Grok, Antigravity...), type `/trinaxsystem` with your request, and that agent becomes the lead: it splits the work, tells you how many agents it will launch, asks which ones to use, assigns the tasks, verifies the result and commits.

[Website and 37-second video](https://trinaxcode.github.io/trinaxsystem/en/) | [Versión en español](README.md)

## What it looks like

```text
You:  /trinaxsystem build a landing page for my café

Lead: I will launch 3 agents: 2 to build and 1 to review; at most 2 at a time.
      1. Page and styles
      2. Booking form with tests
      3. Code review
      Which agents do I use?
      - antigravity · gemini-4-neon · high
      - codex · gpt-6.1-sol · high
      - grok · grok-4.7 · high

You:  all three

Lead: | Task   | Agent       | Why                     | If it does not answer |
      | Page   | antigravity | interface               | codex                 |
      | Form   | codex       | logic and tests         | antigravity           |
      | Review | grok        | did not write the code  | codex                 |
```

This is an example. It offers the models you have installed at that moment.

## What it does

- **Says the number before launching.** If it changes along the way, it tells you.
- **You pick the agents; it assigns.** With the exact model and effort. It never uses one you did not pick.
- **If an agent is unavailable, another takes over.** Quota, expired login, timeout or an empty answer. Low quality does not move a task: it goes back with corrections.
- **The review comes from another vendor.** Whoever wrote the code does not approve it. With a single-vendor team, another of its models reviews and it tells you the review is not independent.
- **One `check` command decides.** If the project has none, it creates one before starting.
- **Learns from your projects.** It records locally how each agent did and uses that to assign better.

## Install

### Linux and macOS

```bash
git clone https://github.com/TrinaxCode/trinaxsystem.git
cd trinaxsystem
./install.sh --dry-run   # shows what it would do
./install.sh
```

You need `git`, `bash`, `python3` and `jq`. On macOS install `coreutils` too.

### Windows

In PowerShell:

```powershell
winget install Git.Git Python.Python.3.13 jqlang.jq   # only what is missing
git clone https://github.com/TrinaxCode/trinaxsystem.git
cd trinaxsystem
powershell -ExecutionPolicy Bypass -File install.ps1 -DryRun      # shows what it would do
powershell -ExecutionPolicy Bypass -File install.ps1 -AddToPath
```

It uses the Git Bash that comes with Git for Windows; you need neither WSL nor administrator rights. `-AddToPath` adds `%USERPROFILE%\.local\bin` to your PATH: open a new terminal afterwards.

### Everywhere

You need at least one of these CLIs with your own account: Claude Code, Codex, Grok or Antigravity.

Anything the installer replaces is kept in `~/.trinaxsystem-backup/`.

## Read this first: security

**The agents that write code run commands on your computer without asking.** That is what lets them work alone, and it is also the main risk:

- Codex is limited to the project folder. Claude, Grok and Antigravity are **not**, and Claude runs with its hooks disabled.
- Malicious text inside a repository, a web page or a dependency could make them run something.
- Their instructions forbid commits, pushes and deletions, but an instruction is not a technical barrier.

Use it on projects you trust, with everything committed and no production keys within reach. For code you do not trust, work inside a container or a virtual machine.

## Cost

Each agent spends the quota of **your** plans. Three agents use more than one. For a small change use a single agent: trinaxsystem pays off when there are several independent parts.

## With and without Orca

Inside [Orca](https://github.com/stablyai/orca), each parallel task works in its own worktree and the lead merges them one at a time. Outside Orca it uses `ai-fallback`, included here, and the agents share the folder without touching the same files.

It integrates, when present, with Orca's `orchestration` skill and the `judgment-day` skill from [gentle-ai](https://github.com/Gentleman-Programming/gentle-ai). They are not part of this repository.

## What is inside

| Path | What it is |
|---|---|
| `skills/trinaxsystem/` | The skill: the flow, the assignment rules and the score |
| `bin/ai-fallback` | Hands a task to the next agent when one is unavailable |
| `agents/claude/` | Subagents for Claude Code outside Orca |
| `docs/` | The website, in Spanish and English |
| `tests/` | Tests with fake agents: they spend no quota |

## Development

`make check` runs the linters and the tests. `tests/windows.ps1` tests Windows. GitHub Actions runs both on every change. The tests use fake agents and spend no quota.

## License

[MIT](LICENSE). Made by [TrinaxCode](https://trinaxcode.com).
