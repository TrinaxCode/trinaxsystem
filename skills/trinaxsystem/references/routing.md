# Routing

The complete routing rule for who does each unit and where. It applies to every runtime: Claude Code, Codex, Grok, Antigravity, OpenCode, Pi and Copilot.

## Default team

What to recommend in the team question when there is no saved team. Once the user answers, **only their team is used**.

| Agent | Good default for |
|---|---|
| `antigravity · gemini-4-neon · high` | interface and normal features |
| `codex · gpt-6.1-sol · high` | logic, tests, review |
| `claude · claude-opus-5-5 · high` | high risk, architecture |
| `grok · grok-4.7 · high` | web research, second review |
| `claude · claude-haiku-5-5 · low` | exploration |
| `command-code · deepseek/deepseek-v4.1-flash · high` | well-specified logic, tests and docs; extra review at almost no cost |

Drop the agents that are not installed, and recommend only as many as the job needs.

**OpenCode, Pi, Copilot and DeepSeek Harness** run whatever their user configured, so offer the models the catalog lists for them. A model with efforts `-` is written `agent:model@default`, such as `copilot:auto@default`. The vendor of a model is its maker (`opencode/deepseek-...` is DeepSeek). Free OpenCode models are marked `free`: good for exploration and an extra review. Their catalogs can be long: show the user their saved and configured models, not the whole list.

**Command Code** sells models of many vendors under one plan, so its triples need two checks:

- **Plan.** The catalog ends each of its lines with the lowest plan that includes the model (`plan:go` is the cheapest). Recommend only `plan:go` models unless the user says they have a higher plan.
- **Limits.** Usage is capped in money per 5 hours, week and month, so the price of the model decides how much work fits. On Go, DeepSeek V4.1 Flash allows about 7,700 requests per 5 hours and Kimi K3.1 Pro about 130, which one or two tasks can use up. Recommend DeepSeek V4.1 Flash, or its newer version when the catalog has one; give an expensive model a single hard task, with a fallback.

## Quota

`scripts/quota.py` shows how much each agent has left and a status taken from its tightest window. Weigh every task before assigning it: **heavy** is a feature, many files, high risk or probable corrections; **light** is one or two files, docs, a few tests, a short review or exploration.

| Status | What to give it |
|---|---|
| `ok` | Any task |
| `tight` | Light tasks, one at a time |
| `LOW` | Nothing while another agent of the team can do it; at most one light task, with a fallback |
| `unknown` | Any task, always with a fallback; say that its quota could not be read |

- Between agents that suit a heavy task equally, choose the one with more left. Put `LOW` agents last among the fallbacks.
- When the tight window is the 5-hour one and it resets soon, schedule the task after the reset instead of giving it away.
- You spend the quota of the agent you run on. Keep enough of it to direct, check and commit until the end: when it is not `ok`, delegate the heavy work to the others.
- Quota decides who, never how well: a high-risk task goes to the next strongest model with quota, and a review still comes from another vendor. When the only suitable agents are `LOW`, tell the user when they reset and ask whether to wait or to add another agent.
- Read it again before each phase and before launching a heavy task (`scripts/quota.py codex grok` reads only those). Tell the user when it changes an assignment.

OpenCode, Pi and DeepSeek Harness bill through whichever provider they are set to, so it does not read them: treat them as `unknown`.

It needs network access and, for Grok and Command Code, a terminal: a sandboxed shell or Windows gives `unknown` for them.

## Assign each task

Leave out the agents whose quota does not fit the task. Then apply in order; the first rule that decides wins:

1. **High risk** (authentication, authorization, user data, payments, migrations, concurrency): the strongest model of the team, test-first, one writer at a time on those files.
2. **Review**: an agent from a different vendor than the one that wrote the code. In Command Code, OpenCode, Pi and Copilot the vendor is the maker of the model, not the program. With a single-vendor team, use another of its models and say that the review is not independent.
3. **Exploration and research**: the cheapest agent of the team. Read-only, evidence as `path:line` or URL.
4. **Evidence**: the agent with the best `score.py report` for that kind of task, once it has enough tasks to judge.
5. **Otherwise** the table above, spreading parallel tasks over different agents so that one quota does not stop them all.

Small, already understood edits and phase P0 stay with you, inline.

The fallbacks of a task are the other agents of the team that could take it, in the same order of preference. For a high-risk task, name only agents you would trust with it.

Every delegated task carries: the spec, `## Allowed edit surfaces`, `## Verification`. Writers never commit; the orchestrator checks the diff against the surfaces, runs the verification and commits, in the worktree where the task was done.

## Delegation backend

Take the first row that matches. The user normally works inside Orca: when neither Orca variable is set, say so together with the team question, so they can reopen the session from Orca before work starts.

| Condition | Backend |
|---|---|
| `ORCA_TERMINAL_HANDLE` (Orca terminal) or `ORCA_AGENT_SESSION_ID` (Orca chat) is set, any orchestrator | Orca workers |
| Claude Code outside Orca | subagents `fallback-implementer`, `implementer`, `explorer`, `codex-reviewer`, `grok-reviewer`, `grok-researcher` |
| Any other runtime outside Orca | `ai-fallback` from the shell, plus that runtime's own subagents if it has them, plus Judgment Day if the skill exists there |

### Orca workers

Load the `orchestration` skill and follow its lifecycle. Write each spec to a file, then:

```text
orca orchestration worker-start --environment local --spec-file <task.md> <placement> --agent <agent> --model <model> --effort <effort>
```

Choose the placement per unit:

| Unit | `<placement>` |
|---|---|
| The only writer running, or a read-only worker | `--worktree current` |
| Two or more writers at once, in a Git project | `--worktree new-child --name <unit> --base-branch "$(git rev-parse HEAD)" --setup run` |

Always pass `--base-branch` with the commit: without it Orca starts from the remote's default branch, and the agent works on old code. Commit your own pending changes first, since a worktree only gets what is committed.

Take agent, model and effort from the assigned triple:

| Triple | Flags |
|---|---|
| `codex · gpt-6.2-sol · medium` | `--agent codex --model gpt-6.2-sol --effort medium` |
| `claude · claude-opus-5-5 · high` | `--agent claude --model claude-opus-5-5 --effort high` |
| `grok · grok-4.7 · high` | `--agent grok --model grok-4.7 --effort high` |
| `antigravity · gemini-4-neon · medium` | `--agent antigravity --model gemini-4-neon-medium` (the effort is part of the model id; omit `--effort`) |

- **`command-code` is not launched as an Orca worker**: Orca cannot set its model or effort. Run it with `ai-fallback` (see Shell below) from your own shell, in the background, with the triple and its fallbacks in `--chain`. When another writer runs at the same time, give it its own worktree first, run `ai-fallback` from that folder, and bring it back like any other unit: `orca worktree create --name <unit> --base-branch "$(git rev-parse HEAD)" --setup run --json`.
- **`opencode` is not launched as an Orca worker either** (its effort needs OpenCode 2): run it with `ai-fallback` the same way.
- `pi`: `--agent pi --model deepseek/deepseek-flash --effort high`. `dsh`: `--agent dsh --model deepseek-official/deepseek-flash --effort high`. `copilot`: `--agent copilot --model <id> --effort <effort>`; with model `auto`, omit both. With `@default`, omit `--effort`.
- If Orca rejects a model id, check `orca agent models --agent <agent>`.
- Move to the task's fallback only when the worker does not start or reports that it could not work. After a failed start, read what the command prints before launching anything else.
- At most about 4 workers at once. Keep edit surfaces disjoint even across worktrees: it is what makes the merges clean. Orca wakes you when they report.
- Reviews and exploration: workers with a read-only spec.

#### Bring worktree units back

One unit at a time, in the order they finish:

1. In the unit's worktree (path and branch are in the start receipt): check the diff against the surfaces, run `check`, then commit there.
2. From the feature branch: `git merge --no-ff <unit-branch>`, then run `check` again. Two units can pass alone and fail together. On a conflict, keep the intent of both units, and load `resolving-merge-conflicts` if it is installed.
3. When that passes, release the worker and remove the worktree: `orca worktree rm --worktree path:<path> --delete-branch`. Leave `--force` out: Orca then refuses while there are uncommitted changes, and keeps the branch if it was not merged. If the receipt says the branch was preserved, find out why before going on.

Keep the worktree of a blocked unit and report it. Discard unmerged work only when the user says so.

### Claude Code subagents

- `fallback-implementer`, `codex-reviewer`, `grok-reviewer`, `grok-researcher`: add a `## Chain` section with the assigned triple and its fallbacks in `ai-fallback` form.
- `implementer`, `explorer`: only when the triple's agent is `claude`; pass its model and effort to the Agent tool. For another agent, run `ai-fallback` with the triple.

### Shell (`ai-fallback`)

Write the task to a file, then run from the repository root:

```bash
ai-fallback --mode implement --chain codex:gpt-6.2-sol@medium,claude:claude-sonnet-5-5@high --prompt-file task.md --surfaces "src/feature tests/feature"
ai-fallback --mode readonly --chain grok:grok-4.7@high --prompt-file review.md
```

- Always pass `--chain` with the assigned triple and its fallbacks as `agent:model@effort`, in order. Nothing outside the chain is tried.
- Keep prompt files outside the repository.
- From PowerShell or cmd on Windows, keep `"`, `&`, `|`, `<`, `>`, `^` and `%` out of the arguments, because cmd would interpret them. Free text goes in the prompt file.
- A run can take up to 30 minutes per provider: run it in the background if your shell limits foreground time, and wait for it to finish.
- Always pass `--surfaces` for implementation; it is required when several writers share a tree.
- Readonly is enforced by each CLI: a sandbox (Codex, DeepSeek Harness), denied tools (OpenCode, Copilot), only reading tools (Claude, Pi) or plan mode. Pi and Command Code writers have no permission limits at all.
- Output starts with `AI_FALLBACK provider=<p> model=<m> attempts=<n>`, plus `effort=<e>` when the triple sets one; stderr lists skipped providers. Exit 3 means the chain is exhausted: mark the unit blocked and report it.

## Review

1. **Judgment Day** for risky units, when the `judgment-day` skill exists in the runtime: two blind judges on the strongest model of the team, fix only confirmed findings.
2. **Cross-vendor review**, assigned by the rules above.
3. Verify every finding against the code before acting on it.

A headless reviewer in readonly mode may have no shell. List the files to read, ask it to reason from the code, and require the complete finding list in its final message. An answer without findings or an explicit "no findings" is not a review: send it back with a sharper request.

## Web research

Context7 first for library documentation. Then the agent assigned to research. Verify each source before relying on it.

## Failures

- The next provider is used only when the current one is **unavailable**: missing, error exit, timeout, empty output, quota or login message, or nothing changed inside the surfaces. Quality never moves the chain.
- A failed or exhausted unit never sends the following units to a more expensive model, and never brings in an agent outside the team. Each unit is routed by its own risk.
- Diagnose a failed unit before retrying it, with a changed spec or a smaller scope. Report it if it stays blocked.
- Always report which provider did each unit and which were skipped, with the reason.
