#!/usr/bin/env python3
"""Report broken relative links and repeated link targets in Markdown files.

Usage: check-links.py [file.md ...]   (default: every tracked *.md)
"""
import os
import re
import subprocess
import sys

files = (
    sys.argv[1:]
    or subprocess.check_output(["git", "ls-files", "-z", "*.md"])
    .decode()
    .split("\0")[:-1]
)
for f in files:
    # git ls-files still lists files deleted from the working tree
    if not os.path.exists(f):
        print(f"{f}: no such file", file=sys.stderr)
        continue
    in_code, seen = False, {}
    with open(f, encoding="utf-8") as fh:
        for i, line in enumerate(fh, 1):
            if line.startswith("```"):
                in_code = not in_code
                continue
            if in_code:
                continue
            for target in re.findall(r"\]\(([^)\s]+)\)", line):
                path = target.split("#")[0]
                if not path or re.match(r"[a-z]+:", path):
                    continue
                seen.setdefault(path, []).append(i)
                if not os.path.exists(os.path.join(os.path.dirname(f), path)):
                    print(f"{f}:{i}: broken link {target}")
    for path, lines in seen.items():
        if len(lines) >= 2:
            print(f"{f}: {path} linked {len(lines)} times (lines {lines})")
