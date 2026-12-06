"""Lint the Python blobs going into this commit, including partially staged files."""

import os
import subprocess
import sys


def main() -> int:
    names = subprocess.check_output(
        ["git", "diff", "--cached", "--name-only", "--diff-filter=ACMRT", "-z"]
    )
    for name in names.split(b"\0"):
        if not name.endswith((b".py", b".pyi")):
            continue
        path = os.fsdecode(name)
        blob = subprocess.check_output(["git", "show", f":{path}"])
        result = subprocess.run(
            [sys.executable, "-m", "ruff", "check", "--stdin-filename", path, "-"],
            input=blob,
        )
        if result.returncode:
            return result.returncode
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
