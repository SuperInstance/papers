#!/usr/bin/env python3
"""Check the white-paper collection for broken links and missing titles.

This is the gate for the papers repository. It fails loudly rather than
skipping: a paper whose abstract links to a file that does not exist, or a
document with no H1 title, is a defect in the collection, not a style
preference.

Run:  python3 scripts/check-docs.py
Exit: 0 when every check passes, 1 otherwise (one line per failure).
"""
from __future__ import annotations

import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Markdown links to a disple relative path: [text](path.md) or [text](path.md#anchor)
LINK_RE = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")


def markdown_files() -> list[str]:
    out = []
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = [d for d in dirnames if d not in {".git", ".github", "scripts", "__pycache__"}]
        for name in filenames:
            if name.endswith(".md"):
                out.append(os.path.relpath(os.path.join(dirpath, name), ROOT))
    return sorted(out)


def main() -> int:
    failures: list[str] = []
    files = markdown_files()

    if not files:
        print("no markdown files found", file=sys.stderr)
        return 1

    for rel in files:
        path = os.path.join(ROOT, rel)
        with open(path, encoding="utf-8") as fh:
            lines = fh.read().splitlines()

        # 1. Every document starts with a level-1 title.
        if not any(line.startswith("# ") for line in lines[:5]):
            failures.append(f"{rel}: no H1 title in the first 5 lines")

        # 2. Every relative link resolves to a file that exists.
        for line_no, line in enumerate(lines, start=1):
            for target in LINK_RE.findall(line):
                if target.startswith(("http://", "https://", "mailto:", "#")):
                    continue
                clean = target.split("#", 1)[0].split("?", 1)[0]
                if not clean:
                    continue
                resolved = os.path.normpath(os.path.join(os.path.dirname(path), clean))
                if not os.path.exists(resolved):
                    rel_target = os.path.relpath(resolved, ROOT)
                    failures.append(f"{rel}:{line_no}: broken link -> {target} (resolved to {rel_target})")

    if failures:
        for failure in failures:
            print(f"FAIL {failure}")
        print(f"\n{len(failures)} problem(s) found in {len(files)} document(s)")
        return 1

    print(f"OK {len(files)} documents: titles present, links resolve")
    return 0


if __name__ == "__main__":
    sys.exit(main())
