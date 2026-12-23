"""Isolated subprocess fixtures; installed provider CLIs are never reachable."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
PROVIDERS = ("claude", "codex", "grok", "agy", "command-code", "opencode", "pi", "copilot", "dsh")
FAKE_CLI = r'''
import json
import os
from pathlib import Path
import sys
import time

name = Path(sys.argv[0]).name
args = sys.argv[1:]
if name == "agy":
    prompt = args[args.index("-p") + 1]
elif name == "grok":
    prompt = Path(args[args.index("--prompt-file") + 1]).read_text()
else:
    prompt = sys.stdin.read()
with open(os.environ["FAKE_LOG"], "a") as handle:
    call = {"cli": name, "args": args, "prompt": prompt}
    if name == "opencode":
        call["permission"] = json.loads(os.environ.get("OPENCODE_PERMISSION", "null"))
        call["config"] = json.loads(os.environ.get("OPENCODE_CONFIG_CONTENT", "null"))
        call["no_project_config"] = os.environ.get("OPENCODE_DISABLE_PROJECT_CONFIG")
    if "--patch" in args:
        call["patch"] = Path(args[args.index("--patch") + 1]).read_text()
    handle.write(json.dumps(call) + "\n")
config = json.loads(Path(os.environ["FAKE_CONFIG"]).read_text()).get(name, {})
for filename, content in config.get("writes", {}).items():
    path = Path(filename)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a") as handle:
        handle.write(content)
time.sleep(config.get("sleep", 0))
output = config.get("output", "Task completed successfully.\n")
if name == "codex":
    Path(args[args.index("-o") + 1]).write_text(output)
else:
    sys.stdout.write(output)
sys.stderr.write(config.get("error", ""))
sys.exit(config.get("exit", 0))
'''

# A bounded, portable substitute for coreutils timeout, including on macOS.
FAKE_TIMEOUT = r'''
import subprocess
import sys
args = sys.argv[1:]
assert args.pop(0) == "--kill-after=30"
seconds = int(args.pop(0))
try:
    sys.exit(subprocess.run(args, timeout=seconds, check=False).returncode)
except subprocess.TimeoutExpired:
    sys.exit(124)
'''


class IsolatedTestCase(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="trinaxsystem-tests-")
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name).resolve()  # macOS temp folders are behind a link
        self.home = self.base / "home with spaces"
        self.home.mkdir()
        self.fake_bin = self.base / "fake bin"
        self.fake_bin.mkdir()
        self.work = self.base / "project with spaces"
        self.work.mkdir()
        self.log = self.base / "calls.jsonl"
        self.config = self.base / "providers.json"
        self.config.write_text("{}")
        self.env = {
            "HOME": str(self.home),
            "PATH": str(self.fake_bin) + os.pathsep + "/usr/bin:/bin",
            "TMPDIR": str(self.base),
            "FAKE_LOG": str(self.log),
            "FAKE_CONFIG": str(self.config),
            "PYTHONDONTWRITEBYTECODE": "1",
            "LC_ALL": "C",
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_CONFIG_GLOBAL": os.devnull,
            "GIT_TERMINAL_PROMPT": "0",
        }
        for name in PROVIDERS:
            self.executable(name, FAKE_CLI)
        self.executable("timeout", FAKE_TIMEOUT)

    def executable(self, name, body):
        path = self.fake_bin / name
        path.write_text("#!" + sys.executable + "\n" + body)
        path.chmod(0o755)
        return path

    def run_command(self, args, **kwargs):
        return subprocess.run(
            [str(arg) for arg in args], cwd=self.work, env=self.env,
            text=True, capture_output=True, timeout=12, check=False, **kwargs
        )

    def calls(self):
        if not self.log.exists():
            return []
        return [json.loads(line) for line in self.log.read_text().splitlines()]

    def configure(self, **providers):
        self.config.write_text(json.dumps(providers))


def snapshot(root):
    """Include metadata to detect unnecessary writes on repeat/dry runs."""
    result = {}
    for path in [root, *sorted(root.rglob("*"))]:
        stat = path.lstat()
        data = os.readlink(path) if path.is_symlink() else (
            path.read_bytes() if path.is_file() else None
        )
        result[str(path.relative_to(root))] = (stat.st_mode, stat.st_mtime_ns, data)
    return result
