#!/usr/bin/env python3
"""Fail if the fonts committed in git are not what the sources build.

Compares outlines, metrics and layout rather than raw bytes, so a different zlib or
operating system does not raise a false alarm.
"""
import io
import subprocess
import sys
from pathlib import Path

from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parents[1]
SKIP = {"head"}  # carries the file checksum


def main() -> int:
    bad = []
    names = subprocess.run(["git", "ls-files", "-z", "fonts"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split("\0")
    ttfs = [n for n in names if n.endswith(".ttf")]
    for name in ttfs:
        old = TTFont(io.BytesIO(subprocess.run(["git", "show", f"HEAD:{name}"], cwd=ROOT, capture_output=True, check=True).stdout))
        new = TTFont(ROOT / name)
        tags = set(old.reader.keys()) | set(new.reader.keys())
        diff = [t for t in sorted(tags - SKIP) if t not in old.reader or t not in new.reader or old.reader[t] != new.reader[t]]
        if diff:
            bad.append(f"{name}: {', '.join(diff)}")
    print(f"{len(ttfs)} committed fonts compared, {len(bad)} differ")
    print("\n".join(bad))
    return 1 if bad or not ttfs else 0


if __name__ == "__main__":
    sys.exit(main())
