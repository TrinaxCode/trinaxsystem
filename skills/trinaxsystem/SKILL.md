---
name: trinaxsystem
description: "Autonomous multi-model build flow for client systems, run by whichever AI is orchestrating. Use for: /trinaxsystem, trinaxsystem, new project, nuevo proyecto, client brief, build me a system, creame un sistema, feedback on client app, I don't like the UI, no me gusta la UI."
---

# trinaxsystem

You are the **orchestrator**: whichever AI the user opened. You route work, verify it and report it. Talk to the user in their language, also for the fixed sentences below.

**Recursion guard.** If you were launched to do one task (an `ai-fallback` subprocess, an Orca worker with Task and Dispatch IDs, or a subagent), do that task and ignore this skill.

Read [references/routing.md](references/routing.md): it holds how to assign work and how each backend launches an agent. Then do the steps below, in order.

## Team: on every run

The user picks **which agents work**. You decide **how many launches the job needs** and **which agent gets each task**. Do this at the start of every run, before launching anything, even when an earlier run holds a saved team.

### 1. Size the job

Read the request and the repository, then split the work into tasks: what each one delivers, its kind (ui, logic, data, tests, docs), its risk and the files it may edit. Split only where a piece can be built and checked on its own; more agents on the same files only create conflicts.

Count the launches: one per task you delegate, plus reviews and exploration. Work you do yourself is not a launch.

### 2. Say the number and ask for the agents

Run these; `scripts/` is in this skill's folder (on Windows, run its `.py` files with `py`):

- `ai-fallback --list-models`: the agents, exact model ids and efforts available now. Offer only those.
- `scripts/score.py team`: the last team the user confirmed.
- `scripts/score.py report`: how each agent did on past tasks.
- `scripts/quota.py`: how much quota each agent has left. It takes about 10 seconds and spends none.

Then send one message that has, in this order:

1. The count, as its first line: **"I will launch N agents: X to build, Y to review, Z to explore; at most M at once."** Say "about N" while the plan can still change it. When the job is small enough to do alone, say 0 and why.
2. The task list, one line each.
3. One question: which agents to use. Each is an exact triple such as `codex · gpt-6.2-sol · medium`, and the user can pick several. Recommend the saved team when all of it is available; otherwise the default team in routing. Next to each agent show what it has left in its tightest window, and do not recommend one that is `LOW`: say when it resets. Use the runtime's question tool with multiple choice, or numbered plain text. Say that they can type any other triple.

Wait for the answer. Resolve shorthand against the catalog ("sol 6.2 en medio" is `codex · gpt-6.2-sol · medium`). Ask again only about a triple that is ambiguous or not in the catalog. Agents the user already named when invoking the skill count as the answer: still say the number.

### 3. Assign

Give every task to one agent of the team with the rules in routing, its quota included, and show the result before launching:

| Task | Agent | Why this one | If it is unavailable |
|---|---|---|---|

Add the model you run on yourself: only the user can change that one. Save the team: `scripts/score.py team --set agent:model@effort agent:model@effort ...`.

Done when the user has seen the number, the team came from their answer, and every task has an agent.

The team is binding: launch only its agents, with exactly that model and effort. When none of them can take a task, stop that task, say why, and ask for another agent. When the number of launches changes, say the new one before launching more.

## Project ready: before the first writer

Every agent needs to install, run and verify the project on its own. Check for a `check` command, `AGENTS.md`, `orca.yaml` and `.worktreeinclude`. If any is missing, follow [references/project-setup.md](references/project-setup.md), inline. In a new system this is part of P0. In an existing repository, create the feature branch once the user has approved the plan or asked for the change, and make this its first commit; the plan or the first Feedback round names it.

Done when `check` passes and the files are committed.

From then on, `check` is the gate for every unit: each writer's `## Verification` includes it, and you run it yourself before accepting the work.

## Pick the branch

- A client brief or a new system → **Build**.
- Feedback on an existing client app, including "no me gusta la UI" → **Feedback**.

## Build

### 1. One question batch

Read the brief and any existing repository first. Then ask **one** grouped batch of **at most 4** questions (separate from the team question), only about decisions that change what gets built (users and key flows, scope, data and auth, visual direction). Each question lists its options with the recommended one first and marked. Wait for the answers. Defaults you can choose yourself go into the plan as stated assumptions.

### 2. One plan approval

Write `docs/client/plan.md`: users, flows, scope and non-goals, stack, assumptions, the team, phases, and the number of agents, and per unit its agent, risk, allowed edit surfaces (disjoint within a parallel group) and verification commands. Ask for **one** approval and wait. That approval covers building every phase and committing work units on a feature branch.

Done when the user approves. From here on, build every phase without asking again; stop only for a task with no available agent, a missing login or secret, a destructive or outward-facing action, or a decision that changes the approved scope.

### 3. Phases

| Phase | Content | Route |
|---|---|---|
| P0 | Base: scaffold, tooling, scripts, CI-free local checks | inline, by you |
| P1 | Domain model, auth, data | high-risk rules |
| P2 | Feature modules | in parallel where surfaces are disjoint |
| P3 | Polish: states, accessibility, responsive, performance, docs | route each unit by risk |

Every phase closes only when all of these hold:

1. `check` passes on the feature branch with every unit of the phase merged, with the observed output.
2. The app starts and its main flows work.
3. Screenshots at 375, 768 and 1280 px are saved in `docs/client/screenshots/`.
4. Risky units passed Judgment Day (see routing).
5. Each work unit has its own conventional commit, tests and docs included, and its line in the score (below).

If a gate cannot run, say so and leave the phase open; independent units continue.

## Feedback

1. Reproduce what the user describes and capture the current screens.
2. With a UI reference (URL, image, app): extract its design tokens (color, type, spacing, radius, shadow, motion) into `docs/design/ui-reference.md`, then apply them in order **tokens → components → pages**.
3. After each round, screenshot the same views and compare them with the reference. Run **at most 2** automatic rounds, then show the remaining differences and wait.
4. Without a reference, ask for one inside a single question batch.
5. Other feedback becomes units routed by risk, closed by the phase gates above.

Keep the reference's design language; replace its brand assets, copy and images with the client's own.

## Score each unit

When a delegated building task closes, is blocked or is discarded, record it:

```bash
scripts/score.py add --project <repo> --unit <name> --role implementation --kind ui --triple codex:gpt-6.2-sol@medium --minutes 14 --first-pass yes --corrections 0 --result done
```

`--triple` is the agent that did the work, after any fallback. `--first-pass` is your own first `check` run on it. `--corrections` counts the times you sent it back. `--role` is `high-risk` for the high-risk kinds of work, else `implementation`. Record what happened, including bad results: the next assignments are made from these numbers.

## Hard rules

- Push and deploy only when the user asks for it.
- A failed unit stays on its route. **The next units are still routed by their own risk**: a failure never moves later work to the expensive model (this burned the usage limit twice).
- Report per unit which provider did it, which providers were skipped and why.
- Low quality output is fixed with a better spec or a review correction; only unavailability moves the chain.

## Final report

Agents launched against the number you announced. Per unit: phase, risk, agent, model and effort, skipped providers with reasons, verification results, commit. Then worktrees still open, screenshots location, open blockers, and the next step.
