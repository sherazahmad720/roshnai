#!/usr/bin/env python3
"""Assemble the website: site/ + the built fonts + download zip + check results -> _site/

    uv run python scripts/site.py
"""
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "_site"


def bundle(target: Path) -> None:
    """Everything a person needs, in one zip."""
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as z:
        for p in sorted((ROOT / "fonts").rglob("*")):
            if p.is_file():
                z.write(p, Path("Roshnai") / p.relative_to(ROOT / "fonts"))
        z.write(ROOT / "OFL.txt", "Roshnai/OFL.txt")


def main() -> int:
    shutil.rmtree(OUT, ignore_errors=True)
    shutil.copytree(ROOT / "site", OUT)
    shutil.copytree(ROOT / "fonts" / "web", OUT / "fonts")
    bundle(OUT / "Roshnai.zip")
    return subprocess.call([sys.executable, str(ROOT / "tests" / "check_shaping.py"), "--json", str(OUT / "checks.json")])


if __name__ == "__main__":
    raise SystemExit(main())
