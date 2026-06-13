"""Git plumbing for the loop: branch, commit, revert, log — via GitPython.

The run branch *is* the lab notebook: round 0 is the baseline, and every kept
candidate is one commit whose message carries the score. Reverted rounds never
touch git (the working tree is restored to HEAD), so history stays monotone.
"""

from __future__ import annotations

from pathlib import Path

from git import Repo
from git.exc import InvalidGitRepositoryError, NoSuchPathError


def ensure_repo(path: str | Path = ".") -> Repo:
    """Open the git repo at *path*, initializing one if it isn't a repo yet."""
    p = Path(path)
    try:
        repo = Repo(p, search_parent_directories=False)
    except (InvalidGitRepositoryError, NoSuchPathError):
        p.mkdir(parents=True, exist_ok=True)
        repo = Repo.init(p)
    # A local identity so commits work in fresh/CI repos without global config.
    with repo.config_writer() as cw:
        cw.set_value("user", "name", "research-loop")
        cw.set_value("user", "email", "loop@local")
    return repo


class GitIO:
    """Thin wrapper around a GitPython ``Repo`` scoped to one run."""

    def __init__(self, repo: Repo) -> None:
        self.repo = repo

    def branch(self, name: str) -> str:
        """Create+checkout ``name`` (or check it out if it already exists)."""
        if name in (h.name for h in self.repo.heads):
            self.repo.git.checkout(name)
        else:
            self.repo.git.checkout("-b", name)
        return name

    def commit(self, message: str, paths: list[str] | None = None) -> str:
        """Stage *paths* (or everything) and commit; return the short SHA."""
        if paths:
            self.repo.git.add("--", *paths)
        else:
            self.repo.git.add("-A")
        self.repo.git.commit("-m", message)
        return self.repo.head.commit.hexsha[:7]

    def revert_working_tree(self, paths: list[str] | None = None) -> None:
        """Discard a rejected candidate: restore tracked files to HEAD."""
        if paths:
            self.repo.git.checkout("--", *paths)
        else:
            self.repo.git.checkout("--", ".")

    def log(self, branch: str | None = None) -> list:
        """Return the commit objects on *branch* (defaults to the active branch)."""
        rev = branch or self.repo.active_branch.name
        return list(self.repo.iter_commits(rev))
