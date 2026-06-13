#!/usr/bin/env python3
"""Rename the template package + entry point.

Usage: python scripts/rename.py <new_name>

Blunt but effective: renames the package directory and replaces the token
"loop" across text files (pyproject, imports, docs). Review the diff after.
"""

import pathlib
import re
import sys

OLD = "loop"


def main() -> None:
    if len(sys.argv) != 2:
        sys.exit("usage: python scripts/rename.py <new_name>")
    new = sys.argv[1]
    if not re.fullmatch(r"[a-z][a-z0-9_]*", new):
        sys.exit("name must be a valid lowercase python identifier")
    root = pathlib.Path(__file__).resolve().parent.parent
    (root / OLD).rename(root / new)
    for p in root.rglob("*"):
        if p.is_file() and p.suffix in {".py", ".toml", ".md", ".cfg", ".txt", ".yml", ".yaml"}:
            t = p.read_text()
            if OLD in t:
                p.write_text(t.replace(OLD, new))
    print(f"renamed '{OLD}' -> '{new}'. next: make install && make test")


if __name__ == "__main__":
    main()
