"""Read the quota of fake CLIs that answer in the format of the real ones."""
import os
import sys
import time
import unittest

from _support import IsolatedTestCase, ROOT

CLAUDE = r'''
import sys
assert "/usage" in sys.argv and "CLAUDECODE" not in __import__("os").environ
print("""You are currently using your subscription to power your Claude Code usage

Current session: 17% used · 2h 50m of 5h · resets Dec 14, 5:30am (America/Mexico_City)
Current week (all models): 75% used · day 1 of 7 · resets Dec 20, 12pm (America/Mexico_City)

  90%  Check which models your subagents use""")
'''
CODEX = r'''
import json, sys
assert sys.argv[1:] == ["app-server"]
for line in sys.stdin:
    message = json.loads(line)
    if message.get("method") == "account/rateLimits/read":
        print(json.dumps({"method": "noise"}))
        print(json.dumps({"id": message["id"], "result": {"accountId": "private-id", "rateLimits": {
            "primary": {"usedPercent": 0, "windowDurationMins": 300, "resetsAt": 1797257872},
            "secondary": {"usedPercent": 7, "windowDurationMins": 10080, "resetsAt": 1797725461}}}}), flush=True)
    elif "id" in message:
        print(json.dumps({"id": message["id"], "result": {}}), flush=True)
'''
AGY = r'''
import json, sys
assert sys.argv[1:] == ["usage", "--json"]
print(json.dumps({"command": {"data": {"groups": [
    {"name": "Gemini Models", "buckets": [
        {"window": "weekly", "remaining_fraction": 0.964, "reset_time": "2026-12-21T00:04:54Z"},
        {"window": "5h", "remaining_fraction": 0.05, "reset_time": "2026-12-14T14:20:19Z"}]},
    {"name": "Claude and GPT models", "buckets": [{"window": "weekly", "remaining_fraction": 1}]}]}}}))
'''
COPILOT = r'''
import json, sys
assert "--headless" in sys.argv
length = int(sys.stdin.buffer.readline().split(b":")[1])
sys.stdin.buffer.readline()
message = json.loads(sys.stdin.buffer.read(length))
assert message["method"] == "account.getQuota"
body = json.dumps({"id": message["id"], "result": {"quotaSnapshots": {
    "chat": {"isUnlimitedEntitlement": True, "remainingPercentage": 100},
    "premium_interactions": {"isUnlimitedEntitlement": False, "remainingPercentage": 25.5,
                             "resetDate": "2027-01-01T00:00:00.000Z"}}}}).encode()
sys.stdout.buffer.write(b"Content-Length: %d\r\n\r\n" % len(body) + body)
'''
# Full-screen programs: they need a terminal, draw with escape codes and start slowly.
SCREEN = r'''
import os, sys, time, tty
assert sys.stdin.isatty() and sys.stdout.isatty()
tty.setcbreak(0)
time.sleep(0.5)
sys.stdout.write("\x1b[2J\x1b[1;1H\x1b[1m❯\x1b[0m "); sys.stdout.flush()
typed = ""
while not typed.endswith(("\r", "\n")):
    typed += os.read(0, 100).decode()
assert typed.strip() == "/usage", typed
sys.stdout.write(%r); sys.stdout.flush()
time.sleep(60)
'''
GROK = SCREEN % (
    "\x1b[5;3HWeekly limit (SuperGrok)\x1b[6;3H\x1b[31m█████░\x1b[0m  98%\x1b[7;3HResets: December 16, 12:39   │"
)
COMMAND_CODE = SCREEN % (
    " USAGE \r\nLoading…\r\n\x1b[4;1H USAGE  Go Plan · active\r\n███████░░░ \x1b[1m64% used\x1b[0m\r\n"
    "336 requests this month · 22 days to renew\r\nUsage limits\r\n"
    "5-hour  ██░░░ 8% · resets in 4h 42m\r\nWeekly  █░░░░ 4% · resets in 6d 23h\r\n"
)


class QuotaTests(IsolatedTestCase):
    def setUp(self):
        super().setUp()
        self.env["PATH"] = str(self.fake_bin)
        self.env["CLAUDECODE"] = "1"
        self.env["TRINAXSYSTEM_QUOTA_TIMEOUT"] = "6"
        for path in self.fake_bin.iterdir():
            path.unlink()

    def quota(self, *agents):
        result = self.run_command([sys.executable, ROOT / "skills/trinaxsystem/scripts/quota.py", *agents])
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return result.stdout

    def line(self, output, start):
        return next(line for line in output.splitlines() if line.startswith(start))

    def test_claude_reports_what_is_left_of_each_window(self):
        self.executable("claude", CLAUDE)
        line = self.line(self.quota(), "claude |")
        self.assertIn("| tight |", line)
        self.assertIn("5h 83% left, resets Dec 14, 5:30am", line)
        self.assertIn("week (all models) 25% left", line)

    def test_codex_reports_both_windows_and_no_account_data(self):
        self.executable("codex", CODEX)
        output = self.quota()
        line = self.line(output, "codex |")
        self.assertIn("| ok |", line)
        self.assertIn("5h 100% left", line)
        self.assertIn("week 93% left", line)
        self.assertNotIn("private-id", output)

    def test_antigravity_reports_each_group_of_models_apart(self):
        self.executable("agy", AGY)
        output = self.quota()
        self.assertIn("| LOW |", self.line(output, "antigravity (Gemini Models) |"))
        self.assertIn("| ok |", self.line(output, "antigravity (Claude and GPT models) |"))

    def test_copilot_reports_only_the_limit_it_really_has(self):
        self.executable("copilot", COPILOT)
        line = self.line(self.quota(), "copilot |")
        self.assertIn("| tight |", line)
        self.assertIn("month 26% left, resets", line)
        self.assertNotIn("100%", line)

    @unittest.skipIf(os.name == "nt", "needs a pseudo-terminal")
    def test_grok_is_read_from_its_usage_screen(self):
        self.executable("grok", GROK)
        line = self.line(self.quota(), "grok |")
        self.assertIn("| LOW |", line)
        self.assertIn("week 2% left, resets December 16, 12:39", line)

    @unittest.skipIf(os.name == "nt", "needs a pseudo-terminal")
    def test_command_code_is_read_from_its_usage_screen(self):
        self.executable("command-code", COMMAND_CODE)
        line = self.line(self.quota(), "command-code |")
        self.assertIn("| ok |", line)
        self.assertIn("month 36% left, resets in 22 days", line)
        self.assertIn("5h 92% left, resets in 4h 42m", line)
        self.assertIn("week 96% left, resets in 6d 23h", line)

    def test_an_agent_that_cannot_be_read_is_unknown_and_does_not_stop_the_rest(self):
        self.executable("claude", "print('Please log in')")
        self.executable("codex", CODEX)
        output = self.quota()
        self.assertIn("| unknown |", self.line(output, "claude |"))
        self.assertIn("| ok |", self.line(output, "codex |"))

    def test_a_cli_that_hangs_is_unknown_after_the_time_limit(self):
        self.env["TRINAXSYSTEM_QUOTA_TIMEOUT"] = "1"
        self.executable("agy", "import time; time.sleep(60)")
        self.executable("codex", "import time; time.sleep(60)")
        start = time.monotonic()
        output = self.quota()
        self.assertLess(time.monotonic() - start, 8)
        self.assertIn("| unknown |", self.line(output, "antigravity |"))
        self.assertIn("| unknown |", self.line(output, "codex |"))

    def test_only_the_named_agents_are_read_and_missing_ones_are_said(self):
        self.executable("claude", CLAUDE)
        self.executable("codex", CODEX)
        output = self.quota("codex", "grok")
        self.assertNotIn("claude |", output)
        self.assertIn("| ok |", self.line(output, "codex |"))
        self.assertIn("not installed", self.line(output, "grok |"))

    def test_nothing_is_written_in_the_project(self):
        self.executable("claude", CLAUDE)
        self.quota()
        self.assertEqual(list(self.work.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
