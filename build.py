#!/usr/bin/env python3
"""Build the Roshnai family from the vendored Noto Nastaliq Urdu, Alexandria and Inter sources.

    uv run python build.py              variable font, web font, then the shaping checks
    uv run python build.py --static     also one TTF per named weight
    uv run python build.py --no-check   skip the checks
"""

from __future__ import annotations

import argparse
import calendar
import hashlib
import os
import subprocess
import sys
import tomllib
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "scripts"))
import kitabat  # noqa: E402
from adapt import compile_app, compile_jadeed, rename  # noqa: E402

FONTS, CACHE = ROOT / "fonts", ROOT / "build"
CFG = tomllib.loads((ROOT / "sources" / "font.toml").read_text())
# One fixed timestamp: the same sources always give byte-identical fonts.
os.environ.setdefault("SOURCE_DATE_EPOCH", str(calendar.timegm(CFG["names"]["build_date"].timetuple())))
VENDOR = ROOT / "sources" / "vendor"
NOTO = VENDOR / "noto-nastaliq" / "NotoNastaliqUrdu.glyphspackage"
ALEXANDRIA = VENDOR / "alexandria" / "Alexandria.glyphs"


def masters(source: Path) -> Path:
    """A Glyphs source as UFO masters. Cached, because vendored sources never change."""
    key = hashlib.sha256("".join(f"{p.name}{p.stat().st_size}" for p in (sorted(source.rglob("*")) or [source])).encode()).hexdigest()[:12]
    out = CACHE / f"masters-{key}"
    ds = out / f"{source.stem}.designspace"
    if not ds.exists():
        print(f"Converting {source.name} (first run only)", flush=True)
        subprocess.run([sys.executable, "-m", "fontmake", "-g", str(source), "-o", "ufo", "--master-dir", str(out),
                        "--verbose", "ERROR"], check=True, stdout=subprocess.DEVNULL)
    return ds


def save(font: TTFont, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    font.save(path)
    print(f"  {path.relative_to(ROOT)}  {path.stat().st_size / 1024:.0f} KB")
    return path


def web(src: Path, name: str) -> None:
    font = TTFont(src)
    font.flavor = "woff2"
    save(font, FONTS / "web" / f"{name}.woff2")


def cut_static(src: Path, name: str, wght: float) -> tuple[str, TTFont]:
    return name, instancer.instantiateVariableFont(TTFont(src), {"wght": wght}, updateFontNames=True)


def cut_kitabat(app: Path, name: str) -> tuple[str, TTFont]:
    style = CFG["styles"]["kitabat"]
    cut = style["cuts"][name]
    font = instancer.instantiateVariableFont(TTFont(app), {"wght": cut["from"]})
    kitabat.make(font, cut["spread"], cut["wobble"], cut["squeeze"], cut["grain"])
    font["hhea"].ascent, font["hhea"].descent = font["OS/2"].sTypoAscender, font["OS/2"].sTypoDescender = style["line"]
    rename(font, style, name, bold=name == "Bold")
    return name, font


def stylesheet() -> None:
    """One CSS file that loads the whole family."""
    faces = []
    for st in (CFG["styles"]["app"], CFG["styles"]["jadeed"]):
        weights = (st.get("instances") or CFG["instances"]).values()
        faces.append((st["family"], f"{min(weights)} {max(weights)}", st["file_stem"]))
    hand = CFG["styles"]["kitabat"]
    faces += [(hand["family"], w, f"{hand['file_stem']}-{n}") for n, w in (("Regular", 400), ("Bold", 700))]
    css = [f"/* {CFG['names']['project_url']} | SIL Open Font License 1.1 */"]
    css += [f'@font-face {{ font-family: "{f}"; font-weight: {w}; font-display: swap; src: url("{file}.woff2") format("woff2"); }}'
            for f, w, file in faces]
    (FONTS / "web" / "roshnai.css").write_text("\n".join(css) + "\n")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--static", action="store_true", help="also build static TTFs")
    ap.add_argument("--no-check", action="store_true", help="skip the HarfBuzz checks")
    args = ap.parse_args()

    app_style, hand, jadeed = (CFG["styles"][k] for k in ("app", "kitabat", "jadeed"))
    with ProcessPoolExecutor() as pool:
        print(f"Building {app_style['family']} and {jadeed['family']}", flush=True)
        jobs = [(st, pool.submit(fn, masters(src), CFG, st)) for st, fn, src in
                ((app_style, compile_app, NOTO), (jadeed, compile_jadeed, ALEXANDRIA))]
        built = {}
        for st, job in jobs:
            built[st["file_stem"]] = save(job.result(), FONTS / "variable" / f"{st['file_stem']}[wght].ttf")
            web(built[st["file_stem"]], st["file_stem"])
        app = built[app_style["file_stem"]]
        print(f"Building {hand['family']}" + (" and static cuts" if args.static else ""), flush=True)
        hands = [pool.submit(cut_kitabat, app, name) for name in hand["cuts"]]
        cuts = [(st["file_stem"], pool.submit(cut_static, built[st["file_stem"]], name, w))
                for st in (app_style, jadeed) for name, w in (st.get("instances") or CFG["instances"]).items()] if args.static else []
        for job in hands:
            name, font = job.result()
            web(save(font, FONTS / "static" / f"{hand['file_stem']}-{name}.ttf"), f"{hand['file_stem']}-{name}")
        for stem, job in cuts:
            name, font = job.result()
            save(font, FONTS / "static" / f"{stem}-{name}.ttf")
    stylesheet()
    if args.no_check:
        return 0
    return subprocess.call([sys.executable, str(ROOT / "tests" / "check_shaping.py")])


if __name__ == "__main__":
    raise SystemExit(main())
