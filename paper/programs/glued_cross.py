"""Fig. 27 (doubling of a glued cross): the front sheet is one plane, the copy sheet is the parallel plane at
distance one, and the band material is exactly the four-arm extrusion: four unit-width strips, two in each of
two perpendicular weld planes, each spanning the gap between the sheets and all incident to one transverse unit
edge.  One planted fault (a band square removed).  Standard library only."""
import charts as E
from lift import lift_figure, rect_of


def rectangles(mutate=False):
    res = [p for p in lift_figure('quantum_doubling_glued_cross.pdf') if 'faces' in p]
    best = None
    for p in res:
        rects = []
        for f in p['faces']:
            E.need(len(f['lifts']) == 1, 'Fig 27: unresolved filled face')
            if len(f['lifts']) == 1:
                ax, lo, hi = rect_of(f['lifts'][0])
                rects.append((f['hue'], ax, tuple(int(v) for v in lo), tuple(int(v) for v in hi)))
        hues = {r[0] for r in rects}
        if 'magenta' in hues and ('orange' in hues or 'brown' in hues):
            if best is None or len(rects) > len(best):
                best = rects
    E.need(best is not None, 'no panel with sheets and bands')
    if mutate:
        best = [r for r in best if r[0] != 'magenta'] + [r for r in best if r[0] == 'magenta'][1:]
    return best


def measure(best):
    sheets = {h: {(ax, lo[ax]) for hh, ax, lo, hi in best if hh == h} for h in ('orange', 'brown')}
    E.need(len(sheets['orange']) == 1 and len(sheets['brown']) == 1, 'sheets not single planes: %r' % sheets)
    (na, ca), = sheets['orange']
    (nb, cb), = sheets['brown']
    E.need(na == nb and abs(cb - ca) == 1, 'copy plane not the parallel plane displaced by one')
    lo_n = min(ca, cb)
    band = [r for r in best if r[0] == 'magenta']
    sq = E.unit_squares(band)
    E.need(all(len(v) == 1 for v in sq.values()), 'band square used twice')
    planes = set()
    for k in sq:
        p, o = E.sq_corner(k)
        E.need(k[0] != na, 'band square parallel to the sheets')
        E.need(na in o and p[na] == lo_n, 'band square does not span the gap: %r' % (k,))
        planes.add((k[0], k[1]))
    E.need(len(planes) == 2 and len({a for a, _ in planes}) == 2, 'bands not in two perpendicular weld planes: %r' % planes)
    (a1, c1), (a2, c2) = sorted(planes)
    edge_pt = [0, 0, 0]
    edge_pt[a1] = c1
    edge_pt[a2] = c2
    edge_pt[na] = lo_n
    tab = E.edge_table(sq)
    inc = tab.get((na, tuple(edge_pt)), [])
    E.need(len(inc) == 4, 'transverse edge has %d band squares, expected 4' % len(inc))
    arms = {}
    for k in sq:
        p, o = E.sq_corner(k)
        t = [q for q in o if q != na][0]
        side = 1 if p[t] >= edge_pt[t] else -1
        arms.setdefault((k[0], t, side), []).append(k)
    E.need(len(arms) == 4, 'expected four arms, found %d' % len(arms))
    for key, ks in arms.items():
        a, t, side = key
        idx = sorted(E.sq_corner(k)[0][t] for k in ks)
        E.need(idx == list(range(idx[0], idx[0] + len(idx))), 'arm %r not a contiguous strip' % (key,))
    return na, ca, nb, cb, len(sq), sorted(len(v) for v in arms.values())


def baseline():
    best = rectangles()
    for r in sorted(best):
        E.say('    ', r)
    na, ca, nb, cb, n, arms = measure(best)
    E.say('PASS Fig 27: front plane %s=%d, copy plane %s=%d; %d band unit squares in two perpendicular weld planes,'
          ' each spanning the gap; four straight arms of lengths %s meeting at one transverse unit edge'
          % ('xyz'[na], ca, 'xyz'[nb], cb, n, arms))
    E.say('glued_cross.py: ALL TESTS PASS')


def faults():
    try:
        measure(rectangles(mutate=True))
        E.say('fault 23 NOT REJECTED: one band square of Fig 27 removed')
        return 0, 1
    except E.Reject as e:
        E.say('fault 23 REJECTED one band square of Fig 27 removed -- %s' % e)
        E.say('glued_cross.py: 1/1 planted faults rejected')
        return 1, 1
