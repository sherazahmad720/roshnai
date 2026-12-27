"""Rounded corners and diamond nuqtas for Roshnai Jadeed.

Works on all masters together: which corners to round is decided once, from the Regular
master, so every master gets the same points and the weight axis keeps working.
"""

from __future__ import annotations

import math

from ufoLib2 import Font

DOTS = {"dotabove-ar", "threedotsdownabove-ar", "threedotsdownbelow-ar", "threedotsdowncenter-ar", "threedotsupabove-ar",
        "threedotsupbelow-ar", "twodotshorizontalabove-ar", "twodotshorizontalbelow-ar", "twodotsverticalabove-ar",
        "twodotsverticalbelow-ar"}
ZEROS = {"zero-persian"}  # the Urdu zero is a nuqta too
MIN_TURN = math.radians(48)  # gentler bends are part of the drawing, not corners
JOIN_TOP = 170  # corners below this, near a joining edge, belong to the connecting stroke (Regular master)


def _segments(contour) -> list[tuple[str, list[tuple[float, float]]]]:
    """[(kind, points)] where points = start, controls..., end."""
    pts = contour.points
    on = [i for i, p in enumerate(pts) if p.type is not None]
    if len(on) < 2:
        return []
    out = []
    for a, b in zip(on, on[1:] + [on[0] + len(pts)]):
        run = [pts[i % len(pts)] for i in range(a, b + 1)]
        xy = [(p.x, p.y) for p in run]
        if run[-1].type == "qcurve" and len(xy) > 3:  # make implied points explicit
            q = xy[0]
            for i in range(1, len(xy) - 1):
                end = xy[-1] if i == len(xy) - 2 else ((xy[i][0] + xy[i + 1][0]) / 2, (xy[i][1] + xy[i + 1][1]) / 2)
                out.append(("qcurve", [q, xy[i], end]))
                q = end
        else:
            out.append((run[-1].type if len(xy) > 2 else "line", xy))
    return out


def _dir(points, end: bool) -> float:
    seq = points[::-1] if end else points
    for p in seq[1:]:
        if math.dist(p, seq[0]) > .01:
            a = math.atan2(p[1] - seq[0][1], p[0] - seq[0][0])
            return a + math.pi if end else a
    return 0.0


def _length(points) -> float:
    return sum(math.dist(a, b) for a, b in zip(points, points[1:]))


def _split(points, t):
    """de Casteljau: -> (first part, second part)"""
    left, right, cur = [points[0]], [points[-1]], points
    while len(cur) > 1:
        cur = [((1 - t) * a[0] + t * b[0], (1 - t) * a[1] + t * b[1]) for a, b in zip(cur, cur[1:])]
        left.append(cur[0]), right.append(cur[-1])
    return left, right[::-1]


def _hosts(ufo: Font) -> set[str]:
    """Letters that other glyphs extend with a connecting stroke on their right."""
    return {c.baseGlyph for g in ufo if any(k.baseGlyph == "connection_r" for k in g.components)
            for c in g.components if not c.baseGlyph.startswith("connection")}


def soften(ufos: list[Font], names: list[str], radii: list[float], reference: int) -> None:
    """Round every visible outer corner. Corners buried in a join or an overlap stay square,
    because rounding those would leave a nick in the letter."""
    hosts = _hosts(ufos[reference])
    for name in names:
        glyphs = [u[name] for u in ufos]
        for ci in range(len(glyphs[0])):
            segs = [_segments(g[ci]) for g in glyphs]
            n = len(segs[0])
            if not n or any(len(s) != n or [k for k, _ in s] != [k for k, _ in segs[0]] for s in segs):
                continue
            joins_left, joins_right = (any(k in name for k in ks) for ks in ((".init", ".medi"), (".fina", ".medi")))
            ref, width = segs[reference], glyphs[reference].width
            corners = set()
            others = [(p.x, p.y) for k, c in enumerate(glyphs[reference]) if k != ci for p in c if p.type]
            bar = n == 4 and all(k == "line" for k, _ in ref)  # a hidden extension piece
            reach = 175 if bar or name in hosts else 75
            hand = -1 if name.startswith("inter.") else 1  # TrueType outlines run clockwise
            for i in range(n):
                turn = (_dir(ref[i][1], False) - _dir(ref[i - 1][1], True) + math.pi) % (2 * math.pi) - math.pi
                x, y = ref[i][1][0]
                # ink that runs into the next letter must keep its square end
                at_join = y < JOIN_TOP and ((joins_left and x < 75) or ((joins_right or name in hosts) and x > width - reach))
                buried = any(math.dist((x, y), q) < 5 for q in others)
                if turn * hand > MIN_TURN and not at_join and not buried and min(_length(ref[i][1]), _length(ref[i - 1][1])) > 12:
                    corners.add(i)
            if not corners:
                continue
            for g, s, radius in zip(glyphs, segs, radii):
                cut = {i: min(radius, .46 * _length(s[i][1]), .46 * _length(s[i - 1][1])) for i in corners}
                trimmed = []
                for i, (kind, p) in enumerate(s):
                    size = _length(p) or 1
                    j = (i + 1) % n
                    a, b = cut.get(i, 0) / size, 1 - cut.get(j, 0) / size
                    if j in cut:
                        p = _split(p, b)[0]
                    if i in cut:
                        p = _split(p, a / b)[1]
                    trimmed.append((kind, p))
                pen_points = []
                for i, (kind, p) in enumerate(trimmed):
                    if i in cut:
                        v, q = s[i][1][0], trimmed[i - 1][1][-1]
                        if any(k == "curve" for k, _ in s):  # match the curve type already in this contour
                            pen_points += [(q[0] + (v[0] - q[0]) * .6, q[1] + (v[1] - q[1]) * .6, None),
                                           (p[0][0] + (v[0] - p[0][0]) * .6, p[0][1] + (v[1] - p[0][1]) * .6, None), (*p[0], "curve")]
                        else:
                            pen_points += [(*v, None), (*p[0], "qcurve")]
                    pen_points += [(x, y, None) for x, y in p[1:-1]] + [(*p[-1], kind)]
                contour = g[ci]
                kept = contour.points[0]
                contour.points[:] = [type(kept)(x, y, t, smooth=False) for x, y, t in pen_points]


def diamonds(ufos: list[Font], grow: float = 1.24) -> None:
    """Turn round dots into nuqtas: the square a reed pen leaves when it is pressed down."""
    for u in ufos:
        for name in DOTS | ZEROS:
            g = u[name]
            for c in g:
                xs, ys = [p.x for p in c], [p.y for p in c]
                cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
                r, first = (max(xs) - min(xs)) / 2 * grow, c.points[0]
                quad = [(r, r * .10), (r * .06, r), (-r, -r * .10), (-r * .06, -r)]
                pts = []
                for i, (x, y) in enumerate(quad):  # slightly rounded tips
                    (ax, ay), (bx, by) = quad[i - 1], quad[(i + 1) % 4]
                    k = .16
                    p, q = (x + (ax - x) * k, y + (ay - y) * k), (x + (bx - x) * k, y + (by - y) * k)
                    pts += [(p, "line"), ((p[0] + (x - p[0]) * .6, p[1] + (y - p[1]) * .6), None),
                            ((q[0] + (x - q[0]) * .6, q[1] + (y - q[1]) * .6), None), (q, "curve")]
                c.points[:] = [type(first)(cx + x, cy + y, t, smooth=False) for (x, y), t in pts]
