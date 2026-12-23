<h1 align="center">trinaxsystem</h1>

<p align="center">
  <a href="https://github.com/TrinaxCode/trinaxsystem/stargazers"><img src="https://img.shields.io/github/stars/TrinaxCode/trinaxsystem?style=flat&amp;label=%E2%98%85&amp;color=3d5afe" alt="GitHub stars"></a>
  <a href="https://github.com/TrinaxCode/trinaxsystem/actions/workflows/check.yml"><img src="https://img.shields.io/github/actions/workflow/status/TrinaxCode/trinaxsystem/check.yml?branch=main&amp;label=CI" alt="Test status"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-3d5afe" alt="license: MIT"></a>
  <img src="https://img.shields.io/badge/Windows%20%7C%20macOS%20%7C%20Linux-0e7f71" alt="Windows, macOS, Linux">
</p>

<p align="center"><sub><a href="README.md">Español</a> | <strong>English</strong></sub></p>

<p align="center">
  <strong>One AI agent leads. The others build.</strong><br>
  Open the coding agent you prefer and type <code>/trinaxsystem</code> with your request. That agent splits the work, asks you which agents to use, hands out the tasks to Claude Code, Codex, Grok, Antigravity, Command Code, OpenCode, Pi, Copilot and DeepSeek Harness, checks the result and makes the commits.
</p>

<h3 align="center"><a href="#install">Install</a> &nbsp;|&nbsp; <a href="https://trinaxcode.github.io/trinaxsystem/en/">Project page</a> &nbsp;|&nbsp; <a href="https://www.youtube.com/shorts/OOWUQ5Q3-y8">37-second video</a></h3>

<p align="center">
  <a href="https://trinaxcode.github.io/trinaxsystem/en/#run-recording"><img src="docs/media/demo/hero-en.webp" alt="trinaxsystem asks which agents to use; next to it, the order page they built and the final table with each task, its agent and its commit" width="960"></a>
</p>

```bash
git clone https://github.com/TrinaxCode/trinaxsystem.git
cd trinaxsystem
./install.sh
```

On Windows use `install.ps1`: the steps are in [Install](#install). Then open your agent in a project and type `/trinaxsystem` with your request.

> **Works best with [Orca](https://github.com/stablyai/orca).** Orca is an open-source IDE for running several agents at once, each in its own worktree. With Orca, trinaxsystem hands out parallel tasks without the agents sharing a folder and merges them one at a time. It also works without Orca: see [With and without Orca](#with-and-without-orca).

## See it work

We recorded a real run. The request: add the menu with prices and an order calculator to the website of a coffee shop, with 10% off from 3 coffees. The run took 19 minutes with three agents; the review alone took more than 10.

### It says how many agents and you choose

Before spending your quota it announces the number: two to build and one to review. You tick the ones you want, each with its exact model and effort. It never uses one you did not pick.

<p align="center"><img src="docs/media/demo/ask-en.webp" alt="The lead announces 3 agents, and antigravity, codex and grok are picked from a list" width="860"></p>

### They build at the same time

Codex writes the calculation and its tests while Antigravity makes the page. Each one has its own files, so they do not get in each other’s way. The lead runs the tests before accepting each part.

<p align="center"><img src="docs/media/demo/build-en.webp" alt="Two agents work in parallel and the lead checks each delivery" width="860"></p>

### Another vendor reviews

Grok did not write the code, so Grok reviews it. It found three weak spots in the tests, and they were fixed before delivery. At the end you see who did each task and which commit holds it.

<p align="center"><img src="docs/media/demo/review-en.webp" alt="Grok delivers the review, the lead fixes the findings and shows the final table" width="860"></p>

### This is what they delivered

The page working, with 17 tests and 2 commits on a branch. The third coffee triggers the discount.

<p align="center"><img src="docs/media/demo/app-en.webp" alt="The coffee shop page: three coffees are added and the 10% discount appears" width="860"></p>

### If one agent cannot work, another does

When an agent has no quota, its session expired, it times out or it answers nothing, the task goes to the next agent you picked. In this separate recording we asked Codex for a model that does not exist to force the switch, and Grok answered. Low quality does not change the agent: it gets corrected.

<p align="center"><img src="docs/media/demo/relay-en.webp" alt="ai-fallback reports that codex is unavailable and grok answers the question" width="860"></p>

<sub>These are real recordings of the terminal and the page, sped up; the clock shows real time. Only details of the account in use were hidden. Your times will depend on the request and the agents. The models it offers are the ones you have installed.</sub>

## The video

The story of an AI that said “done” when it was not, and the other one that caught it: [TikTok](https://www.tiktok.com/@trinaxcode/video/7718993028366552338) | [YouTube](https://www.youtube.com/shorts/OOWUQ5Q3-y8) | [Instagram](https://www.instagram.com/reel/Dg6eUzdopuG/) | [X](https://x.com/TrinaxCode/status/2132311524895027546) | [LinkedIn](https://www.linkedin.com/posts/trinaxcode_an-ai-told-me-done-everything-works-it-ugcPost-7538082621453479936-hH69/)

## What it does

- **Says the number before launching.** If it changes along the way, it tells you.
- **You pick the agents; it assigns.** With the exact model and effort. It never uses one you did not pick.
- **If an agent is unavailable, another takes over.** Quota, expired login, timeout or an empty answer. Low quality does not move a task: it goes back with corrections.
- **Looks after your quotas.** Before assigning, it checks how much each agent has left. One that is running out gets light tasks or none, and the heavy work goes to the agents with room.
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

You need at least one of these CLIs with your own account: Claude Code, Codex, Grok, Antigravity, Command Code, OpenCode, Pi, GitHub Copilot CLI or DeepSeek Harness. Command Code, OpenCode and Pi give you DeepSeek and other open models, even local or free ones depending on your setup. Any of them can lead and can also do the work.

Anything the installer replaces is kept in `~/.trinaxsystem-backup/`.

## Read this first: security

**The agents that write code run commands on your computer without asking.** That is what lets them work alone, and it is also the main risk:

- Codex and DeepSeek Harness are limited to the project folder, and Copilot only touches files in it, though its commands have no such limit. Claude, Grok, Antigravity, Command Code, OpenCode and Pi are **not** limited, and Claude runs with its hooks disabled.
- Malicious text inside a repository, a web page or a dependency could make them run something.
- Their instructions forbid commits, pushes and deletions, but an instruction is not a technical barrier.

Use it on projects you trust, with everything committed and no production keys within reach. For code you do not trust, work inside a container or a virtual machine.

## Cost

Each agent spends the quota of **your** plans. Three agents use more than one. For a small change use a single agent: trinaxsystem pays off when there are several independent parts.

## With and without Orca

trinaxsystem works best with [Orca](https://github.com/stablyai/orca) (open source). Inside Orca, each parallel task works in its own worktree and the lead merges them one at a time: two agents never write in the same folder. Outside Orca it uses `ai-fallback`, included here, and the agents share the folder without touching the same files. It stays complete, just without that isolation.

To install Orca, follow the instructions in its [repository](https://github.com/stablyai/orca). trinaxsystem does not need it to work.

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
