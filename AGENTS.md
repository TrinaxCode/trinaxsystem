# trinaxsystem

A skill that turns whichever AI coding agent the user opened into the lead of a team of agents, plus the script that moves a task to another provider when one is unavailable. Used by developers who already have two or more AI CLIs installed.

## Verification

`make check` runs the linters and the tests. They use fake CLIs and a temporary HOME: they must never call a real provider or touch the real home folder. `tests/windows.ps1` does the same on Windows and only runs in GitHub Actions.

## Where things go

- `skills/trinaxsystem/SKILL.md`: the flow. `references/`: what only some branches need. Keep both short: every line costs tokens on every run.
- `skills/trinaxsystem/scripts/score.py`: saved team and score. Standard library only.
- `skills/trinaxsystem/scripts/quota.py`: what each agent has left, read from its own CLI. It parses their screens and answers, so check it against the real CLIs when one changes. It never reads credentials.
- `bin/ai-fallback`: the provider chain. Bash and standard tools only.
- `agents/claude/`: subagents for Claude Code outside Orca.
- `docs/`: the landing page, static and without a build step. `docs/index.html` is Spanish and `docs/en/index.html` English: change both, with the texts of `main.js` in its `TEXT` table. `lang.js` offers the other language and never redirects. `docs/media/demo/` (READMEs) and `docs/media/run-*` (landing) are recordings of real runs: the times, findings and commits written next to them come from those runs, so new recordings need new numbers.

## Invariants

- The fallback moves on only when a provider is **unavailable**, never because of quality.
- Only the team the user picked is launched, with that exact model and effort.
- The number of agents is announced before launching.
- Writers never commit. The lead verifies and commits.
- No secrets, personal paths or email addresses in the repository.
