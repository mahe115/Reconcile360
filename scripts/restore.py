"""Rebuild verified engine on a fresh checkout. Existing worktrees are left alone."""

import subprocess
from pathlib import Path

sha = "eb4249ed7621fad77f4c717ad5fa12ac242b82ef"
base = Path("upstream/original")
work = Path("upstream/working")


def git(*args):
    subprocess.run(["git", *args], check=True)


if not base.exists():
    git("clone", "https://github.com/RUSHAB3979/recon-agent.git", base)
    git("-C", base, "switch", "--detach", sha)
    git("-C", base, "tag", "upstream-original", sha)
if not work.exists():
    git("-C", base, "worktree", "add", "-b", "baseline-fixes", "../working", sha)
    git("-C", work, "apply", "--check", "../../docs/baseline/fixes.patch")
    git("-C", work, "apply", "../../docs/baseline/fixes.patch")
git("-C", work, "apply", "--reverse", "--check", "../../docs/baseline/fixes.patch")
