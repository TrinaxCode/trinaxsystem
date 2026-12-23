"""Test the score command against disposable local data."""
import json
import sys
import unittest

from _support import IsolatedTestCase, ROOT


SCORE = ROOT / "skills/trinaxsystem/scripts/score.py"
TRIPLE = "codex:test-model@high"


class ScoreTests(IsolatedTestCase):
    def score(self, *args):
        return self.run_command([sys.executable, SCORE, *args])

    @property
    def data(self):
        return self.home / ".local/share/trinaxsystem"

    def assert_ok(self, result):
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(self.calls(), [])

    def add(self, unit="unit-1", minutes=12, first_pass="yes", corrections=0, result="done", **extra):
        options = {
            "project": "fixture-project", "unit": unit, "role": "implementation",
            "kind": "tests", "triple": TRIPLE, "minutes": minutes,
            "first-pass": first_pass, "corrections": corrections, "result": result,
        }
        options.update(extra)
        args = ["add"]
        for name, value in options.items():
            args.extend(["--" + name, str(value)])
        return self.score(*args)

    def test_no_data_reports_empty_without_creating_data(self):
        team = self.score("team")
        report = self.score("report")
        self.assert_ok(team)
        self.assert_ok(report)
        self.assertIn("No saved team.", team.stdout)
        self.assertIn("No units recorded yet.", report.stdout)
        self.assertFalse(self.data.exists())

    def test_save_and_show_team_preserves_order_and_exact_triples(self):
        names = [TRIPLE, "claude:test-sonnet@medium"]
        self.assert_ok(self.score("team", "--set", *names))
        saved = json.loads((self.data / "team.json").read_text())
        self.assertEqual(saved["team"], names)
        shown = self.score("team")
        self.assert_ok(shown)
        self.assertIn("Last confirmed team (" + saved["date"] + "):", shown.stdout)
        self.assertEqual(shown.stdout.splitlines()[1:], ["  " + name for name in names])

    def test_model_with_a_colon_and_no_effort_of_its_own_is_accepted(self):
        result = self.score("team", "--set", "pi:ollama/qwen2.5-coder:7b@default")
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_team_duplicates_are_removed_in_first_seen_order(self):
        other = "grok:test-model@low"
        self.assert_ok(self.score("team", "--set", TRIPLE, other, TRIPLE, other))
        self.assertEqual(json.loads((self.data / "team.json").read_text())["team"], [TRIPLE, other])

    def test_invalid_triple_is_rejected_without_writing(self):
        for value in ("codex", "codex:model", "codex:model@", "codex model@high"):
            with self.subTest(value=value):
                result = self.score("team", "--set", value)
                self.assertEqual(result.returncode, 2)
                self.assertIn("is not agent:model@effort", result.stderr)
                self.assertFalse(self.data.exists())
                self.assertEqual(self.calls(), [])

    def test_add_and_report_aggregate_real_records(self):
        self.assert_ok(self.add(unit="first", minutes=10))
        self.assert_ok(self.add(unit="second", minutes=30, first_pass="no", corrections=2, result="blocked"))
        rows = [json.loads(line) for line in (self.data / "scores.jsonl").read_text().splitlines()]
        self.assertEqual([row["unit"] for row in rows], ["first", "second"])
        self.assertEqual([row["first_pass"] for row in rows], [True, False])
        self.assertEqual(rows[0]["project"], "fixture-project")
        report = self.score("report")
        self.assert_ok(report)
        self.assertIn("implementation | tests | " + TRIPLE + " | 2 | 1/2 | 1/2 | 1.0 | 20", report.stdout)

    def test_corrupt_json_line_is_ignored_while_valid_records_are_reported(self):
        self.assert_ok(self.add())
        with (self.data / "scores.jsonl").open("a") as handle:
            handle.write("{broken JSON\n")
            handle.write('{"unexpected": "shape"}\n')
        report = self.score("report")
        self.assert_ok(report)
        self.assertIn(TRIPLE + " | 1 | 1/1", report.stdout)
        self.assertIn("2 unreadable line(s) ignored", report.stderr)

    def test_fewer_than_five_tasks_are_flagged_and_five_are_not(self):
        for index in range(4):
            self.assert_ok(self.add(unit="unit-" + str(index)))
        few = self.score("report")
        self.assert_ok(few)
        self.assertIn("too few to judge", few.stdout)
        self.assert_ok(self.add(unit="unit-4"))
        enough = self.score("report")
        self.assert_ok(enough)
        self.assertIn(TRIPLE + " | 5 | 5/5", enough.stdout)
        self.assertNotIn("too few to judge", enough.stdout)

    def test_data_directory_override_stays_inside_temporary_home(self):
        custom = self.home / "custom data"
        self.env["TRINAXSYSTEM_DATA"] = str(custom)
        self.assert_ok(self.score("team", "--set", TRIPLE))
        self.assertTrue((custom / "team.json").is_file())
        self.assertFalse(self.data.exists())

    def test_negative_counts_are_rejected(self):
        for field in ("minutes", "corrections"):
            with self.subTest(field=field):
                result = self.add(**{field: -1})
                self.assertEqual(result.returncode, 2)
                self.assertIn("must be 0 or more", result.stderr)
                self.assertFalse(self.data.exists())

    def test_incomplete_score_row_is_ignored_without_crashing_report(self):
        self.assert_ok(self.add())
        with (self.data / "scores.jsonl").open("a") as handle:
            row = {"role": "implementation", "kind": "tests", "triple": TRIPLE}
            handle.write(json.dumps(row) + "\n")
            row.update(result="done", first_pass=None, corrections=0, minutes=1)
            handle.write(json.dumps(row) + "\n")
        report = self.score("report")
        self.assert_ok(report)
        self.assertIn("2 unreadable line(s) ignored", report.stderr)
        self.assertIn(TRIPLE + " | 1 | 1/1", report.stdout)
