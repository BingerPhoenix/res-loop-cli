"""``assert:<test.py>`` — score = fraction of pytest cases that pass.

The test file is expected to read the artifact from disk (the engine has
already written the candidate before scoring). We run pytest in a subprocess
so it can't perturb the parent test session, and parse the summary line.
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

_COUNT = {
    "passed": re.compile(r"(\d+) passed"),
    "failed": re.compile(r"(\d+) failed"),
    "errors": re.compile(r"(\d+) error"),
}


def _count(kind: str, text: str) -> int:
    m = _COUNT[kind].search(text)
    return int(m.group(1)) if m else 0


class AssertionMetric:
    def __init__(self, test_path: str) -> None:
        self.test_path = str(Path(test_path))
        self.last_cost_usd = 0.0

    def score(self, artifact: str) -> tuple[float, str]:  # noqa: ARG002 (file already on disk)
        proc = subprocess.run(
            [sys.executable, "-m", "pytest", self.test_path,
             "-q", "--no-header", "-p", "no:cacheprovider"],
            capture_output=True,
            text=True,
        )
        out = proc.stdout + proc.stderr
        passed = _count("passed", out)
        failed = _count("failed", out) + _count("errors", out)
        total = passed + failed
        value = passed / total if total else 0.0
        return value, f"{passed}/{total} pytest cases passed"
