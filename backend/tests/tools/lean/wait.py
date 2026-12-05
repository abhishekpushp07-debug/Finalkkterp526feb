"""Lean kit: wait for one thing in one script (no sleep-and-look loops in the chat).
python3 wait.py url URL [STATUS=200] [TIMEOUT=120]        until the address answers STATUS
python3 wait.py file PATH [TEXT] [TIMEOUT=120]            until the file exists (and holds TEXT)
python3 wait.py gone PATTERN [TIMEOUT=600]                until no process matches PATTERN (a background run finished)
Prints one line: ok / timeout, and after how many seconds."""
import os
import pathlib
import subprocess
import sys
import time
import urllib.request


def url_ok(url, status):
    try:
        return urllib.request.urlopen(url, timeout=10).status == int(status)
    except Exception as error:
        return getattr(error, "code", None) == int(status)


def running(pattern):
    """Processes matching pattern, other than this waiter (its own command line holds the pattern too)."""
    found = []
    for pid in subprocess.run(["pgrep", "-f", pattern], capture_output=True, text=True).stdout.split():
        try:
            cmd = pathlib.Path(f"/proc/{pid}/cmdline").read_bytes().decode(errors="ignore")
        except OSError:
            continue
        if "wait.py" not in cmd and int(pid) != os.getpid():
            found.append(pid)
    return found


def main(kind, target, *rest):
    checks = {
        "url": (lambda: url_ok(target, rest[0] if rest else 200), rest[1:] if rest else ()),
        "file": (lambda: pathlib.Path(target).exists() and (not rest[:1] or rest[0] in pathlib.Path(target).read_text(errors="ignore")), rest[1:]),
        "gone": (lambda: not running(target), rest),
    }
    check, tail = checks[kind]
    timeout = float(tail[0]) if tail else (600 if kind == "gone" else 120)
    start = time.time()
    while time.time() - start < timeout:
        if check():
            print(f"ok {kind} after {time.time() - start:.0f}s")
            return 0
        time.sleep(2)
    print(f"timeout {kind} after {timeout:.0f}s")
    return 1


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
