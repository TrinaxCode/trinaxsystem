# Project setup

A repository is **ready** when a new agent in a new worktree can install, run and verify it without being told how. Check the four items below, create only what is missing, and extend existing files instead of replacing them.

| Item | Ready when |
|---|---|
| `check` command | One command runs lint, typecheck, tests and build, and exits non-zero when any of them fails. Use the project's own runner (`npm run check`, `make check`, `just check`) and include only the steps the stack has. |
| `AGENTS.md` | It holds the project facts below, in the language of the project's docs. |
| `orca.yaml` | `scripts.setup` installs dependencies from the lockfile and `setupAgentStartupPolicy` is `wait-for-setup`. |
| `.worktreeinclude` | It lists every gitignored file the app needs to run, such as `.env.local`. Literal paths only, no globs. |

## AGENTS.md

Keep it under about 60 lines. Write what an agent cannot find by looking:

- what the project is and who uses it, in two sentences;
- the `check` command, and how to open the app without credentials if that exists;
- where each kind of code goes;
- invariants and the reason behind each one (money types, saved data formats, permissions, legal rules);
- the high-risk paths, where only one agent writes at a time;
- which document to read before which kind of change.

Confirm each statement against the code before writing it. Leave blocks that tools generate untouched.

## orca.yaml

npm example; use the lockfile install of the project's own stack, such as `uv sync --locked` or `go mod download`.

```yaml
scripts:
  setup: |
    npm ci --no-audit --no-fund
setupAgentStartupPolicy: wait-for-setup
```

Install into each worktree; do not share `node_modules` between them, because units can change dependencies.

## Verify and commit

1. Run `check` from a clean install and read the result. If it was already failing before your change, report that and ask whether to fix it first.
2. Commit the files on the feature branch as `chore: prepare project for agent worktrees`. Orca reads `orca.yaml` from the commit a worktree starts from, so worktrees created before this commit get no dependencies.

Read variable names from the code, not from `.env` files, and never print their values.
