"""Kitabat: the hand-written newspaper style.

Until the early 1980s Urdu newspapers were not typeset. A katib wrote every column with a
reed pen and the page was printed by lithography. Three things give that page its warmth:

  ink      wet ink spreads, so hairlines fill out and corners go soft
  hand     no edge is mathematically perfect
  variety  the same letter is never written the same way twice

This module applies all three to a static cut of the App style. Variety comes from two more
drawings of every letter, which the `calt` feature deals out in turn as text is typed.
"""

from __future__ import annotations

import math
import random
from copy import deepcopy

import pathops
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables import otTables as ot

VARIANTS = ("hand1", "hand2")
WAVE = 900  # length of the hand's drift in font units; shorter reads as bumps, not as a hand
GRAIN = 30  # distance between nudges along an edge
FINE = 4  # work this much larger, so round shapes stay round


def _field(seed: str, amp: float, wave: float, keep: list[tuple[float, float]]):
    """A smooth random push. It dies away at the joins, so connected strokes still meet."""
    rnd = random.Random(seed)
    waves = [(rnd.uniform(0, 2 * math.pi), wave * rnd.uniform(.8, 1.7), rnd.uniform(0, 2 * math.pi), rnd.uniform(0, 2 * math.pi))
             for _ in range(4)]

    def push(x, y):
        dx = sum(math.sin((x * math.cos(a) + y * math.sin(a)) * 2 * math.pi / w + p) for a, w, p, _ in waves) / 2
        dy = sum(math.sin((x * math.cos(a) + y * math.sin(a)) * 2 * math.pi / w + q) for a, w, _, q in waves) / 2
        f = 1.0
        for kx, ky in keep:
            f *= 1 - math.exp(-((x - kx) ** 2 + (y - ky) ** 2) / 95 ** 2)
        return x + dx * amp * f, y + dy * amp * f

    return push


def _rough(contour, step: float, amp: float, seed: str) -> list[tuple[float, float]]:
    """Walk an outline and nudge it, the way ink creeps into the grain of paper.

    Returns off-curve points only. TrueType joins those with smooth curves, so the edge
    comes out soft and uneven, never jagged, and costs very few bytes.
    """
    rnd, pts, last = random.Random(seed), [], None
    for op, seg in contour.segments:
        if op == "moveTo":
            last = first = seg[0]
        elif op in ("lineTo", "qCurveTo"):
            quads, q0 = [], last
            offs = list(seg[:-1])
            for i, c in enumerate(offs):
                end = seg[-1] if i == len(offs) - 1 else tuple((a + b) / 2 for a, b in zip(c, offs[i + 1]))
                quads.append((q0, c, end))
                q0 = end
            for a, c, b in quads or [(last, tuple((u + v) / 2 for u, v in zip(last, seg[-1])), seg[-1])]:
                n = 6
                pts += [((1 - t) ** 2 * a[0] + 2 * t * (1 - t) * c[0] + t * t * b[0],
                         (1 - t) ** 2 * a[1] + 2 * t * (1 - t) * c[1] + t * t * b[1]) for t in (k / n for k in range(n))]
            last = seg[-1]
    if last != first:
        pts.append(last)
    pts.append(first)
    length = [0.0]
    for a, b in zip(pts, pts[1:]):
        length.append(length[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    n, out, i = max(8, round(length[-1] / step)), [], 0
    for k in range(n):
        d = length[-1] * k / n
        while length[i + 1] < d:
            i += 1
        t = (d - length[i]) / ((length[i + 1] - length[i]) or 1)
        x, y = (pts[i][j] + (pts[i + 1][j] - pts[i][j]) * t for j in (0, 1))
        out.append((x + rnd.gauss(0, amp), y + rnd.gauss(0, amp)))
    return out


def _ink(glyphset, name: str, spread: float, push, squeeze: float = 1.0, grain: float = 0.0, seed: str = "") -> object:
    """Outline with ink spread, hand wobble and paper grain, as a TrueType glyph."""
    path = pathops.Path()
    rec = DecomposingRecordingPen(glyphset)
    glyphset[name].draw(rec)
    rec.replay(TransformPen(path.getPen(glyphSet=None), (FINE * squeeze, 0, 0, FINE, 0, 0)))
    path.simplify(fix_winding=True, keep_starting_points=False)
    edge = pathops.Path(path)
    edge.stroke(spread * 2 * FINE, pathops.LineCap.ROUND_CAP, pathops.LineJoin.ROUND_JOIN, 4)
    edge.convertConicsToQuads(0.5)
    path = pathops.op(path, edge, pathops.PathOp.UNION)
    path.convertConicsToQuads(0.5)
    out = TTGlyphPen(None)
    r = lambda p: tuple(round(v) for v in push(p[0] / FINE, p[1] / FINE))
    for contour in path.contours:
        if abs(contour.area) < 120 * FINE**2:  # specks left over from merging
            continue
        if grain:
            dots = _rough(contour, GRAIN * FINE, grain * FINE, seed + name)
            out.qCurveTo(*[r(p) for p in dots], None)
            out.closePath()
            continue
        for op, pts in contour.segments:
            getattr(out, op)(*[r(p) for p in pts])
    return out.glyph(dropImpliedOnCurves=True)


def _join_points(font: TTFont) -> dict[str, list[tuple[float, float]]]:
    out: dict[str, list] = {}
    for lk in font["GPOS"].table.LookupList.Lookup:
        for st in lk.SubTable:
            st = getattr(st, "ExtSubTable", st)
            if st.LookupType == 3:
                for g, rec in zip(st.Coverage.glyphs, st.EntryExitRecord):
                    for a in (rec.EntryAnchor, rec.ExitAnchor):
                        if a:
                            out.setdefault(g, []).append((a.XCoordinate, a.YCoordinate))
    return out


# --- teach every positioning rule about the extra drawings ------------------------------
def _extend(font: TTFont, alts: dict[str, list[str]]) -> None:
    gid = font.getReverseGlyphMap()

    def grow(cov, *parallel):
        """Add alternates to a coverage table, copying their records, kept in glyph order."""
        rows = list(zip(cov.glyphs, *parallel)) if parallel else [(g,) for g in cov.glyphs]
        extra = [(a, *(deepcopy(v) for v in row[1:])) for row in rows for a in alts.get(row[0], ())]
        rows = sorted(rows + extra, key=lambda r: gid[r[0]])
        cov.glyphs = [r[0] for r in rows]
        return [[r[i + 1] for r in rows] for i in range(len(parallel))]

    def classes(cd):
        if cd is not None:
            for g, c in list(cd.classDefs.items()):
                for a in alts.get(g, ()):
                    cd.classDefs[a] = c

    seen = set()

    def once(cov):
        if cov is not None and id(cov) not in seen:
            seen.add(id(cov))
            grow(cov)

    for lk in font["GPOS"].table.LookupList.Lookup:
        for st in lk.SubTable:
            st = getattr(st, "ExtSubTable", st)
            t, fmt = st.LookupType, getattr(st, "Format", 1)
            if t == 1 and fmt == 1:
                once(st.Coverage)
            elif t == 1:
                st.Value, = grow(st.Coverage, st.Value)
                st.ValueCount = len(st.Value)
            elif t == 2 and fmt == 1:
                for ps in st.PairSet:
                    recs = [r for r in ps.PairValueRecord]
                    for r in list(recs):
                        for a in alts.get(r.SecondGlyph, ()):
                            q = deepcopy(r)
                            q.SecondGlyph = a
                            recs.append(q)
                    ps.PairValueRecord = sorted(recs, key=lambda r: gid[r.SecondGlyph])
                    ps.PairValueCount = len(recs)
                st.PairSet, = grow(st.Coverage, st.PairSet)
                st.PairSetCount = len(st.PairSet)
            elif t == 2:
                once(st.Coverage), classes(st.ClassDef1), classes(st.ClassDef2)
            elif t == 3:
                st.EntryExitRecord, = grow(st.Coverage, st.EntryExitRecord)
                st.EntryExitCount = len(st.EntryExitRecord)
            elif t == 4:
                st.BaseArray.BaseRecord, = grow(st.BaseCoverage, st.BaseArray.BaseRecord)
                st.BaseArray.BaseCount = len(st.BaseArray.BaseRecord)
            elif t == 5:
                st.LigatureArray.LigatureAttach, = grow(st.LigatureCoverage, st.LigatureArray.LigatureAttach)
                st.LigatureArray.LigatureCount = len(st.LigatureArray.LigatureAttach)
            elif t in (7, 8) and fmt == 3:
                for part in ("Coverage", "BacktrackCoverage", "InputCoverage", "LookAheadCoverage"):
                    v = getattr(st, part, None) or []
                    for cov in v if isinstance(v, list) else [v]:
                        once(cov)
            elif t in (7, 8) and fmt == 2:
                once(st.Coverage)
                for part in ("ClassDef", "BacktrackClassDef", "InputClassDef", "LookAheadClassDef"):
                    classes(getattr(st, part, None))
            elif t in (7, 8):
                raise NotImplementedError("glyph-based contextual positioning")
    classes(font["GDEF"].table.GlyphClassDef)
    if getattr(font["GDEF"].table, "MarkGlyphSetsDef", None):
        for cov in font["GDEF"].table.MarkGlyphSetsDef.Coverage:
            once(cov)


def _calt(font: TTFont, alts: dict[str, list[str]]) -> None:
    """Deal the drawings out in turn: 0, 1, 2, 0, 1, 2... carrying on across spaces."""
    gsub, gid = font["GSUB"].table, font.getReverseGlyphMap()
    order = sorted(alts, key=gid.get)

    def cov(names):
        c = ot.Coverage()
        c.glyphs = sorted(names, key=gid.get)
        return c

    def lookup(kind, subtables, flag=0):
        lk = ot.Lookup()
        lk.LookupType, lk.LookupFlag, lk.SubTable, lk.SubTableCount = kind, flag, subtables, len(subtables)
        gsub.LookupList.Lookup.append(lk)
        gsub.LookupList.LookupCount = len(gsub.LookupList.Lookup)
        return gsub.LookupList.LookupCount - 1

    swaps = []
    for i in range(len(VARIANTS)):
        st = ot.SingleSubst()
        st.mapping = {g: alts[g][i] for g in order}
        swaps.append(lookup(1, [st]))
    drawn = [order, [alts[g][0] for g in order]]
    rules = []
    for i, swap in enumerate(swaps):
        for back in ([drawn[i]], [["space"], drawn[i]]):
            st = ot.ChainContextSubst()
            st.Format = 3
            st.BacktrackCoverage, st.InputCoverage, st.LookAheadCoverage = [cov(b) for b in back], [cov(order)], []
            st.BacktrackGlyphCount, st.InputGlyphCount, st.LookAheadGlyphCount = len(back), 1, 0
            rec = ot.SubstLookupRecord()
            rec.SequenceIndex, rec.LookupListIndex = 0, swap
            st.SubstLookupRecord, st.SubstCount = [rec], 1
            rules.append(st)
    main = lookup(6, rules, flag=8)  # ignore marks
    fr = ot.FeatureRecord()
    fr.FeatureTag, fr.Feature = "calt", ot.Feature()
    fr.Feature.FeatureParams, fr.Feature.LookupListIndex, fr.Feature.LookupCount = None, [main], 1
    gsub.FeatureList.FeatureRecord.append(fr)
    gsub.FeatureList.FeatureCount = len(gsub.FeatureList.FeatureRecord)
    for sr in gsub.ScriptList.ScriptRecord:
        for ls in [sr.Script.DefaultLangSys, *[l.LangSys for l in sr.Script.LangSysRecord]]:
            if ls is not None:
                ls.FeatureIndex = [*ls.FeatureIndex, gsub.FeatureList.FeatureCount - 1]
                ls.FeatureCount = len(ls.FeatureIndex)


def _squeeze(font: TTFont, k: float, keep: set[str]) -> None:
    """Narrow every advance and anchor, the way a katib fits the column. Latin keeps its width."""
    for n, (w, b) in font["hmtx"].metrics.items():
        if n not in keep:
            font["hmtx"][n] = (round(w * k), b)
    seen = set()

    def walk(o):
        if id(o) in seen or o is None or isinstance(o, (int, str, float)):
            return
        seen.add(id(o))
        if isinstance(o, (list, tuple)):
            for x in o:
                walk(x)
            return
        for f in ("XCoordinate", "XPlacement", "XAdvance"):
            if hasattr(o, f) and isinstance(getattr(o, f), int):
                setattr(o, f, round(getattr(o, f) * k))
        for x in getattr(o, "__dict__", {}).values():
            walk(x)

    font["GPOS"].table.ensureDecompiled(recurse=True)
    for lk in font["GPOS"].table.LookupList.Lookup:
        for st in lk.SubTable:
            walk(getattr(st, "ExtSubTable", st))


def make(font: TTFont, spread: float, wobble: float, squeeze: float = 1.0, grain: float = 0.0) -> TTFont:
    """Turn a static App font into Kitabat, in place."""
    glyphset, glyf, hmtx = font.getGlyphSet(), font["glyf"], font["hmtx"]
    kinds = font["GDEF"].table.GlyphClassDef.classDefs
    joins, names = _join_points(font), list(font.getGlyphOrder())
    latin = {n for n in names if n.startswith("inter.")} | {font.getBestCmap().get(c) for c in range(0x21, 0x7F)}
    solid = [n for n in names if glyf[n].numberOfContours != 0]
    letters = [n for n in solid if kinds.get(n) != 3 and n not in latin and n != ".notdef"]
    if squeeze != 1:
        joins = {n: [(x * squeeze, y) for x, y in v] for n, v in joins.items()}
        _squeeze(font, squeeze, latin)
    drawn = {n: _ink(glyphset, n, spread * (.6 if n in latin else 1),
                     _field(n, wobble * (.35 if n in latin else .6 if kinds.get(n) == 3 else 1), WAVE, joins.get(n, [])),
                     1 if n in latin else squeeze, grain * (.6 if n in latin else 1), "0")
             for n in solid}
    alts = {n: [f"{n}.{v}" for v in VARIANTS] for n in letters}
    for n in letters:
        for a in alts[n]:
            drawn[a] = _ink(glyphset, n, spread, _field(a, wobble * 1.25, WAVE, joins.get(n, [])), squeeze, grain, a)
    font.setGlyphOrder(names + [a for v in alts.values() for a in v])
    for n, g in drawn.items():
        glyf[n] = g
        g.recalcBounds(glyf)
        hmtx[n] = (hmtx[n.rsplit(".", 1)[0] if n.endswith(VARIANTS) else n][0], getattr(g, "xMin", 0))
    font["maxp"].numGlyphs = len(font.getGlyphOrder())
    _extend(font, alts)
    _calt(font, alts)
    return font
