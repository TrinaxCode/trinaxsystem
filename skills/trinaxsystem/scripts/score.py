#!/usr/bin/env python3
"""Local record for trinaxsystem: the last confirmed team and how each model performed."""
import argparse
import json
import os
import re
import statistics
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

UNIT_ROLES = ("implementation", "high-risk")
TRIPLE = re.compile(r"^[a-z][\w-]*:[\w.:\-/]+@[a-z]+$")
MIN_UNITS = 5


def data_dir():
    base = os.environ.get("TRINAXSYSTEM_DATA")
    return Path(base) if base else Path.home() / ".local/share/trinaxsystem"


def triple(text):
    if not TRIPLE.match(text):
        raise argparse.ArgumentTypeError(f"'{text}' is not agent:model@effort")
    return text


def count(text):
    value = int(text)
    if value < 0:
        raise argparse.ArgumentTypeError("must be 0 or more")
    return value


def cmd_team(args):
    path = data_dir() / "team.json"
    if not args.set:
        if not path.exists():
            print("No saved team.")
            return
        saved = json.loads(path.read_text(encoding="utf-8"))
        print(f"Last confirmed team ({saved['date']}):")
        for name in saved["team"]:
            print(f"  {name}")
        return
    team = list(dict.fromkeys(args.set))
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps({"date": datetime.now().date().isoformat(), "team": team}, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)
    print("Team saved.")


def cmd_add(args):
    row = {
        "at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "project": args.project,
        "unit": args.unit,
        "role": args.role,
        "kind": args.kind,
        "triple": args.triple,
        "minutes": args.minutes,
        "first_pass": args.first_pass == "yes",
        "corrections": args.corrections,
        "result": args.result,
    }
    path = data_dir() / "scores.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(f"Recorded {args.unit}: {args.triple}")


def cmd_report(_args):
    path = data_dir() / "scores.jsonl"
    if not path.exists():
        print("No units recorded yet.")
        return
    groups = defaultdict(list)
    skipped = 0
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            row = json.loads(line)
            key = (row["role"], row["kind"], row["triple"])
            values = {name: row[name] for name in ("result", "first_pass", "corrections", "minutes")}
            if not all(isinstance(values[name], (int, float)) for name in ("first_pass", "corrections", "minutes")):
                raise TypeError
            groups[key].append(values)
        except (json.JSONDecodeError, KeyError, TypeError):
            skipped += 1
    print("role | kind | agent:model@effort | units | done | check passed first time | corrections/unit | median min")
    order = sorted(groups.items(), key=lambda g: (g[0][0], g[0][1], -sum(r["first_pass"] for r in g[1]) / len(g[1])))
    for (role, kind, name), rows in order:
        n = len(rows)
        done = sum(r["result"] == "done" for r in rows)
        first = sum(r["first_pass"] for r in rows)
        fixes = sum(r["corrections"] for r in rows) / n
        minutes = statistics.median(r["minutes"] for r in rows)
        note = "" if n >= MIN_UNITS else "  (too few to judge)"
        print(f"{role} | {kind} | {name} | {n} | {done}/{n} | {first}/{n} | {fixes:.1f} | {minutes:g}{note}")
    if skipped:
        print(f"{skipped} unreadable line(s) ignored in {path}", file=sys.stderr)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    team = sub.add_parser("team", help="show or save the last confirmed team")
    team.add_argument("--set", nargs="+", type=triple, metavar="AGENT:MODEL@EFFORT")
    team.set_defaults(run=cmd_team)

    add = sub.add_parser("add", help="record one finished unit")
    add.add_argument("--project", required=True)
    add.add_argument("--unit", required=True)
    add.add_argument("--role", required=True, choices=UNIT_ROLES)
    add.add_argument("--kind", required=True, choices=("ui", "logic", "data", "tests", "docs", "other"))
    add.add_argument("--triple", required=True, type=triple, help="the agent that did it, agent:model@effort")
    add.add_argument("--minutes", required=True, type=count)
    add.add_argument("--first-pass", required=True, choices=("yes", "no"), help="your first check run passed")
    add.add_argument("--corrections", required=True, type=count, help="times you sent it back")
    add.add_argument("--result", required=True, choices=("done", "blocked", "discarded"))
    add.set_defaults(run=cmd_add)

    sub.add_parser("report", help="compare models by role and kind").set_defaults(run=cmd_report)
    args = parser.parse_args()
    args.run(args)


if __name__ == "__main__":
    main()
