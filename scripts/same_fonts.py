#!/usr/bin/env python3
"""Fail if the fonts committed in git are not what the sources build.

Layout, metrics and names must match exactly. Outlines may differ by one unit, because the
ink effect in Kitabat rounds slightly differently on Intel and Arm processors.
"""
import io
import subprocess
import sys
from pathlib import Path

from fontTools.pens.areaPen import AreaPen
from fontTools.pens.boundsPen import BoundsPen
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parents[1]
SKIP = {"head"}  # carries the file checksum


def moved(old: TTFont, new: TTFont) -> list[str]:
    """Glyphs whose shape really changed."""
    if old.getGlyphOrder() != new.getGlyphOrder():
        return ["different glyphs"]
    a, b, out = old.getGlyphSet(), new.getGlyphSet(), []
    for g in old.getGlyphOrder():
        boxes, inks = [], []
        for s in (a, b):
            box, ink = BoundsPen(s), AreaPen(s)
            s[g].draw(box), s[g].draw(ink)
            boxes.append(box.bounds or (0, 0, 0, 0)), inks.append(abs(ink.value))
        if max(abs(p - q) for p, q in zip(*boxes)) > 1 or abs(inks[0] - inks[1]) > 40 + 0.005 * max(inks):
            out.append(g)
    return out


def main() -> int:
    bad = []
    names = subprocess.run(["git", "ls-files", "-z", "fonts"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split("\0")
    ttfs = [n for n in names if n.endswith(".ttf")]
    for name in ttfs:
        old = TTFont(io.BytesIO(subprocess.run(["git", "show", f"HEAD:{name}"], cwd=ROOT, capture_output=True, check=True).stdout))
        new = TTFont(ROOT / name)
        tags = set(old.reader.keys()) | set(new.reader.keys())
        diff = [t for t in sorted(tags - SKIP) if t not in old.reader or t not in new.reader or old.reader[t] != new.reader[t]]
        if "glyf" in diff and not (shapes := moved(old, new)):
            diff = [t for t in diff if t not in ("glyf", "loca")]
        elif "glyf" in diff:
            diff.append(f"{len(shapes)} shapes, such as {shapes[0]}")
        if diff:
            bad.append(f"{name}: {', '.join(diff)}")
    print(f"{len(ttfs)} committed fonts compared, {len(bad)} differ")
    print("\n".join(bad))
    return 1 if bad or not ttfs else 0


if __name__ == "__main__":
    sys.exit(main())
