"""Exercise provider selection through fake CLIs, never real accounts."""
import json
import unittest

from _support import IsolatedTestCase, ROOT


class FallbackTests(IsolatedTestCase):
    def setUp(self):
        super().setUp()
        result = self.run_command(["git", "init", "-q"])
        self.assertEqual(result.returncode, 0, result.stderr)
        self.prompt = self.base / "task prompt.txt"
        self.prompt.write_text("Complete this isolated test task.\n")

    def fallback(self, chain="claude,codex,grok,antigravity", mode="readonly", surfaces=None, timeout=2):
        args = [
            "bash", ROOT / "bin/ai-fallback", "--mode", mode,
            "--prompt-file", self.prompt, "--chain", chain,
            "--timeout", str(timeout),
        ]
        if surfaces is not None:
            args.extend(["--surfaces", surfaces])
        return self.run_command(args)

    def assert_provider(self, result, provider, calls):
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertTrue(result.stdout.startswith("AI_FALLBACK provider=" + provider + " "), result.stdout)
        self.assertEqual([call["cli"] for call in self.calls()], calls)

    def test_first_provider_success_does_not_call_any_other(self):
        result = self.fallback()
        self.assert_provider(result, "claude", ["claude"])
        self.assertIn("attempts=1", result.stdout)
        self.assertIn(self.prompt.read_text(), self.calls()[0]["prompt"])
        self.assertIn("READ-ONLY task", self.calls()[0]["prompt"])

    def test_error_exit_moves_to_next_provider(self):
        self.configure(claude={"exit": 7, "error": "service unavailable"})
        result = self.fallback()
        self.assert_provider(result, "codex", ["claude", "codex"])
        self.assertIn("exit 7", result.stderr)

    def test_report_names_the_model_when_the_model_is_the_problem(self):
        self.configure(codex={"exit": 1, "output": "", "error": "Reading authentication from the keychain\nERROR: The 'gpt-nonexistent' model is not supported when using Codex with a ChatGPT account.\n"})
        result = self.fallback("codex:gpt-nonexistent,grok")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("[model unavailable]", result.stderr)

    def test_zero_exit_quota_message_moves_to_next_provider(self):
        self.configure(claude={"output": "Usage limit reached; try later.\n"})
        result = self.fallback()
        self.assert_provider(result, "codex", ["claude", "codex"])
        self.assertIn("unavailable message", result.stderr)

    def test_empty_or_whitespace_output_moves_to_next_provider(self):
        for output in ("", " \n\t"):
            with self.subTest(output=repr(output)):
                if self.log.exists():
                    self.log.unlink()
                self.configure(claude={"output": output})
                result = self.fallback()
                self.assert_provider(result, "codex", ["claude", "codex"])
                self.assertIn("empty output", result.stderr)

    def test_changes_outside_surfaces_do_not_count_as_implementation(self):
        self.configure(
            claude={"writes": {"outside.txt": "outside the allowed surface"}},
            codex={"writes": {"src/result.txt": "completed"}},
        )
        result = self.fallback(mode="implement", surfaces="src")
        self.assert_provider(result, "codex", ["claude", "codex"])
        self.assertIn("no file changed inside surfaces", result.stderr)
        self.assertEqual((self.work / "src/result.txt").read_text(), "completed")
        for call in self.calls():
            self.assertIn("Allowed edit surfaces (repository-relative): src", call["prompt"])

    def test_no_changes_anywhere_moves_to_next_provider(self):
        self.configure(codex={"writes": {"src/result.txt": "completed"}})
        result = self.fallback(mode="implement", surfaces="src")
        self.assert_provider(result, "codex", ["claude", "codex"])
        self.assertIn("no file changed inside surfaces", result.stderr)

    def test_timeout_moves_to_next_provider(self):
        self.configure(claude={"sleep": 5})
        result = self.fallback(timeout=1)
        self.assert_provider(result, "codex", ["claude", "codex"])
        self.assertIn("timeout after 1s", result.stderr)

    def test_partial_work_is_preserved_and_next_attempt_gets_resume_note(self):
        self.configure(
            claude={"writes": {"src/result.txt": "partial\n"}, "exit": 1},
            codex={"writes": {"src/result.txt": "finished\n"}},
        )
        result = self.fallback(mode="implement", surfaces="src")
        self.assert_provider(result, "codex", ["claude", "codex"])
        first, second = self.calls()
        self.assertNotIn("stopped part-way", first["prompt"])
        self.assertIn("stopped part-way", second["prompt"])
        self.assertIn("git status", second["prompt"])
        self.assertEqual((self.work / "src/result.txt").read_text(), "partial\nfinished\n")

    def test_all_providers_exhausted_exits_three(self):
        self.configure(**{name: {"exit": 1} for name in ("claude", "codex", "grok", "agy")})
        result = self.fallback()
        self.assertEqual(result.returncode, 3, result.stdout + result.stderr)
        self.assertIn("status=exhausted attempts=4", result.stdout)
        self.assertEqual([call["cli"] for call in self.calls()], ["claude", "codex", "grok", "agy"])

    def test_exact_model_and_effort_reach_all_four_clis(self):
        self.configure(**{name: {"exit": 1} for name in ("claude", "codex", "grok", "agy")})
        result = self.fallback(chain=(
            "claude:custom-claude@high,codex:custom-codex@medium,"
            "grok:custom-grok@low,antigravity:custom-agy-high@max"
        ))
        self.assertEqual(result.returncode, 3, result.stdout + result.stderr)
        calls = {call["cli"]: call for call in self.calls()}
        self.assertEqual(set(calls), {"claude", "codex", "grok", "agy"})
        expected = {
            "claude": ("--model", "custom-claude", "--effort", "high"),
            "codex": ("-m", "custom-codex", "-c", "model_reasoning_effort=medium"),
            "grok": ("-m", "custom-grok", "--effort", "low"),
            "agy": ("--model", "custom-agy-max", None, None),
        }
        for cli, (model_flag, model, effort_flag, effort) in expected.items():
            with self.subTest(cli=cli):
                args = calls[cli]["args"]
                self.assertEqual(args[args.index(model_flag) + 1], model)
                if effort_flag:
                    self.assertEqual(args[args.index(effort_flag) + 1], effort)

    def test_command_code_gets_the_exact_model_and_writes_only_in_implement_mode(self):
        self.configure(**{"command-code": {"writes": {"src/result.txt": "done\n"}}})
        chain = "command-code:deepseek/deepseek-v4.1-flash@high"
        for mode, surfaces in (("readonly", None), ("implement", "src")):
            with self.subTest(mode=mode):
                self.log.unlink(missing_ok=True)
                result = self.fallback(chain, mode=mode, surfaces=surfaces)
                self.assert_provider(result, "command-code", ["command-code"])
                self.assertIn("model=deepseek/deepseek-v4.1-flash attempts=1 effort=high", result.stdout)
                call = self.calls()[0]
                self.assertEqual(call["args"][call["args"].index("--model") + 1], "deepseek/deepseek-v4.1-flash")
                self.assertEqual(call["args"][call["args"].index("--effort") + 1], "high")
                self.assertEqual("--yolo" in call["args"], mode == "implement")
                self.assertIn(self.prompt.read_text(), call["prompt"])

    def test_empty_taste_file_of_command_code_is_removed_and_is_not_work(self):
        self.configure(**{"command-code": {"writes": {".commandcode/taste/taste.md": ""}}, "codex": {"writes": {"a.txt": "done"}}})
        result = self.fallback("command-code,codex", mode="implement")
        self.assert_provider(result, "codex", ["command-code", "codex"])
        self.assertIn("no file changed", result.stderr)
        self.assertFalse((self.work / ".commandcode").exists())

    def test_existing_command_code_folder_is_kept(self):
        taste = self.work / ".commandcode/taste/taste.md"
        taste.parent.mkdir(parents=True)
        taste.write_text("")
        self.fallback("command-code")
        self.assertTrue(taste.exists())

    def test_command_code_limits_are_named_in_the_report(self):
        for code, message, label in (
            (4, "Error: 403 MODEL_NOT_IN_PLAN: GLM-5.4 available in GOAT and above plans", "[model unavailable]"),
            (5, "You've reached your 5-hour usage limit for your plan.", "[quota/rate limit]"),
            (10, "Error: Insufficient credits", "[quota/rate limit]"),
        ):
            with self.subTest(code=code):
                self.configure(**{"command-code": {"exit": code, "output": "", "error": message + "\n"}})
                result = self.fallback("command-code,codex")
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn(label, result.stderr)

    def test_reached_limit_message_with_zero_exit_moves_to_next_provider(self):
        self.configure(**{"command-code": {"output": "You've reached your 5-hour usage limit for your plan. Your limit resets at 3:00 PM.\n"}})
        result = self.fallback("command-code,codex")
        self.assertIn("provider=codex", result.stdout)

    def run_one(self, entry, mode):
        if self.log.exists():
            self.log.unlink()
        self.configure(**{entry.split(":")[0]: {"writes": {"src/result.txt": "done"}} if mode == "implement" else {}})
        result = self.fallback(entry, mode=mode, surfaces="src" if mode == "implement" else None)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return result.stdout.splitlines()[0], self.calls()[0]

    def pairs(self, call):
        return list(zip(call["args"], call["args"][1:]))

    def test_opencode_readonly_ignores_project_config_and_only_reads(self):
        _, call = self.run_one("opencode:opencode-go/deepseek-v4.1-flash@high", "readonly")
        for pair in (("-m", "opencode-go/deepseek-v4.1-flash"), ("--variant", "high"), ("--agent", "trinax-readonly")):
            self.assertIn(pair, self.pairs(call))
        self.assertNotIn("--auto", call["args"])
        self.assertEqual(call["no_project_config"], "1")
        rules = call["config"]["agent"]["trinax-readonly"]["permission"]
        self.assertEqual(rules.pop("*"), "deny")
        read = rules.pop("read")
        self.assertEqual(list(read.items()), [("*", "allow"), ("*.env", "deny"), ("*.env.*", "deny"),
                                              ("*.env.example", "allow")])  # the last match wins
        self.assertEqual(rules, {"glob": "allow", "list": "allow"})

    def test_opencode_writer_builds_and_is_denied_commits(self):
        _, call = self.run_one("opencode", "implement")
        self.assertIn(("--agent", "build"), self.pairs(call))
        self.assertIn("--auto", call["args"])
        self.assertNotIn("-m", call["args"])
        self.assertIsNone(call["no_project_config"])
        self.assertEqual(call["permission"]["bash"]["git push*"], "deny")

    def test_pi_only_gets_reading_tools_when_readonly(self):
        _, call = self.run_one("pi:ollama/qwen2.5-coder:7b@low", "readonly")
        for pair in (("--model", "ollama/qwen2.5-coder:7b"), ("--thinking", "low"), ("--tools", "read,grep,find,ls")):
            self.assertIn(pair, self.pairs(call))
        self.assertIn("--no-mcp", call["args"])
        _, call = self.run_one("pi:deepseek/deepseek-flash@high", "implement")
        self.assertNotIn("--tools", call["args"])

    def test_copilot_denies_writing_when_readonly_and_commits_when_not(self):
        _, call = self.run_one("copilot:gpt-test@high", "readonly")
        self.assertIn(("--reasoning-effort", "high"), self.pairs(call))
        self.assertIn("--deny-tool=write", call["args"])
        self.assertIn("--deny-tool=shell", call["args"])
        self.assertNotIn("--allow-all-tools", call["args"])
        _, call = self.run_one("copilot:auto@default", "implement")
        self.assertIn("--allow-all-tools", call["args"])
        self.assertIn("--deny-tool=shell(git push)", call["args"])
        self.assertNotIn("--reasoning-effort", call["args"])

    def test_dsh_gets_its_model_in_a_patch_and_a_sandbox_for_each_mode(self):
        first, call = self.run_one("dsh:deepseek-v4-pro@max", "readonly")
        self.assertIn("model=deepseek-v4-pro", first)
        self.assertIn(("--permission-mode", "read-only"), self.pairs(call))
        self.assertIn('model: "deepseek-v4-pro"\n    reasoningEffort: max\n', call["patch"])
        _, call = self.run_one("dsh", "implement")
        self.assertIn(("--permission-mode", "workspace-write"), self.pairs(call))
        self.assertNotIn("reasoningEffort", call["patch"])

    def test_a_cli_without_a_model_uses_its_own_default(self):
        first, call = self.run_one("pi", "readonly")
        self.assertIn("model=default", first)
        self.assertNotIn("--model", call["args"])

    def test_model_not_available_is_named_in_the_report(self):
        self.configure(copilot={"exit": 1, "output": "", "error": 'Execution failed: Model "nope" is not available.\n'})
        result = self.fallback("copilot:nope@default,codex")
        self.assertIn("[model unavailable]", result.stderr)

    def test_catalog_lists_opencode_pi_copilot_and_dsh_models(self):
        for name in ("claude", "codex", "grok", "agy", "command-code"):
            (self.fake_bin / name).unlink()
        self.env["AI_CATALOG_WAIT"] = "0"
        models = [
            ("opencode", "free-one", {}, 0),
            ("opencode-go", "paid-one", {"low": {}, "high": {}}, 1),
        ]
        listing = "".join(
            f"{provider}/{name}\n" + json.dumps(
                {"id": name, "providerID": provider, "variants": variants, "cost": {"input": cost, "output": cost}},
                indent=2) + "\n"
            for provider, name, variants, cost in models)
        pi = json.dumps({"command": "get_available_models", "data": {"models": [
            {"provider": "a", "id": "thinks", "reasoning": True,
             "thinkingLevelMap": {"minimal": None, "medium": None, "max": "max"}},
            {"provider": "b", "id": "plain", "reasoning": False},
        ]}})
        body = json.dumps({"jsonrpc": "2.0", "id": 1, "result": {
            "auto": {"tiers": [{"status": {"enabled": True}}]},
            "models": [{"id": "gpt-x", "supportedReasoningEfforts": ["low", "high"]},
                       {"id": "off", "policy": {"state": "disabled"}}]}})
        self.configure(opencode={"output": listing}, pi={"output": pi + "\n"},
                       copilot={"output": f"Content-Length: {len(body)}\r\n\r\n{body}"})
        result = self.run_command(["bash", ROOT / "bin/ai-fallback", "--list-models"])
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.splitlines(), [
            "dsh\tdeepseek-flash\toff,low,high,max",
            "dsh\tdeepseek-v4-pro\toff,low,high,max",
            "opencode\topencode/free-one\t-\tfree",
            "opencode\topencode-go/paid-one\tlow,high",
            "pi\ta/thinks\toff,low,high,max",
            "pi\tb/plain\t-",
            "copilot\tauto\t-",
            "copilot\tgpt-x\tlow,high",
        ])

    def test_catalog_lists_command_code_models_with_efforts_and_lowest_plan(self):
        for name in ("claude", "codex", "grok", "agy", "opencode", "pi", "copilot", "dsh"):
            (self.fake_bin / name).unlink()
        folder = self.home / ".commandcode/cache/model-catalog/v1"
        folder.mkdir(parents=True)
        (folder / "catalog-abc.json").write_text(json.dumps({"body": {"data": [
            {"id": "deepseek/deepseek-v4.1-flash", "reasoningEfforts": ["off", "high", "max"], "minimumPlan": "individual-go"},
            {"id": "zai-org/GLM-5.4", "reasoningEfforts": ["high"], "minimumPlan": "individual-goat"},
            {"id": "vendor/no-effort", "minimumPlan": "individual-go"},
        ]}}))
        result = self.run_command(["bash", ROOT / "bin/ai-fallback", "--list-models"])
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.splitlines(), [
            "command-code\tdeepseek/deepseek-v4.1-flash\toff,high,max\tplan:go",
            "command-code\tzai-org/GLM-5.4\thigh\tplan:goat",
        ])

    def test_invalid_chain_entry_exits_two_before_calling_any_cli(self):
        for entry in ("unknown:model@high", "codex:bad@", "claude:model;evil", "grok:@high"):
            with self.subTest(entry=entry):
                result = self.fallback(chain="claude," + entry)
                self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
                self.assertIn("Usage:", result.stderr)
                self.assertEqual(self.calls(), [])

    def test_long_readonly_answer_discussing_rate_limits_is_not_an_outage(self):
        answer = (
            "Review finding: handle rate limits and HTTP 429 responses. "
            "The test fixture uses 'quota exceeded' and 'rate_limit_exceeded'. "
            "Implement bounded retries and document how authentication required errors are handled.\n"
        ) * 8
        self.assertGreater(len(answer), 600)
        self.configure(claude={"output": answer})
        result = self.fallback()
        self.assert_provider(result, "claude", ["claude"])
        self.assertIn(answer, result.stdout)
        self.assertNotIn("unavailable", result.stderr)

    def test_edit_to_a_file_after_one_named_dash_is_detected(self):
        (self.work / "-").write_text("stdin?\n")
        (self.work / "zeta.txt").write_text("before\n")
        self.configure(claude={"writes": {"zeta.txt": "after\n"}})
        result = self.fallback(chain="claude", mode="implement")
        self.assert_provider(result, "claude", ["claude"])

    def test_empty_chain_entry_is_rejected_before_any_cli_is_called(self):
        result = self.fallback(chain="claude,,codex")
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        self.assertEqual(self.calls(), [])
