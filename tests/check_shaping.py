#!/usr/bin/env python3
"""Shape real UI strings with HarfBuzz and fail the build when something is wrong.

    uv run python tests/check_shaping.py [-v]

  metrics    hhea == typo, line-height as configured, installable, file size
  coverage   no missing glyphs, Arabic-keyboard letters and digits show Urdu shapes
  joining    every letter took the form Unicode joining rules demand
  contact    joined strokes really touch
  fit        labels sit inside a 44px button, centred, and nothing passes the clip box
  words      gaps are the same whether text is laid out whole (iOS, web) or word by word (Android)
  bilingual  digits are tabular, English sits on the shared baseline and matches alef
  outlines   no stroke crumples between the drawn weights
  jadeed     Urdu numbers by default, a dash for a full stop, a real hook on choti he
  surkhi     joins hold and ink stays whole while weight, stretch and slant move together
  kitabat    same glyphs in the same places as the App font, with the drawings alternating
"""

from __future__ import annotations

import argparse
import json
import os
import re
import statistics
import sys
import tomllib
import unicodedata
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path

import pathops
import uharfbuzz as hb
from fontTools.pens.areaPen import AreaPen
from fontTools.pens.recordingPen import RecordingPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parents[1]
CFG = tomllib.loads((ROOT / "sources" / "font.toml").read_text())
CORPUS = tomllib.loads((ROOT / "tests" / "corpus" / "ui_strings.toml").read_text())["string"]
APP = ROOT / "fonts" / "variable" / f"{CFG['styles']['app']['file_stem']}[wght].ttf"
JADEED = ROOT / "fonts" / "variable" / f"{CFG['styles']['jadeed']['file_stem']}[wght].ttf"
SURKHI = ROOT / "fonts" / "variable" / f"{CFG['styles']['surkhi']['file_stem']}[KSHD,slnt,wght].ttf"
KITABAT = CFG["styles"]["kitabat"]
BUTTON, TEXT_PX, MAX_KB = 44, 16, 400
LABEL = 24  # longer strings are sentences, not button labels

# Joining behaviour from Unicode ArabicShaping.txt, limited to the letters we test.
RIGHT = set("اآأإدڈذرڑزژوؤےۓۃة")
NON_JOINING = set("ء")
JOIN_CAUSING = {"\u200d"}


@dataclass
class Report:
    failures: list[str] = field(default_factory=list)
    checks: int = 0

    def ok(self, cond: bool, msg: str) -> None:
        self.checks += 1
        if not cond:
            self.failures.append(msg)


@dataclass
class Shaped:
    name: str
    cluster: int
    x: float
    y: float
    adv: float


class Face:
    def __init__(self, path: Path, wght: float | dict | None = None):
        tt = TTFont(path, lazy=True)
        self.order, self.cmap = tt.getGlyphOrder(), tt.getBestCmap()
        self.gid = {n: i for i, n in enumerate(self.order)}
        self.marks = {n for n, c in tt["GDEF"].table.GlyphClassDef.classDefs.items() if c == 3}
        self.font = hb.Font(hb.Face(hb.Blob.from_file_path(str(path))))
        if wght is not None:
            self.font.set_variations(wght if isinstance(wght, dict) else {"wght": wght})
        self._paths: dict[str, pathops.Path] = {}

    def shape(self, text: str, rtl: bool) -> list[Shaped]:
        buf = hb.Buffer()
        buf.add_str(text)
        buf.direction, buf.script, buf.language = ("rtl", "Arab", "ur") if rtl else ("ltr", "Latn", "en")
        hb.shape(self.font, buf)
        out, x, y = [], 0, 0
        for i, p in zip(buf.glyph_infos, buf.glyph_positions):
            out.append(Shaped(self.order[i.codepoint], i.cluster, x + p.x_offset, y + p.y_offset, p.x_advance))
            x += p.x_advance
        return out

    def path(self, g: Shaped) -> pathops.Path:
        if g.name not in self._paths:
            p = pathops.Path()
            self.font.draw_glyph_with_pen(self.gid[g.name], p.getPen())
            p.simplify(fix_winding=True)
            self._paths[g.name] = p
        out = pathops.Path()
        self._paths[g.name].draw(TransformPen(out.getPen(), (1, 0, 0, 1, g.x, g.y)))
        return out

    def box(self, g: Shaped):
        e = self.font.get_glyph_extents(self.gid[g.name])
        return (g.y + e.y_bearing + e.height, g.y + e.y_bearing) if e and e.height else None

    def advance(self, ch: str) -> float:
        return sum(g.adv for g in self.shape(ch, False))


def area(p: pathops.Path) -> float:
    return abs(p.area) if len(list(p.segments)) else 0.0


def overlap(a: pathops.Path, b: pathops.Path) -> float:
    if not len(list(a.segments)) or not len(list(b.segments)):
        return 0.0
    A, B = a.bounds, b.bounds
    if A[2] <= B[0] or B[2] <= A[0] or A[3] <= B[1] or B[3] <= A[1]:
        return 0.0
    return area(pathops.op(a, b, pathops.PathOp.INTERSECTION))


def is_mark(c: str) -> bool:
    return unicodedata.category(c) == "Mn"


def is_arabic(c: str) -> bool:
    """Right-to-left Arabic-script character. Digits and their separators run left to right."""
    return "\u0600" <= c <= "\u06ff" and unicodedata.category(c) != "Nd" and c not in "\u066b\u066c"


def runs(text: str) -> list[tuple[str, bool]]:
    """Split into (text, is_rtl) in logical order.

    A small stand-in for the Unicode bidi algorithm: neutrals take the direction of
    both neighbours when they agree, else the paragraph's (RTL). Apps get the real one
    from the platform; HarfBuzz itself only ever sees single-direction runs.
    """
    kind = [None if not (is_arabic(c) or is_mark(c) or c.isalnum() or c in JOIN_CAUSING | {"\u200c", "\u066b", "\u066c"})
            else (is_arabic(c) or is_mark(c) or c in JOIN_CAUSING | {"\u200c"}) for c in text]
    for i, k in enumerate(kind):
        if k is None:
            before = next((q for q in reversed(kind[:i]) if q is not None), True)
            after = next((q for q in kind[i + 1:] if q is not None), True)
            kind[i] = before if before == after else True
    out: list[tuple[str, bool]] = []
    for c, k in zip(text, kind):
        if out and out[-1][1] == k:
            out[-1] = (out[-1][0] + c, k)
        else:
            out.append((c, k))
    return out


def expected_forms(text: str) -> dict[int, str]:
    """index -> 'isol' | 'init' | 'medi' | 'fina', from joining types alone."""
    solid = [(i, c) for i, c in enumerate(text) if not is_mark(c)]

    def joins(c, forward):
        if c in JOIN_CAUSING:
            return True
        if not (is_arabic(c) and c.isalpha()) or c in NON_JOINING:
            return False
        return c not in RIGHT if forward else True

    out = {}
    for n, (i, c) in enumerate(solid):
        if not (is_arabic(c) and c.isalpha()):
            continue
        prev = n > 0 and joins(solid[n - 1][1], True) and joins(c, False)
        nxt = n + 1 < len(solid) and joins(c, True) and joins(solid[n + 1][1], False)
        out[i] = {(0, 0): "isol", (0, 1): "init", (1, 1): "medi", (1, 0): "fina"}[(int(prev), int(nxt))]
    return out


def form_of(name: str) -> str:
    # Noto draws lam-alef as two touching letters and names them by the pair's own position.
    if name.startswith("lam-ar.isol.LA"):
        return "init"
    if name.startswith("lam-ar.fina.LA"):
        return "medi"
    if name.startswith("alef") and ".LA" in name:
        return "fina"
    m = re.search(r"\.(init|medi|fina)\b", name)
    return m[1] if m else "isol"


# --- checks --------------------------------------------------------------------
def check_file(path: Path, r: Report, limit: int = MAX_KB, cfg: dict = CFG) -> None:
    tt, m, em = TTFont(path), cfg["metrics"], cfg["size"]["units_per_em"]
    os2, hhea = tt["OS/2"], tt["hhea"]
    where = path.name
    r.ok(tt["head"].unitsPerEm == em, f"{where}: em is {tt['head'].unitsPerEm}")
    r.ok((hhea.ascent, hhea.descent, hhea.lineGap) == (m["ascender"], m["descender"], 0), f"{where}: hhea differs from font.toml")
    r.ok((os2.sTypoAscender, os2.sTypoDescender, os2.sTypoLineGap) == (hhea.ascent, hhea.descent, 0),
         f"{where}: OS/2 differs from hhea, so line-height would change between platforms")
    r.ok(bool(os2.fsSelection & 1 << 7), f"{where}: USE_TYPO_METRICS is off")
    r.ok(os2.fsType == 0, f"{where}: not installable")
    r.ok(path.stat().st_size / 1024 <= limit, f"{where}: over {limit} KB")
    cmap = tt.getBestCmap()
    for typed, shown in {"ك": "ک", "ي": "ی", "ه": "ہ", "٤": "۴", "٧": "۷"}.items():
        r.ok(cmap.get(ord(typed)) == cmap.get(ord(shown)), f"{where}: {typed} does not show as {shown}")


def check_strings(path: Path, wght: float | None, cfg: dict = CFG):
    """-> (report, per-string (id, clear px, centre offset px))"""
    r, face, m, rows = Report(), Face(path, wght), cfg["metrics"], []
    label = f"{path.stem.split('[')[0]} {'/'.join(map(str, wght.values())) if isinstance(wght, dict) else wght or ''}".strip()
    mid = (m["ascender"] + m["descender"]) / 2
    for item in CORPUS:
        where, lo, hi = f"[{label}] {item['id']}", 0.0, 0.0
        for text, rtl in runs(item["text"]):
            glyphs = face.shape(text, rtl)
            for g in glyphs:
                r.ok(g.name != ".notdef", f"{where}: no glyph for {text[g.cluster]!r}")
                if b := face.box(g):
                    lo, hi = min(lo, b[0]), max(hi, b[1])
            if not rtl:
                continue
            words = [w for w in text.split(" ") if w]
            if len(words) > 1 and " " * 2 not in text:
                width = lambda t: sum(g.adv for g in face.shape(t, True))
                apart = sum(map(width, words)) + text.count(" ") * width(" ")
                each = (apart - width(text)) / text.count(" ") / cfg["size"]["units_per_em"]
                r.ok(abs(each) <= .09, f"{where}: gaps are {each:+.2f} em wider on Android")
            want = expected_forms(text)
            letters = [g for g in glyphs if g.name not in face.marks and g.cluster in want]
            for g in letters:
                if "_" in g.name:  # two letters drawn as one; the shape itself is the join
                    continue
                r.ok(form_of(g.name) == want[g.cluster],
                     f"{where}: {text[g.cluster]} is {form_of(g.name)} ({g.name}), should be {want[g.cluster]}")
            for left, right in zip(letters, letters[1:]):
                if form_of(right.name) in ("init", "medi") and "_" not in right.name:
                    near = Shaped(left.name, 0, left.x + 3, left.y, 0)  # flush counts as touching
                    r.ok(overlap(face.path(near), face.path(right)) > 0, f"{where}: {right.name} does not touch {left.name}")
        r.ok(hi <= m["win_ascent"] and lo >= -m["win_descent"], f"{where}: ink {lo:.0f}..{hi:.0f} passes the clip box")
        if not item.get("vowelled"):
            px = TEXT_PX / cfg["size"]["units_per_em"]
            rows.append((item["id"], BUTTON / 2 - max(hi - mid, mid - lo) * px, ((hi + lo) / 2 - mid) * px))
    for d in ("0123456789", "۰۱۲۳۴۵۶۷۸۹") if not cfg.get("headline") else ():
        r.ok(len({face.advance(c) for c in d}) == 1, f"[{label}] {d} are not tabular")
    top = lambda c: next(b for g in face.shape(c, c != "H") if (b := face.box(g)))
    r.ok(abs(top("H")[0]) <= 20 and abs(top("4")[0]) <= 20, f"[{label}] English does not sit on the baseline")
    tall = lambda c: top(c)[1] - top(c)[0]  # a lone alef floats a little in Nastaliq, so compare heights
    r.ok(.9 <= tall("ا") / tall("H") <= 1.15, f"[{label}] alef is {tall('ا'):.0f} tall, H is {tall('H'):.0f}")
    labels = {i["id"] for i in CORPUS if len(i["text"]) <= LABEL}
    tight = min((q for q in rows if q[0] in labels), key=lambda q: q[1])
    r.ok(tight[1] >= 1, f"[{label}] {tight[0]}: only {tight[1]:.1f}px clear in a {BUTTON}px button")
    off = statistics.median(q[2] for q in rows)
    r.ok(abs(off) <= 1, f"[{label}] typical text sits {off:+.1f}px off centre")
    return r, (label, tight, off), rows


def check_outlines(path: Path, weights: list[int]):
    """Every stroke should gain ink steadily. A sudden loss means two masters disagree."""
    r, faces = Report(), [Face(path, w) for w in weights]
    for name in faces[0].order:
        inks = []
        for f in faces:
            rec = RecordingPen()
            f.font.draw_glyph_with_pen(f.gid[name], rec)
            strokes, pen = [], None
            for op, pts in rec.value:
                if op == "moveTo":
                    pen = AreaPen()
                getattr(pen, op)(*pts)
                if op == "closePath":
                    strokes.append(abs(pen.value))
            inks.append(strokes)
        for n, ink in enumerate(zip(*inks)):
            for i in range(1, len(ink) - 1):
                r.ok(ink[i] >= .75 * min(ink[i - 1], ink[i + 1]),
                     f"[{path.stem} {weights[i]}] {name}: stroke {n + 1} crumples, ink {[round(a) for a in ink]}")
    return r, None, []


def check_jadeed(wght: int):
    r, f = Report(), Face(JADEED, wght)
    at = f"[{JADEED.stem} {wght}]"
    for c, glyph in {"۴": "four-persian.urdu", "۶": "six-ar", "۷": "seven-persian.urdu"}.items():
        r.ok(f.cmap[ord(c)] == glyph, f"{at} {c} is not the Urdu shape")
    dash = f.path(f.shape("۔", True)[0]).bounds
    r.ok(dash[2] - dash[0] > 1.6 * (dash[3] - dash[1]) and abs(dash[1]) < 3, f"{at} the full stop is not a dash on the baseline")
    he = next(g for g in f.shape("ہے", True) if ".init" in g.name)
    hook = [c.bounds for c in f.path(he).contours if c.bounds[3] < 0]
    r.ok(len(hook) == 1 and hook[0][3] - hook[0][1] > 150, f"{at} choti he has no clear hook: {hook}")
    return r, None, []


def check_surkhi():
    """The stretch axis must lengthen joined words, only where letters join, by an even step."""
    r = Report()
    plain, wide = (Face(SURKHI, {"wght": 900, "KSHD": k}) for k in (0, 100))
    width = lambda f, t: sum(g.adv for g in f.shape(t, True))
    step = width(wide, "بب") - width(plain, "بب")
    r.ok(step > 300, f"[Surkhi] one join only grows by {step}")
    for word, joins in {"ا": 0, "دور": 0, "نہیں": 3, "بتاتا": 3, "سستا": 3, "محبت": 3, "کہا": 2, "بھائی": 3, "گھر": 2}.items():
        grown = width(wide, word) - width(plain, word)
        r.ok(abs(grown - joins * step) <= 8 * max(joins, 1), f"[Surkhi] {word} grows by {grown}, expected {joins} x {step}")
    for t in ("ہے", "چچا"):
        dots = [sum(1 for g in f.shape(t, True) if g.name in f.marks) for f in (plain, wide)]
        r.ok(dots[0] == dots[1], f"[Surkhi] {t} loses marks when stretched")
    return r, None, []


def check_kitabat(cut: str):
    """Kitabat must place everything exactly where Roshnai does, only narrower."""
    r = Report()
    hand = Face(ROOT / "fonts" / "static" / f"{KITABAT['file_stem']}-{cut}.ttf")
    app = Face(APP, KITABAT["cuts"][cut]["from"])
    k = KITABAT["cuts"][cut]["squeeze"]
    english = {n for n in app.order if n.startswith("inter.")} | {app.cmap[c] for c in range(0x21, 0x7F)}
    plain = lambda n: re.sub(r"\.hand\d$", "", n)
    dealt = set()
    for item in CORPUS:
        for text, rtl in runs(item["text"]):
            a, b = hand.shape(text, rtl), app.shape(text, rtl)
            r.ok([plain(g.name) for g in a] == [g.name for g in b], f"[Kitabat {cut}] {item['id']}: different glyphs")
            # A static cut rounds each position once, so a long line drifts by a few units.
            if not rtl:  # English keeps its full width
                continue
            slack = 3 + .5 * len(a)
            pen = want_pen = 0
            for g, h in zip(a, b):
                f = 1 if h.name in english else k
                want_x, want_adv = want_pen + (h.x - pen) * f, h.adv * f
                pen, want_pen = pen + h.adv, want_pen + want_adv
                r.ok(abs(g.x - want_x) <= slack and abs(g.y - h.y) <= 3 and abs(g.adv - want_adv) <= 3,
                     f"[Kitabat {cut}] {item['id']}: {g.name} moved by {g.x - want_x:.0f},{g.y - h.y:.0f}")
                dealt.add(g.name[-5:] if g.name != plain(g.name) else "")
    r.ok(dealt == {"", "hand1", "hand2"}, f"[Kitabat {cut}] drawings are not alternating: {dealt}")
    repeat = [g.name for g in hand.shape("ہے ہے ہے", True) if "yehbarree" in g.name]
    r.ok(len(set(repeat)) == 3, f"[Kitabat {cut}] a repeated word looks identical: {repeat}")
    return r, None, []


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("-v", "--verbose", action="store_true", help="print the fit of every string")
    ap.add_argument("--json", type=Path, help="also write a summary for the website")
    args = ap.parse_args()
    r = Report()
    jadeed = {**CFG, **{k: CFG["styles"]["jadeed"][k] for k in ("size", "metrics")}}
    up, down = KITABAT["line"]
    hand = {**CFG, "metrics": {**CFG["metrics"], "ascender": up, "descender": down}}
    loud = {**CFG, **{k: CFG["styles"]["surkhi"][k] for k in ("size", "metrics")}, "headline": True}
    check_file(APP, r)
    check_file(SURKHI, r, cfg=loud)
    check_file(JADEED, r, cfg=jadeed)
    hands = {c: ROOT / "fonts" / "static" / f"{KITABAT['file_stem']}-{c}.ttf" for c in KITABAT["cuts"]}
    for p in hands.values():
        check_file(p, r, limit=800, cfg=hand)
    with ProcessPoolExecutor(max_workers=os.cpu_count()) as pool:
        jobs = [pool.submit(check_strings, APP, w) for w in (400, 550, 700)]
        jobs += [pool.submit(check_strings, p, None, hand) for p in hands.values()]
        jobs += [pool.submit(check_kitabat, c) for c in hands]
        jobs += [pool.submit(check_strings, JADEED, w, jadeed) for w in (100, 400, 650, 900)]
        jobs += [pool.submit(check_jadeed, w) for w in (100, 400, 650, 900)]
        jobs += [pool.submit(check_strings, SURKHI, {"wght": w, "KSHD": k, "slnt": s}, loud)
                 for w, k, s in ((900, 0, 0), (400, 0, 0), (900, 100, 0), (650, 40, -6), (400, 100, -12))]
        jobs += [pool.submit(check_surkhi), pool.submit(check_outlines, SURKHI, [400, 525, 650, 775, 900])]
        jobs += [pool.submit(check_outlines, APP, [400, 550, 700]), pool.submit(check_outlines, JADEED, [100, 250, 400, 650, 900])]
        results = [j.result() for j in jobs]
    lines = []
    for part, fit, rows in results:
        r.checks += part.checks
        r.failures += part.failures
        if fit:
            lines.append(f"  {fit[0]:<26} tightest {fit[1][1]:.1f}px clear ({fit[1][0]}), typical centring {fit[2]:+.1f}px")
        if args.verbose:
            lines += [f"      {i:<24} clear {c:5.1f}px  centre {o:+.1f}px" for i, c, o in rows]
    if args.json:
        args.json.write_text(json.dumps({"checks": r.checks, "failed": len(r.failures), "strings": len(CORPUS)}))
    print(f"Shaping checks: {r.checks} run, {len(r.failures)} failed, {len(CORPUS)} strings; {BUTTON}px button, {TEXT_PX}px text")
    print("\n".join(lines))
    for f in r.failures:
        print("  FAIL", f)
    return 1 if r.failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
