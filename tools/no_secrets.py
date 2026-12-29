"""Stops a push if any commit holds a key. It never prints the key itself.

    python tools/no_secrets.py

It looks for the real values from .env, for text shaped like common keys, and for a
committed .env file. Turn it on for every push with:

    git config core.hooksPath .githooks
"""

import re
import subprocess
import sys
from pathlib import Path

SHAPES = {
    "a Google key": rb"AIza[\w-]{30,}|AQ\.[\w-]{30,}",
    "a GitHub token": rb"gh[pousr]_[A-Za-z0-9]{30,}|github_pat_\w{40,}",
    "an sk- key": rb"\bsk-[\w-]{20,}",
    "an AWS key": rb"\bAKIA[A-Z0-9]{16}\b",
    "a private key": rb"-----BEGIN [A-Z ]*PRIVATE KEY-----",
}


def problems(history: bytes, secrets: list[bytes], names: list[str]) -> list[str]:
    found = [f"{n} is committed" for n in names if _is_env(n)]
    if any(secret in history for secret in secrets):
        found.append("a value from .env is in a commit")
    found += [f"{name} is in a commit" for name, s in SHAPES.items() if _in(s, history)]
    return found


def _in(shape: bytes, history: bytes) -> bool:
    return re.search(shape, history) is not None


def _is_env(name: str) -> bool:
    last = name.rsplit("/", 1)[-1]
    return last.startswith(".env") and last != ".env.example"


def values(env: Path) -> list[bytes]:
    if not env.exists():
        return []
    lines = env.read_bytes().splitlines()
    found = [line.partition(b"=")[2].strip(b" \"'") for line in lines]
    return [value for value in found if len(value) >= 12]  # short ones aren't keys


def _git(*words: str) -> bytes:
    return subprocess.run(["git", *words], capture_output=True, check=True).stdout


def main() -> int:
    top = Path(_git("rev-parse", "--show-toplevel").decode().strip())
    history = _git("log", "--all", "-p", "-m", "--text", "--no-ext-diff")
    names = _git("log", "--all", "--name-only", "--format=").decode().split("\n")
    found = problems(history, values(top / ".env"), sorted(set(names)))
    for problem in found:
        print(f"STOPPED: {problem}. Nothing was pushed.", file=sys.stderr)
    if not found:
        print("No keys found in any commit.")
    return 1 if found else 0


if __name__ == "__main__":
    raise SystemExit(main())
