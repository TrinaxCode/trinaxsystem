"""Installer acceptance tests using only disposable homes and fake CLIs."""
import os
from pathlib import Path
import shutil

from _support import IsolatedTestCase, ROOT, snapshot


CONFIGS = (
    ".claude", ".codex", ".gemini/config", ".config/opencode",
    ".pi/agent", ".copilot", ".commandcode", ".cursor",
)


class InstallTests(IsolatedTestCase):
    def install(self, *args, script=None):
        return self.run_command(["bash", script or ROOT / "install.sh", *args])

    def assert_ok(self, result):
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def backups(self, relative):
        base = self.home / ".trinaxsystem-backup"
        # glob() skips dangling symlinks on older Pythons, so test with lexists.
        if not base.exists():
            return []
        return sorted(path for path in (run / relative for run in base.iterdir()) if os.path.lexists(path))

    def test_fresh_install_links_existing_agents_and_copies_assets(self):
        for config in (*CONFIGS, ".grok"):
            (self.home / config).mkdir(parents=True)
        result = self.install()
        self.assert_ok(result)
        canonical = self.home / ".agents/skills/trinaxsystem"
        self.assertEqual(snapshot(canonical).keys(), snapshot(ROOT / "skills/trinaxsystem").keys())
        for source in (ROOT / "skills/trinaxsystem").rglob("*"):
            if source.is_file():
                self.assertEqual((canonical / source.relative_to(ROOT / "skills/trinaxsystem")).read_bytes(), source.read_bytes())
        for config in CONFIGS:
            link = self.home / config / "skills/trinaxsystem"
            self.assertTrue(link.is_symlink(), str(link))
            self.assertEqual(link.resolve(), canonical)
        binary = self.home / ".local/bin/ai-fallback"
        self.assertEqual(binary.read_bytes(), (ROOT / "bin/ai-fallback").read_bytes())
        self.assertTrue(os.access(binary, os.X_OK))
        for source in (ROOT / "agents/claude").glob("*.md"):
            self.assertEqual((self.home / ".claude/agents" / source.name).read_bytes(), source.read_bytes())
        for text in ("claude", "codex", "grok", "agy", "command-code", "opencode", "pi", "copilot", "dsh", "/trinaxsystem", "PATH", ".agents/skills"):
            self.assertIn(text, result.stdout + result.stderr)
        self.assertEqual(self.calls(), [])

    def test_agent_skills_folder_linked_to_shared_folder_keeps_the_skill(self):
        shared = self.home / ".agents/skills"
        shared.mkdir(parents=True)
        (self.home / ".claude").mkdir()
        (self.home / ".claude/skills").symlink_to(shared)
        for _ in range(2):
            self.assert_ok(self.install())
            self.assertFalse((shared / "trinaxsystem").is_symlink())
            self.assertTrue((self.home / ".claude/skills/trinaxsystem/SKILL.md").is_file())
        self.assertEqual(self.backups(".claude/skills/trinaxsystem"), [])

    def test_failed_copy_leaves_the_previous_file_in_place(self):
        target = self.home / ".local/bin/ai-fallback"
        target.parent.mkdir(parents=True)
        target.write_text("previous version\n")
        self.executable("cp", """
import os
import sys
if "ai-fallback" in sys.argv[-1]:
    sys.exit(1)
os.execv("/bin/cp", ["cp", *sys.argv[1:]])
""")
        result = self.install()
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(target.read_text(), "previous version\n")
        self.assertEqual([path.name for path in target.parent.iterdir()], ["ai-fallback"])

    def test_second_run_changes_nothing(self):
        (self.home / ".claude").mkdir()
        self.assert_ok(self.install())
        before = snapshot(self.home)
        result = self.install()
        self.assert_ok(result)
        self.assertEqual(snapshot(self.home), before)
        self.assertIn("up to date", result.stdout.lower())

    def test_dry_run_writes_nothing_and_describes_actions(self):
        (self.home / ".claude").mkdir()
        target = self.home / ".local/bin/ai-fallback"
        target.parent.mkdir(parents=True)
        target.write_text("old binary")
        before = snapshot(self.base)
        result = self.install("--dry-run")
        self.assert_ok(result)
        self.assertEqual(snapshot(self.base), before)
        for text in (".trinaxsystem-backup", "ai-fallback", ".claude/agents", ".claude/skills", ".agents/skills/trinaxsystem"):
            self.assertIn(text, result.stdout + result.stderr)

    def test_different_file_is_preserved_in_backup(self):
        target = self.home / ".local/bin/ai-fallback"
        target.parent.mkdir(parents=True)
        target.write_text("previous binary")
        self.assert_ok(self.install())
        backups = self.backups(".local/bin/ai-fallback")
        self.assertEqual(len(backups), 1)
        self.assertEqual(backups[0].read_text(), "previous binary")

    def test_different_skill_directory_is_backed_up_whole(self):
        target = self.home / ".agents/skills/trinaxsystem"
        target.mkdir(parents=True)
        (target / "custom.md").write_text("user customization")
        self.assert_ok(self.install())
        backups = self.backups(".agents/skills/trinaxsystem")
        self.assertEqual(len(backups), 1)
        self.assertEqual((backups[0] / "custom.md").read_text(), "user customization")
        self.assertFalse((target / "custom.md").exists())

    def test_canonical_symlink_is_replaced_without_writing_through(self):
        outside = self.base / "external skill"
        shutil.copytree(ROOT / "skills/trinaxsystem", outside)
        before = snapshot(outside)
        target = self.home / ".agents/skills/trinaxsystem"
        target.parent.mkdir(parents=True)
        target.symlink_to(outside, target_is_directory=True)
        self.assert_ok(self.install())
        self.assertFalse(target.is_symlink())
        self.assertEqual(snapshot(outside), before)
        self.assertTrue(self.backups(".agents/skills/trinaxsystem")[0].is_symlink())

    def test_wrong_and_dangling_agent_links_are_backed_up(self):
        for config, destination in ((".codex", self.base / "missing"), (".claude", self.work)):
            target = self.home / config / "skills/trinaxsystem"
            target.parent.mkdir(parents=True)
            target.symlink_to(destination)
        before = snapshot(self.work)
        self.assert_ok(self.install())
        self.assertEqual(snapshot(self.work), before)
        for config in (".codex", ".claude"):
            self.assertTrue(self.backups(config + "/skills/trinaxsystem")[0].is_symlink())
            self.assertEqual((self.home / config / "skills/trinaxsystem").resolve(), self.home / ".agents/skills/trinaxsystem")

    def test_same_second_backups_do_not_overwrite(self):
        self.executable("date", 'print("20000101-000000")\n')
        target = self.home / ".local/bin/ai-fallback"
        target.parent.mkdir(parents=True)
        for content in ("first version", "second version"):
            target.write_text(content)
            self.assert_ok(self.install())
        self.assertEqual({path.read_text() for path in self.backups(".local/bin/ai-fallback")}, {"first version", "second version"})

    def test_missing_agent_config_folders_are_not_created(self):
        self.assert_ok(self.install())
        for config in (*CONFIGS, ".gemini", ".pi", ".grok", ".claude/agents"):
            self.assertFalse((self.home / config).exists(), config)

    def test_runs_from_any_directory_with_spaces_in_source_and_home(self):
        source = self.base / "source checkout with spaces"
        source.mkdir()
        shutil.copy2(ROOT / "install.sh", source / "install.sh")
        for folder in ("skills", "agents", "bin"):
            shutil.copytree(ROOT / folder, source / folder)
        self.assert_ok(self.install(script=source / "install.sh"))
        self.assertTrue((self.home / ".agents/skills/trinaxsystem/SKILL.md").is_file())

    def test_unknown_option_exits_two_without_writing(self):
        before = snapshot(self.home)
        result = self.install("--unknown")
        self.assertEqual(result.returncode, 2)
        self.assertIn("Usage:", result.stdout + result.stderr)
        self.assertEqual(snapshot(self.home), before)

    def test_help_writes_nothing(self):
        before = snapshot(self.home)
        result = self.install("--help")
        self.assert_ok(result)
        self.assertIn("Usage:", result.stdout)
        self.assertEqual(snapshot(self.home), before)

    def test_missing_dependencies_warn_with_macos_install_hint(self):
        # Expose only the installer's system utilities, keeping all fake CLIs.
        for name in ("bash", "cat", "dirname", "basename", "cp", "mv", "mkdir", "chmod", "diff", "cmp", "date", "readlink"):
            path = shutil.which(name, path="/usr/bin:/bin")
            self.assertIsNotNone(path, name)
            (self.fake_bin / name).symlink_to(path)
        (self.fake_bin / "timeout").unlink()
        self.executable("uname", 'print("Darwin")\n')
        self.env["PATH"] = str(self.fake_bin)
        result = self.install()
        self.assert_ok(result)
        self.assertIn("jq is missing", result.stderr)
        self.assertIn("timeout is missing", result.stderr)
        self.assertIn("brew install coreutils jq", result.stderr)
        self.assertEqual(self.calls(), [])

    def test_path_warning_is_absent_when_local_bin_is_on_path(self):
        self.env["PATH"] += os.pathsep + str(self.home / ".local/bin")
        result = self.install()
        self.assert_ok(result)
        self.assertNotIn("not in PATH", result.stderr)

    def test_conflicting_parent_file_and_agent_definition_are_backed_up(self):
        skills = self.home / ".codex/skills"
        skills.parent.mkdir()
        skills.write_text("old skills file")
        agent = self.home / ".claude/agents/implementer.md"
        agent.parent.mkdir(parents=True)
        agent.write_text("previous agent definition")
        self.assert_ok(self.install())
        self.assertTrue((skills / "trinaxsystem").is_symlink())
        self.assertEqual(self.backups(".codex/skills")[0].read_text(), "old skills file")
        self.assertEqual(self.backups(".claude/agents/implementer.md")[0].read_text(), "previous agent definition")
        self.assertEqual(agent.read_bytes(), (ROOT / "agents/claude/implementer.md").read_bytes())

    def test_relative_agent_link_to_canonical_skill_is_up_to_date(self):
        self.assert_ok(self.install())
        link = self.home / ".codex/skills/trinaxsystem"
        link.parent.mkdir(parents=True)
        link.symlink_to("../../.agents/skills/trinaxsystem")
        before = snapshot(self.home)
        self.assert_ok(self.install())
        self.assertEqual(snapshot(self.home), before)
