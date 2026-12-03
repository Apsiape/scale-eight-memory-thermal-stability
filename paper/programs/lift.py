"""Lift the vector figures to three-dimensional lattice rectangles.

In each panel the unit triad (three black arrows labelled x, y, z) gives the linear projection and the black
dot gives the origin.  Every filled quadrilateral is lifted to the axis-aligned lattice rectangles whose four
corners project onto its four vertices; all integer solutions in a window are enumerated, so uniqueness of a
lift is decided, not assumed.  Standard library only."""
import itertools
import math

from pdfpaths import figure_ops

HUES = {
    (0.984, 0.431, 0.251): 'salmon', (1.0, 0.0, 0.831): 'magenta', (0.706, 0.278, 0.396): 'dark',
    (0.98, 0.616, 0.0): 'orange', (0.58, 0.4, 0.208): 'brown',
}


def rk(c):
    return tuple(round(v, 3) for v in c)


def close(p, q, tol=0.05):
    return abs(p[0] - q[0]) < tol and abs(p[1] - q[1]) < tol


def panels(ops):
    clips = {}
    for o in ops:
        c = o.get('clip')
        if c is None:
            continue
        clips.setdefault(tuple(round(v, 1) for v in c), []).append(o)
    return clips


def triad(pops, alltext):
    segs = []
    for o in pops:
        if o['op'] == 'S' and rk(o['stroke']) == (0.0, 0.0, 0.0) and abs(o['w'] - 2.0) < 1e-6:
            for sub in o['paths']:
                if len(sub) == 2:
                    segs.append((sub[0], sub[1]))
    pts = []
    for a, b in segs:
        for p in (a, b):
            if not any(close(p, q) for q in pts):
                pts.append(p)
    deg = [sum(1 for a, b in segs if close(a, p) or close(b, p)) for p in pts]
    hi = [p for p, d in zip(pts, deg) if d >= 3]
    base = None
    tips = None
    for p in hi:
        nb = [q for q in hi if q is not p and any((close(a, p) and close(b, q)) or (close(b, p) and close(a, q))
                                                  for a, b in segs)]
        if len(nb) == 3:
            base, tips = p, nb
    if base is None:
        raise RuntimeError('no triad')
    labels = [o for o in alltext if o['s'] in ('x', 'y', 'z') and
              math.hypot(o['pos'][0] - base[0], o['pos'][1] - base[1]) < 120]
    if len(labels) != 3:
        raise RuntimeError('labels %r' % [l['s'] for l in labels])
    axes = {}
    for t in tips:
        lab = min(labels, key=lambda l: math.hypot(l['pos'][0] - t[0], l['pos'][1] - t[1]))
        axes[lab['s']] = (t[0] - base[0], t[1] - base[1])
    if len(axes) != 3:
        raise RuntimeError('ambiguous triad labels')
    return base, (axes['x'], axes['y'], axes['z'])


def origin(pops):
    dots = [o for o in pops if o['op'] in ('B', 'f', 'b') and rk(o['fill']) == (0.0, 0.0, 0.0)]
    if len(dots) != 1:
        raise RuntimeError('dots %d' % len(dots))
    pts = [p for sub in dots[0]['paths'] for p in sub]
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    return ((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2)


def lift_point(P, O, A, R=40, den=1, tol=0.06):
    """All points of (Z/den)^3 with coordinates at most R in absolute value projecting within tol of P."""
    dx, dy = P[0] - O[0], P[1] - O[1]
    unit = min(math.hypot(*A[0]), math.hypot(*A[1]), math.hypot(*A[2]))
    sols = []
    best = None
    for i, j, k in ((0, 1, 2), (0, 2, 1), (1, 2, 0)):
        det = A[i][0] * A[j][1] - A[i][1] * A[j][0]
        if best is None or abs(det) > abs(best[3]):
            best = (i, j, k, det)
    i, j, k, det = best
    for t in range(-R * den, R * den + 1):
        tv = t / den
        rx = dx - A[k][0] * tv
        ry = dy - A[k][1] * tv
        u = (rx * A[j][1] - ry * A[j][0]) / det
        v = (A[i][0] * ry - A[i][1] * rx) / det
        ui = round(u * den) / den
        vi = round(v * den) / den
        X = [0, 0, 0]
        X[i] = ui
        X[j] = vi
        X[k] = tv
        qx = O[0] + sum(X[m] * A[m][0] for m in range(3))
        qy = O[1] + sum(X[m] * A[m][1] for m in range(3))
        if math.hypot(qx - P[0], qy - P[1]) < tol * unit and abs(ui) <= R and abs(vi) <= R:
            sols.append(tuple(X))
    return sols


def lift_face(poly, O, A):
    corners = []
    for p in poly:
        if not any(close(p, q, 0.02) for q in corners):
            corners.append(p)
    cand = [lift_point(p, O, A) for p in corners]
    good = []
    for combo in itertools.product(*cand):
        for ax in range(3):
            if len({c[ax] for c in combo}) == 1:
                good.append((ax, combo))
    rect = []
    for ax, combo in good:
        n = len(combo)
        if all(sum(1 for q in range(3) if combo[m][q] != combo[(m + 1) % n][q]) == 1 for m in range(n)):
            rect.append((ax, combo))
    return corners, cand, rect


_LIFTED = {}


def lift_figure(name):
    """Per panel: clipping rectangle, origin, axes and the lifted filled faces (hue, lifts)."""
    if name in _LIFTED:
        return _LIFTED[name]
    ops = figure_ops(name)
    out = []
    for key, pops in panels(ops).items():
        fills = [o for o in pops if o['op'] == 'f' and rk(o['fill']) in HUES]
        if not fills:
            continue
        try:
            base, A = triad(pops, [o for o in ops if o['op'] == 'text'])
            O = origin(pops)
        except RuntimeError as e:
            out.append({'clip': key, 'error': str(e), 'nfills': len(fills)})
            continue
        faces = []
        for o in fills:
            for sub in o['paths']:
                corners, cand, rect = lift_face(sub, O, A)
                uniq = sorted(set((ax, tuple(sorted(set(c)))) for ax, c in rect))
                faces.append({'hue': HUES[rk(o['fill'])], 'corners2d': corners, 'lifts': uniq,
                              'ncand': [len(c) for c in cand]})
        out.append({'clip': key, 'origin': O, 'axes': A, 'faces': faces})
    _LIFTED[name] = out
    return out


def rect_of(lift):
    ax, cs = lift
    lo = [min(c[q] for c in cs) for q in range(3)]
    hi = [max(c[q] for c in cs) for q in range(3)]
    return ax, lo, hi
