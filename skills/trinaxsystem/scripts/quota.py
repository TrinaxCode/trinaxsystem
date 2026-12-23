#!/usr/bin/env python3
"""Show how much quota each installed agent has left, as its own CLI reports it.

Nothing is sent to a model and no credential is read. Claude, Codex, Antigravity
and Copilot answer a command. Grok and Command Code only show it on their /usage screen, so that
screen is opened in a hidden terminal (not available on Windows).
"""
import argparse
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import threading
import time
from datetime import datetime
from multiprocessing import Pool
from pathlib import Path

LOW, TIGHT = 10, 30  # percent left in the tightest window
TIMEOUT = float(os.environ.get("TRINAXSYSTEM_QUOTA_TIMEOUT", "45"))
ESCAPES = re.compile(r"\x1b(?:\[[0-9;?<>=]*[ -/]*[@-~]|\][^\x07\x1b]*(?:\x07|\x1b\\)|[()].|[^\[\]()])")


class Unreadable(Exception):
    pass


def environment():
    """The CLIs must not believe that they run inside the session that calls this."""
    return {k: v for k, v in os.environ.items()
            if k not in ("CLAUDECODE", "CLAUDE_CODE_ENTRYPOINT") and not k.startswith("ORCA_")}


def folder():
    """Some CLIs leave files where they run: keep them out of the project."""
    path = Path.home() / ".cache/trinaxsystem/quota"
    path.mkdir(parents=True, exist_ok=True)
    return path


def local_time(moment):
    return moment.astimezone().strftime("%b %d, %H:%M")


def window_name(minutes):
    return {300: "5h", 10080: "week"}.get(minutes) or f"{minutes / 60:g}h"


def run(command):
    try:
        done = subprocess.run(command, cwd=folder(), env=environment(), stdin=subprocess.DEVNULL,
                              capture_output=True, encoding="utf-8", errors="replace", timeout=TIMEOUT)
    except subprocess.TimeoutExpired:
        raise Unreadable(f"no answer in {TIMEOUT:g}s") from None
    return done.stdout


def claude(binary):
    text = run([binary, "-p", "/usage", "--no-session-persistence", "--strict-mcp-config",
                "--settings", '{"disableAllHooks":true}'])
    found = re.findall(r"^Current (.+?): ([\d.]+)% used(?:.*?resets ([^\n]+))?", text, re.M)
    return {"": [(name.replace("session", "5h"), 100 - float(used), reset) for name, used, reset in found]}


def codex(binary):
    server = subprocess.Popen([binary, "app-server"], cwd=folder(), env=environment(), stdin=subprocess.PIPE,
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, encoding="utf-8", errors="replace")
    timer = threading.Timer(TIMEOUT, server.kill)
    timer.start()
    try:
        for message in (
            {"id": 0, "method": "initialize", "params": {"clientInfo": {"name": "trinaxsystem", "version": "1"}}},
            {"method": "initialized"},
            {"id": 1, "method": "account/rateLimits/read"},
        ):
            server.stdin.write(json.dumps(message) + "\n")
        server.stdin.flush()
        for line in server.stdout:
            answer = json.loads(line)
            if answer.get("id") == 1:
                break
        else:
            raise Unreadable("no answer from codex app-server")
    finally:
        timer.cancel()
        server.kill()
        server.wait()
    if "result" not in answer:
        raise Unreadable(answer.get("error", {}).get("message", "no limits reported"))
    limits = answer["result"]["rateLimits"]
    return {"": [(window_name(w["windowDurationMins"]), 100 - w["usedPercent"],
                  local_time(datetime.fromtimestamp(w["resetsAt"])) if w.get("resetsAt") else "")
                 for w in (limits.get("primary"), limits.get("secondary")) if w]}


def antigravity(binary):
    groups = json.loads(run([binary, "usage", "--json"]))["command"]["data"]["groups"]
    return {group["name"]: [
        (bucket["window"].replace("weekly", "week"), 100 * bucket["remaining_fraction"],
         local_time(datetime.fromisoformat(bucket["reset_time"].replace("Z", "+00:00"))) if bucket.get("reset_time") else "")
        for bucket in group["buckets"] if "remaining_fraction" in bucket] for group in groups}


def copilot(binary):
    server = subprocess.Popen([binary, "--headless", "--stdio", "--no-auto-update", "--log-level", "none"],
                              cwd=folder(), env=environment(), stdin=subprocess.PIPE,
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    timer = threading.Timer(TIMEOUT, server.kill)
    timer.start()
    try:
        body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "account.getQuota", "params": {}}).encode()
        server.stdin.write(b"Content-Length: %d\r\n\r\n" % len(body) + body)
        server.stdin.flush()
        length = 0
        for line in iter(server.stdout.readline, b""):
            if line.lower().startswith(b"content-length:"):
                length = int(line.split(b":")[1])
            elif not line.strip() and length:
                answer = json.loads(server.stdout.read(length))
                length = 0
                if answer.get("id") == 1:
                    break
        else:
            raise Unreadable("no answer from copilot")
    finally:
        timer.cancel()
        server.kill()
        server.wait()
    if "result" not in answer:
        raise Unreadable(answer.get("error", {}).get("message", "no limits reported"))
    return {"": [
        ("month", float(quota["remainingPercentage"]),
         local_time(datetime.fromisoformat(quota["resetDate"].replace("Z", "+00:00"))) if quota.get("resetDate") else "")
        for quota in answer["result"]["quotaSnapshots"].values() if not quota.get("isUnlimitedEntitlement")]}


def screen(command, complete):
    """Type /usage in a full-screen CLI and return what it draws, as plain text."""
    if os.name == "nt":
        raise Unreadable("its /usage screen cannot be read on Windows; open it to see it")
    import fcntl
    import pty
    import select
    import struct
    import termios

    pid, terminal = pty.fork()
    if pid == 0:
        try:
            os.chdir(folder())
            os.execve(command[0], command, {**environment(), "TERM": "xterm-256color"})
        finally:
            os._exit(127)
    fcntl.ioctl(terminal, termios.TIOCSWINSZ, struct.pack("HHHH", 50, 120, 0, 0))
    drawn = b""
    deadline = time.monotonic() + TIMEOUT

    def text():
        moved = re.sub(rb"\x1b\[[0-9;]*[Hf]", b"\n", drawn)
        moved = re.sub(rb"\x1b\[[0-9]*C", b" ", moved)
        return ESCAPES.sub("", moved.decode("utf-8", "replace")).replace("\r", "\n")

    def read_until(done, seconds):
        nonlocal drawn
        end = min(deadline, time.monotonic() + seconds)
        while time.monotonic() < end and not done():
            if select.select([terminal], [], [], 0.2)[0]:
                try:
                    data = os.read(terminal, 65536)
                except OSError:
                    return
                drawn += data
                if b"\x1b[6n" in data:  # it asks where the cursor is
                    os.write(terminal, b"\x1b[1;1R")
                if b"\x1b[c" in data:  # it asks what terminal this is
                    os.write(terminal, b"\x1b[?62;c")

    try:
        read_until(lambda: "❯" in text(), TIMEOUT)
        read_until(lambda: False, 1.5)
        drawn = b""
        os.write(terminal, b"/usage")
        read_until(lambda: False, 1)
        os.write(terminal, b"\r")
        read_until(lambda: re.search(complete, text(), re.S), TIMEOUT)
        return text()
    except OSError:
        raise Unreadable("it closed before showing its usage") from None
    finally:
        for sign in (signal.SIGTERM, signal.SIGKILL):
            try:
                os.killpg(pid, sign)
            except OSError:
                break
            time.sleep(0.3)
        os.close(terminal)
        os.waitpid(pid, 0)


def grok(binary):
    pattern = r"(Weekly|Monthly) limit.{0,400}?([\d.]+)%.{0,200}?Resets: ([^\n│]+)"
    found = re.search(pattern, screen([binary], pattern), re.S)
    return {"": [(found[1].lower().replace("ly", ""), 100 - float(found[2]), found[3].strip())] if found else []}


def command_code(binary):
    text = screen([binary, "--trust", "--no-session", "--skip-onboarding", "--no-auto-update"],
                  r"Weekly[^\n]*?%[^\n]*resets in [^\n]+\n")
    windows = []
    month = re.search(r"([\d.]+)% used", text)
    if month:
        renews = re.search(r"(\d+ days?) to renew", text)
        windows.append(("month", 100 - float(month[1]), f"in {renews[1]}" if renews else ""))
    for label, name in (("5-hour", "5h"), ("Weekly", "week")):
        found = re.search(label + r"[^\n]*?([\d.]+)%(?:[^\n]*?resets (in [^\n]+))?", text)
        if found:
            windows.append((name, 100 - float(found[1]), (found[2] or "").strip()))
    return {"": windows}


AGENTS = {"claude": ("claude", claude), "codex": ("codex", codex), "grok": ("grok", grok),
          "antigravity": ("agy", antigravity), "command-code": ("command-code", command_code),
          "copilot": ("copilot", copilot)}


def status(windows):
    left = min(window[1] for window in windows)
    return "LOW" if left <= LOW else "tight" if left <= TIGHT else "ok"


def describe(agent):
    binary = shutil.which(AGENTS[agent][0])
    if not binary:
        return f"{agent} | not installed |"
    try:
        groups = {name: windows for name, windows in AGENTS[agent][1](binary).items() if windows}
        if not groups:
            raise Unreadable("it did not report its limits; is it logged in?")
    except Unreadable as error:
        return f"{agent} | unknown | {error}"
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        return f"{agent} | unknown | unexpected answer ({type(error).__name__})"
    return "\n".join(
        f"{agent}{f' ({name})' if name else ''} | {status(windows)} | "
        + "; ".join(f"{window} {left:.0f}% left" + (f", resets {reset}" if reset else "") for window, left, reset in windows)
        for name, windows in groups.items())


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("agents", nargs="*", metavar="AGENT", help=f"only these: {', '.join(AGENTS)}")
    args = parser.parse_args()
    for agent in args.agents:
        if agent not in AGENTS:
            parser.error(f"unknown agent '{agent}' (choose from {', '.join(AGENTS)})")
    agents = args.agents or [name for name in AGENTS if shutil.which(AGENTS[name][0])]
    if not agents:
        print("No agent CLI found.")
        return
    # One process each: they are read at the same time, and one that breaks stays alone.
    with Pool(len(agents)) as pool:
        lines = pool.map(describe, agents, chunksize=1)
    print(f"agent | status | left by window (LOW: {LOW}% or less, tight: {TIGHT}% or less)")
    print("\n".join(lines))


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    main()
