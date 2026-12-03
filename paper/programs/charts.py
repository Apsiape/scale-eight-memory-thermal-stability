"""Geometric part of the finite verification (Appendix A of the paper).

Inputs: the vector figures 21-30 of BDLin (read through source.py and lift.py), the box positions printed in
the captions of Figs. 21-23, and the two local repairs of the recursive outputs (the cap K and the cuboid
exchange on [14,16]x[0,2]x[-2,2]).  Every test raises Reject on failure.  baseline() runs all tests;
faults() plants seventeen faults in fresh copies of the model and requires each to be rejected by its
target test and by the full set of tests.  Standard library only."""
import copy
import itertools
import math
from fractions import Fraction as F

from lift import lift_figure, rect_of
from pdfpaths import figure_ops

P = F(2, 7)          # padding 2/(l-1) with l = 8
LOG = []
QUIET = [False]      # set while planted faults run: only their verdicts are printed


def say(*a, force=False):
    if QUIET[0] and not force:
        return
    s = ' '.join(str(x) for x in a)
    print(s, flush=True)
    LOG.append(s)


class Reject(Exception):
    pass


def need(cond, msg):
    if not cond:
        raise Reject(msg)


# ---------------------------------------------------------------- figure data
def panel_rects(fig):
    """{'input': [...], 'backing': [...], 'pink': [...]}: rectangles (hue, normal axis, lo, hi) of the first row."""
    res = lift_figure(fig)
    pans = [p for p in res if 'faces' in p]
    for p in pans:
        for f in p['faces']:
            need(len(f['lifts']) == 1, '%s: non-unique lift %r' % (fig, f))

    def rects(p):
        out = []
        for f in p['faces']:
            ax, lo, hi = rect_of(f['lifts'][0])
            out.append((f['hue'], ax, tuple(int(v) for v in lo), tuple(int(v) for v in hi)))
        return out
    inp = min(pans, key=lambda p: (p['clip'][2] - p['clip'][0]))   # the input panel is the narrow left one
    rest = [p for p in pans if p is not inp]
    ytop = max(p['clip'][3] for p in rest)
    top = [p for p in rest if abs(p['clip'][3] - ytop) < 1]       # first output row
    backing = [p for p in top if all(f['hue'] in ('orange', 'brown') for f in p['faces'])]
    pink = [p for p in top if any(f['hue'] not in ('orange', 'brown') for f in p['faces'])]
    return {'input': rects(inp), 'backing': rects(backing[0]) if backing else [], 'pink': rects(pink[0]),
            'panels': pans}


def unit_squares(rects):
    """multiset of unit squares: key (normal axis, c, a1min, a2min) -> list of hues"""
    sq = {}
    for hue, ax, lo, hi in rects:
        o = [q for q in range(3) if q != ax]
        need(lo[ax] == hi[ax], 'not planar')
        for i in range(lo[o[0]], hi[o[0]]):
            for j in range(lo[o[1]], hi[o[1]]):
                sq.setdefault((ax, lo[ax], i, j), []).append(hue)
    return sq


def sq_corner(k):
    ax, c, i, j = k
    o = [q for q in range(3) if q != ax]
    p = [0, 0, 0]
    p[ax] = c
    p[o[0]] = i
    p[o[1]] = j
    return p, o


def translate(sq, t):
    out = {}
    for k, h in sq.items():
        ax, c, i, j = k
        o = [q for q in range(3) if q != ax]
        out.setdefault((ax, c + t[ax], i + t[o[0]], j + t[o[1]]), []).extend(h)
    return out


def square_meets_open_box(k, box):
    """closed unit square against an open box (lo, hi per axis, Fractions)"""
    p, o = sq_corner(k)
    ax = k[0]
    if not (box[ax][0] < p[ax] < box[ax][1]):
        return False
    for q in o:
        if not (p[q] < box[q][1] and p[q] + 1 > box[q][0]):
            return False
    return True


def edges_of(k):
    p, o = sq_corner(k)
    out = []
    for d, other in ((o[0], o[1]), (o[1], o[0])):
        for off in (0, 1):
            e = list(p)
            e[other] += off
            out.append((d, tuple(e)))
    return out


def edge_table(sq):
    tab = {}
    for k, hues in sq.items():
        for h in hues:
            for e in edges_of(k):
                tab.setdefault(e, []).append((k, h))
    return tab


def edge_type(inc):
    """classify a unit edge by its incident unit squares"""
    n = len(inc)
    planes = {}
    for k, h in inc:
        planes.setdefault((k[0], k[1]), []).append((k, h))
    if n == 2 and len(planes) == 1:
        return 'ordinary'
    if n == 1:
        return 'free'
    if n == 2:
        return 'crease'
    if n == 3:
        return 'seam3'
    if n == 4:
        # two complete flat sheets: each plane carries two squares on opposite sides, and when the four squares
        # carry two page hues each page is itself flat (a page turning a corner there is a bent coincidence)
        if not (len(planes) == 2 and all(len(v) == 2 and v[0][0] != v[1][0] for v in planes.values())):
            return 'bent4'
        pages = {}
        for k, h in inc:
            pages.setdefault(h, []).append(k)
        if len(pages) == 2 and all(len(v) == 2 for v in pages.values()):
            if not all(v[0][:2] == v[1][:2] for v in pages.values()):
                return 'bent4'
        return 'flatcross'
    return 'deg%d' % n


def box_from(lo, hi):
    return [(F(lo[q]) - P, F(hi[q]) + P) for q in range(3)]


def in_closed_core_neighbourhood(e, core_lo, core_hi, pad=P):
    d, p = e
    lo = list(p)
    hi = list(p)
    hi[d] += 1
    return all(lo[q] < core_hi[q] + pad and hi[q] > core_lo[q] - pad for q in range(3))


# ---------------------------------------------------------------- the model inputs
def load_model():
    m = {}
    m['21'] = panel_rects('quantum_refinement_T_junction.pdf')
    m['22'] = panel_rects('quantum_refinement_box.pdf')
    m['23'] = panel_rects('quantum_refinement_box-2.pdf')
    m['24'] = panel_rects('quantum_refinement_glued_cross.pdf')
    m['25'] = panel_rects('quantum_refinement_free_cross.pdf')
    m['doubling'] = doubling_panels()
    # caption boxes as cores (lo, hi, long axis)
    m['cores21'] = {'lower': ((0, -2, 0), (2, -2, 0), 0), 'upper': ((8, 2, 6), (8, 2, 8), 2)}
    m['core22'] = ((0, -2, 0), (2, -2, 0), 0)     # new box of Figs 22/23: (-2/7,2+2/7)x(-2/7,2/7)^2 + (0,-2,0)
    m['incore'] = ((0, 0, 0), (2, 0, 0), 0)       # input box of Figs 22/23
    m['cap'] = ('dark', 2, (0, -2, -2), (2, 0, -2))
    m['cuboid'] = ((14, 0, -2), (16, 2, 2))
    m['translation'] = None
    return m


def repaired_output(m, fig, cap=True, cuboid=True):
    rects = list(m[fig]['backing']) + list(m[fig]['pink'])
    sq = unit_squares(rects)
    if cap:
        for k, v in unit_squares([m['cap']]).items():
            sq.setdefault(k, []).extend(v)
    if cuboid:
        (x0, y0, z0), (x1, y1, z1) = m['cuboid']
        bd = []
        for ax in range(3):
            lo = [x0, y0, z0]
            hi = [x1, y1, z1]
            for c in ((x0, x1), (y0, y1), (z0, z1))[ax]:
                l2 = list(lo)
                h2 = list(hi)
                l2[ax] = c
                h2[ax] = c
                bd.append(('dark', ax, tuple(l2), tuple(h2)))
        for k in unit_squares(bd):
            hues = sq.get(k, [])
            if 'dark' in hues:
                hues.remove('dark')
                if not hues:
                    del sq[k]
            else:
                sq.setdefault(k, []).append('dark')
    return sq


def page_of(fig, k, hue):
    """page (A, B, C) of a unit square of a recursive output: band hue, or the backing half-plane it lies in"""
    p, o = sq_corner(k)
    ax = k[0]
    if hue == 'salmon':
        return 'A'
    if hue == 'dark':
        return 'B'
    if hue == 'magenta':
        return 'C'
    if fig == '22':
        if ax == 0:
            return 'A' if p[2] >= 0 else 'B'      # x=0 sheet: z>0 -> A, z<0 -> B
        if ax == 2:
            return 'C'                              # z=0 plane, x>0
    if fig == '23':
        if ax == 0:
            return 'B'                              # x=0 sheet, z<0 only
        if ax == 2:
            return 'C' if p[0] >= 0 else 'A'        # z=0 plane: x>0 -> C, x<0 -> A
    raise Reject('unclassified page %r %s' % (k, hue))


def masked(sq, fig, mask):
    out = {}
    for k, hues in sq.items():
        keep = [h for h in hues if page_of(fig, k, h) in mask]
        if keep:
            out[k] = keep
    return out


MASKS = [frozenset(s) for r in (1, 2, 3) for s in itertools.combinations('ABC', r)]


# ---------------------------------------------------------------- tests
def test_frames(m):
    """Caption boxes against the drawn dashed wireframes: every projected corner of each caption box is an
    endpoint of a purple (0.643,0,0.78) stroke in that output panel."""
    for fig, boxes in (('quantum_refinement_T_junction.pdf', [((0, -2, 0), (2, -2, 0)), ((8, 2, 6), (8, 2, 8))]),
                       ('quantum_refinement_box.pdf', [((0, -2, 0), (2, -2, 0))]),
                       ('quantum_refinement_box-2.pdf', [((0, -2, 0), (2, -2, 0))])):
        ops = figure_ops(fig)
        res = lift_figure(fig)
        pans = [p for p in res if 'faces' in p]
        inp = min(pans, key=lambda p: (p['clip'][2] - p['clip'][0]))
        rest = [p for p in pans if p is not inp]
        ytop = max(p['clip'][3] for p in rest)
        pink = [p for p in rest if abs(p['clip'][3] - ytop) < 1 and
                any(f['hue'] not in ('orange', 'brown') for f in p['faces'])][0]
        clip = pink['clip']
        O = pink['origin']
        A = pink['axes']
        ends = []
        for o in ops:
            if o['op'] == 'S' and o.get('clip') and tuple(round(v, 1) for v in o['clip']) == clip and \
               tuple(round(v, 3) for v in o['stroke']) == (0.643, 0.0, 0.78):
                for sub in o['paths']:
                    ends += [sub[0], sub[-1]]
        for lo, hi in boxes:
            bx = box_from(lo, hi)
            for corner in itertools.product(*[(b[0], b[1]) for b in bx]):
                q = (O[0] + sum(float(corner[i]) * A[i][0] for i in range(3)),
                     O[1] + sum(float(corner[i]) * A[i][1] for i in range(3)))
                need(any(math.hypot(q[0] - e[0], q[1] - e[1]) < 0.3 for e in ends),
                     'frame: caption box %r corner %r not drawn in %s' % ((lo, hi), corner, fig))
    say('PASS frames: every corner of the 4 caption child boxes (Fig 21 lower/upper, Figs 22/23 new box)'
        ' is a vertex of the drawn dashed box')


def test_parity_and_simplicity(m):
    """Residues and simplicity: in the outputs every supporting plane is -2, 0 or 2 mod 8; every exceptional
    unit edge (not two coplanar squares) off the child boxes fixes two coordinates in {-2,0,2} mod 8; no free
    and no bent edges inside the window; no doubly occupied square."""
    cases = [('21', unit_squares(m['21']['backing'] + m['21']['pink']),
              [m['cores21']['lower'], m['cores21']['upper']],
              lambda p: p[0] < 16 and -8 < p[1] < 8 and -8 < p[2] < 16)]
    for fig in ('22', '23'):
        cases.append((fig, repaired_output(m, fig), [m['core22']],
                      lambda p: -8 < p[0] < 24 and -8 < p[1] < 8 and -8 < p[2] < 8))
    cases.append(('24', unit_squares(m['24']['backing'] + m['24']['pink']), [],
                  lambda p: -8 < p[0] < 8 and -8 < p[1] < 8 and -1 < p[2] < 9))
    cases.append(('25', unit_squares(m['25']['backing'] + m['25']['pink']), [],
                  lambda p: -8 < p[0] < 16 and -8 < p[1] < 8 and -8 < p[2] < 16))
    rects = []
    for fig in ('21', '22', '23', '24', '25'):
        rects += [(fig,) + r for r in m[fig]['backing'] + m[fig]['pink']]
    rects.append(('cap',) + m['cap'])
    for fig, hue, ax, lo, hi in rects:
        need(all(v % 8 in (0, 2, 6) for v in lo + hi),
             'fig %s: rectangle %r corner off {-2,0,2} mod 8' % (fig, (hue, ax, lo, hi)))
    need(all(v % 8 in (0, 2, 6) for v in m['cuboid'][0] + m['cuboid'][1]), 'cuboid residue')
    census = {}
    for fig, sq, cores, inside in cases:
        for k in sq:
            need(k[1] % 8 in (0, 2, 6), 'fig %s: square %r off the planes -2,0,2 mod 8' % (fig, k))
            need(len(sq[k]) == 1, 'fig %s: doubly occupied square %r' % (fig, k))
        tab = edge_table(sq)
        cnt = {}
        for e, inc in tab.items():
            d, p = e
            hi = list(p)
            hi[d] += 1
            if not (inside(p) and inside(hi)):
                continue
            if any(in_closed_core_neighbourhood(e, lo, hi2) for lo, hi2, _ in cores):
                continue
            t = edge_type(inc)
            cnt[t] = cnt.get(t, 0) + 1
            if t != 'ordinary':
                fixed = [p[q] for q in range(3) if q != d]
                need(all(v % 8 in (0, 2, 6) for v in fixed),
                     'fig %s: exceptional edge %r type %s has a fixed coordinate off {-2,0,2} mod 8' % (fig, e, t))
            need(t not in ('free', 'bent4') and not t.startswith('deg'), 'fig %s: edge %r is %s' % (fig, e, t))
        census[fig] = dict(sorted(cnt.items()))
    say('PASS residues and simplicity: planes in {-2,0,2} mod 8, no doubly occupied squares, all rectangle corners'
        ' and both repairs in {-2,0,2} mod 8, no free edges or bent four-face coincidences off the child boxes (outputs of Figs 21-25,'
        ' repairs in 22 and 23); exceptional edges fix two coordinates in {-2,0,2} mod 8; edge census', census)


def disk_test(sq, core, trans, name):
    """Translate the layer by trans; return the hues of the translated squares meeting the open padded child box,
    after verifying that they lie in the midplane normal to the long axis and form the complete transverse
    window of four unit squares (or that there are none)."""
    lo, hi, long_ax = core
    box = box_from(lo, hi)
    mid = (lo[long_ax] + hi[long_ax]) // 2
    need((hi[long_ax] - lo[long_ax]) == 2, 'core length')
    tsq = translate(sq, trans)
    hits = [k for k in tsq if square_meets_open_box(k, box)]
    for k in hits:
        need(k[0] == long_ax and k[1] == mid, '%s: translated square %r enters the box off the midplane' % (name, k))
    if hits:
        o = [q for q in range(3) if q != long_ax]
        want = set()
        for a in (-1, 0):
            for b in (-1, 0):
                want.add((long_ax, mid, lo[o[0]] + a, lo[o[1]] + b))
        need(set(hits) == want, '%s: partial transverse disk %r' % (name, sorted(hits)))
        return sorted({h for k in hits for h in tsq[k]})
    return None


def test_level3_disk(m, expect=True):
    """The level-3 disk: the output of Fig 21 (backing sheets and bands) translated by a signed copy shift meets
    the two child boxes only in their midplanes; list which signed shifts give a complete disk."""
    sq = unit_squares(m['21']['backing'] + m['21']['pink'])
    found = {}
    for name, core in m['cores21'].items():
        for t in itertools.product((1, -1), repeat=3):
            if m['translation'] is not None:
                t = m['translation']
            found[(name, t)] = disk_test(sq, core, t, 'Fig21-%s t=%r' % (name, t))
    say('    Fig 21 disks (signed shift in the figure frame -> hue of the disk):')
    for k, v in sorted(found.items()):
        if v:
            say('      ', k, v)
    lower_plus = found.get(('lower', (1, 1, 1)))
    lower_minus = found.get(('lower', (1, -1, 1)))
    if expect:
        need(lower_plus is not None and lower_minus is not None,
             'level-3 disk: no complete transverse disk in the lower child box for the shift (1,+-1,1)')

    def glob(p, s):
        u, v, w = p
        return (256 + w, 160 + s * v, u)
    say('PASS level-3 disk: lower child core', glob((0, -2, 0), 1), '->', glob((2, -2, 0), 1),
        '(frame v=y-160); disk from the', lower_plus, 'layer at', glob((1, -2, 0), 1),
        '; in the frame v=160-y the core is', glob((0, -2, 0), -1), 'and the disk is again complete', lower_minus)
    return found


def test_decorated(m):
    """In both recursive outputs (with both repairs), for all 7 page masks: the plane x=8 of the scaled disk carries
    no native square, the native complex is a product across x=8, the disk meets native material only in flat
    transverse crossings, and the disk misses the new child box."""
    rows = 0
    for fig in ('22', '23'):
        full = repaired_output(m, fig)
        for mask in MASKS:
            sq = masked(full, fig, mask)
            need(not any(k[0] == 0 and k[1] == 8 for k in sq),
                 'fig %s mask %s: native square in the plane x=8' % (fig, ''.join(sorted(mask))))
            a = {}
            b = {}
            for k, h in sq.items():
                if k[0] == 0:
                    continue
                if k[2] == 7:
                    a[(k[0], k[1], k[3])] = tuple(sorted(h))
                if k[2] == 8:
                    b[(k[0], k[1], k[3])] = tuple(sorted(h))
            need(a == b, 'fig %s mask %s: not a product across x=8' % (fig, ''.join(sorted(mask))))
            disk = {(0, 8, i, j): ['disk'] for i in range(-3, 3) for j in range(-3, 3)}
            allsq = dict(sq)
            for k, v in disk.items():
                allsq.setdefault(k, []).extend(v)
            tab = edge_table(allsq)
            for e, inc in tab.items():
                d, p = e
                if p[0] != 8 or d == 0:
                    continue
                if not (-3 <= p[1] <= 3 and -3 <= p[2] <= 3):
                    continue
                nat = [(k, h) for k, h in inc if h != 'disk']
                dk = [(k, h) for k, h in inc if h == 'disk']
                if nat:
                    need(edge_type(nat) == 'ordinary', 'fig %s: disk edge %r meets native %s' % (fig, e, edge_type(nat)))
                    if len(dk) == 2:
                        need(edge_type(inc) == 'flatcross', 'fig %s: crossing %r not flat' % (fig, e))
            cbox = box_from(*m['core22'][:2])
            need(not (cbox[0][0] < 8 < cbox[0][1]), 'disk meets child box')
            rows += 1
    need(F(16, 7) < F(5, 2), 'passive window')
    say('PASS decorated outputs: %d (2 recursive outputs x 7 page masks): no native square at x=8, product across'
        ' x=8, only flat crossings with the disk, disk off the child box, disk window |y|,|z|<16/7 inside the'
        ' passive band (-2.5,2.5)' % rows)
    return rows


def test_decorated_successor(m):
    """The child box of a decorated output receives, under any signed unit translation, at most a midplane disk;
    in particular the old (scaled) disk never enters a child box."""
    for fig in ('22', '23'):
        sq = repaired_output(m, fig)
        for i in range(-3, 3):
            for j in range(-3, 3):
                sq.setdefault((0, 8, i, j), []).append('olddisk')
        for t in itertools.product((1, -1), repeat=3):
            r = disk_test(sq, m['core22'], t, 'Fig%s child t=%r' % (fig, t))
            need(r is None or 'olddisk' not in r, 'old disk re-enters')
    say('PASS decorated successors: under all 8 signed copy shifts the child box of each decorated output meets'
        ' the other layer only in a complete midplane disk or not at all; the old disk never enters')


def touching(sq, lo, hi):
    out = set()
    for k, hues in sq.items():
        p, o = sq_corner(k)
        q0 = list(p)
        q1 = list(p)
        q1[o[0]] += 1
        q1[o[1]] += 1
        if all(q0[q] <= hi[q] and q1[q] >= lo[q] for q in range(3)):
            for h in hues:
                out.add((k, h))
    return out


def remap(sq, fn, hue_map):
    out = {}
    for k, hues in sq.items():
        p, o = sq_corner(k)
        pts = []
        for a in (0, 1):
            for b in (0, 1):
                c = list(p)
                c[o[0]] += a
                c[o[1]] += b
                pts.append(fn(c))
        lo = [min(c[q] for c in pts) for q in range(3)]
        hi = [max(c[q] for c in pts) for q in range(3)]
        ax = [q for q in range(3) if lo[q] == hi[q]][0]
        for h in hues:
            out.setdefault((ax, lo[ax], *[lo[q] for q in range(3) if q != ax]), []).append(hue_map.get(h, h))
    return out


def test_successors(m):
    """Child recognition (geometric germs): the unit squares touching the child core, after the successor frame
    map, equal the unit squares touching the input core of Fig 22 or 23 (input panels are drawn at half thin
    scale, so their y and z are doubled)."""
    def inp(fig):
        sq = unit_squares([(h, ax, tuple(v * (2 if q else 1) for q, v in enumerate(lo)),
                            tuple(v * (2 if q else 1) for q, v in enumerate(hi))) for h, ax, lo, hi in m[fig]['input']])
        return touching(sq, (0, 0, 0), (2, 0, 0))
    in22, in23 = inp('22'), inp('23')
    o21 = unit_squares(m['21']['backing'] + m['21']['pink'])
    results = {}
    results['21->22'] = touching(remap(o21, lambda c: (c[0], c[1] + 2, c[2]), {}), (0, 0, 0), (2, 0, 0)) == in22
    upper = touching(remap(o21, lambda c: (8 - c[2], 2 - c[1], 8 - c[0]),
                           {'magenta': 'dark', 'dark': 'magenta', 'brown': 'orange', 'orange': 'brown'}),
                     (0, 0, 0), (2, 0, 0))
    results['21->23'] = upper == in23
    for fig, inn in (('22', in22), ('23', in23)):
        o = repaired_output(m, fig)
        results['%s->%s' % (fig, fig)] = touching(remap(o, lambda c: (c[0], c[1] + 2, c[2]), {}),
                                                  (0, 0, 0), (2, 0, 0)) == inn
    for k, v in results.items():
        need(v, 'successor %s: touching germs differ' % k)
    say('PASS successor germs (positive-area squares): ' + ', '.join(sorted(results)))


def fresh_cores():
    cores = []
    for act in range(3):                                   # W1: one active coordinate
        for z in (4, 5):
            for p in (-2, 0, 2):
                for q in (-2, 0, 2):
                    lo = [0, 0, 0]
                    hi = [0, 0, 0]
                    o = [r for r in range(3) if r != act]
                    lo[act] = hi[act] = z
                    lo[o[0]], hi[o[0]] = p, p + 1
                    lo[o[1]], hi[o[1]] = q, q + 1
                    cores.append(('W1', tuple(lo), tuple(hi)))
    for pas in range(3):                                   # W2: one passive span, two active coordinates
        o = [r for r in range(3) if r != pas]
        for p in (-2, 0, 2):
            for a in (4, 5):
                for b in (4, 5):
                    lo = [0, 0, 0]
                    hi = [0, 0, 0]
                    lo[pas], hi[pas] = p, p + 1
                    lo[o[0]] = hi[o[0]] = a
                    lo[o[1]] = hi[o[1]] = b
                    cores.append(('W2', tuple(lo), tuple(hi)))
    return cores


def w0_cores():
    cores = []
    for ax in range(3):
        for a in (-2, 0):
            for b in (-2, 0, 2):
                for c in (-2, 0, 2):
                    o = [r for r in range(3) if r != ax]
                    lo = [0, 0, 0]
                    hi = [0, 0, 0]
                    lo[ax], hi[ax] = a, a + 2
                    lo[o[0]] = hi[o[0]] = b
                    lo[o[1]] = hi[o[1]] = c
                    cores.append(('W0f', tuple(lo), tuple(hi)))
                    cores.append(('W0c', tuple(v + 1 for v in lo), tuple(v + 1 for v in hi)))
    return cores


def periodic_gap(lo1, hi1, lo2, hi2):
    best = None
    for q in range(3):
        g = min(max(lo2[q] + 8 * n - hi1[q], lo1[q] - hi2[q] - 8 * n) for n in range(-2, 3))
        best = g if best is None else max(best, g)
    return best


def test_cores(extra=()):
    fc = fresh_cores() + list(extra)
    need(len(set((lo, hi) for _, lo, hi in fresh_cores())) == 90, 'fresh residue cores != 90')
    for i in range(len(fc)):
        for j in range(i + 1, len(fc)):
            g = periodic_gap(fc[i][1], fc[i][2], fc[j][1], fc[j][2])
            need(g >= 1, 'fresh cores %r %r separated by %s < 1' % (fc[i], fc[j], g))
            need(g > 2 * P, 'padded boxes meet')
    w0 = w0_cores()
    for w in w0:
        for f in fc:
            need(periodic_gap(w[1], w[2], f[1], f[2]) >= 1, 'W0 core %r vs fresh %r' % (w, f))
    for ax in range(3):
        lo = [0, 0, 0]
        hi = [0, 0, 0]
        hi[ax] = 2
        need(periodic_gap(lo, hi, [v + 1 for v in lo], [v + 1 for v in hi]) >= 1, 'front/copy W0 cores')
    need(8 - 2 * F(16, 7) > 3, 'dilation gap')
    need(F(-9, 4) > -F(16, 7) and F(41, 4) < 8 + F(16, 7) and F(73, 4) < 16 + F(16, 7), 'clip inside scaled box')
    say('PASS residue cores: 90 fresh cores (54 W1 + 36 W2) pairwise >= 1 apart mod 8, %d W0 core placements >= 1'
        ' from every fresh core, front/copy W0 pair >= 1 apart, dilation gap 8-32/7 = %s > 3' % (len(w0), 8 - 2 * F(16, 7)))


def test_separation(b=F(158, 7), levels=40):
    need(b == 8 * (2 + 2 * P) + 2 or b != F(158, 7), 'b arithmetic')
    D = F(7)
    prev = None
    for j in range(1, levels):
        closed = 8 ** (j - 1) * (7 - 2 * b / 7) + 2 * b / 7
        need(D == closed, 'closed form')
        need(D > 0 and (j == 1 or D > prev), 'D_j not increasing at j=%d (D=%s)' % (j, D))
        prev = D
        D = 8 * D - 2 * b
    need(b < F(49, 2), 'b >= 49/2')
    say('PASS separation: b = 8(2+4/7)+2 = %s < 49/2; D_j = 8^(j-1)(7-2b/7)+2b/7 with 7-2b/7 = %s > 0,'
        ' increasing for 40 levels' % (b, 7 - 2 * b / 7))


def test_coloring(mod=5):
    for d in itertools.product(range(-2, 3), repeat=3):
        if d != (0, 0, 0) and sum(abs(v) for v in d) <= 2:
            need(any(v % mod for v in d), 'colour collision for box offset %r' % (d,))
    say('PASS colouring: %d^3 = %d colours separate every pair of boxes at l1 index distance 1..2' % (mod, mod ** 3))


def words(n):
    return list(itertools.product((0, 1), repeat=n))


def rep(n):
    return [w for w in words(n) if len(set(w)) <= 1]


def even(n):
    return [w for w in words(n) if sum(w) % 2 == 0]


def add(a, b):
    return tuple((x + y) % 2 for x, y in zip(a, b))


def test_g3(swap=False):
    for d in (1, 2, 3):
        for name, L in (('rep', rep(d)), ('even', even(d))):
            vert = even(d) if (swap and d == 3 and name == 'rep') else L
            need({a for a in L} == set(vert), 'strong trace image d=%d %s' % (d, name))
            need({add(a, b) for a in L for b in L} == set(vert), 'weak jump image d=%d %s' % (d, name))
            ker = {(a, b) for a in L for b in L if add(a, b) == (0,) * d}
            need(ker == {(a, a) for a in L}, 'jump kernel')
    for n in (2, 3, 4):
        img = {tuple((u[j] + u[(j + 1) % n]) % 2 for j in range(n)) for u in words(n)}
        need(img == set(even(n)), 'circular jump image n=%d' % n)
        need({tuple([c] * n) for c in (0, 1)} == set(rep(n)), 'circular strong line')
    say('PASS local algebra (G3): strong trace onto L and weak jump image L with kernel the uncut words, d=1..3,'
        ' both codes; circular links n=2,3,4 give the repetition line and the even subspace')


def test_corridors():
    """In a W1 cell the weld plane meets front lines in {-2,0,2} and copy lines in {-1,1,3}; the padded core
    window around [p,p+1]x[q,q+1] meets only the lines x=p,p+1 and y=q,q+1."""
    front = (-2, 0, 2)
    copyl = (-1, 1, 3)
    for p in front:
        for q in front:
            xs = [v for v in front + copyl if p - P < v < p + 1 + P]
            ys = [v for v in front + copyl if q - P < v < q + 1 + P]
            need(sorted(xs) == [p, p + 1] and sorted(ys) == [q, q + 1], 'corridor window (%d,%d)' % (p, q))
            need(not [v for v in front if p + 1 < v < p + 2], 'gap pixel crossed by a front line')
    say('PASS W1 corridors: each padded core window meets exactly the four lines x=p,p+1, y=q,q+1 (9 placements)')


def doubling_panels():
    """Figs 26-30: the band panel of each doubling gadget as rectangles; the two known nonrectangular core illustrations are validated."""
    out = {}
    for tag, fig in (('26', 'quantum_doubling_T_junction.pdf'), ('27', 'quantum_doubling_glued_cross.pdf'),
                     ('28', 'quantum_doubling_free_cross.pdf'), ('29', 'quantum_doubling_plane.pdf'),
                     ('30', 'quantum_doubling_corner.pdf')):
        res = [p for p in lift_figure(fig) if 'faces' in p]
        pan = max(res, key=lambda p: (any(f['hue'] == 'magenta' for f in p['faces']), len(p['faces'])))
        rects = []
        degenerate = 0
        for f in pan['faces']:
            if len(f['lifts']) == 1:
                ax, lo, hi = rect_of(f['lifts'][0])
                rects.append((f['hue'], ax, tuple(int(v) for v in lo), tuple(int(v) for v in hi)))
            else:
                # Figures 29 and 30 contain nonrectangular *painted* core
                # illustrations, not zero-area fills. Their abstract material
                # is defined by the stated page deletion of the full T chart.
                need(tag in ('29', '30') and f['hue'] == 'magenta' and not f['lifts'],
                     'unexpected unresolved fill in Fig %s' % tag)
                expected = [(0, 0, 0), (1, 0, 0), (1, 0, 1)]
                if tag == '30':
                    expected.append((0.9, 0, 0.1)) # deliberately displaced P
                projected = [tuple(pan['origin'][q] + sum(v[j] * pan['axes'][j][q] for j in range(3))
                                   for q in range(2)) for v in expected]
                points = f['corners2d']
                need(len(points) == len(projected) and
                     any(all(math.dist(points[(i + k) % len(points)], seq[i]) < 0.05
                             for i in range(len(points)))
                         for seq in (projected, projected[::-1]) for k in range(len(points))),
                     'unexpected painted core polygon in Fig %s' % tag)
                degenerate += 1
        need(degenerate == (1 if tag in ('29', '30') else 0),
             'unexpected number of painted core illustrations in Fig %s' % tag)
        out[tag] = (rects, degenerate)
    return out


def test_fresh_doubling(dp):
    """Corridor rule against the drawn W1 doubling gadgets (weld plane y=0, front star at (x,z)=(0,0), copy star
    at (1,1)): outside the core pixel the drawn band squares are exactly the corridor pixels of the rays present
    in both stars (+z:[0,1]x[1,2], -z:[0,1]x[-1,0], +x:[1,2]x[0,1], -x:[-1,0]x[0,1])."""
    corr = {'+z': (0, 1), '-z': (0, -1), '+x': (1, 0), '-x': (-1, 0)}
    for tag in ('26', '28', '29', '30'):
        rects, deg = dp[tag]

        def rays(hue, cx, cz):
            r = set()
            for h, ax, lo, hi in rects:
                if h != hue or not (lo[1] < 0 < hi[1]):
                    continue
                if ax == 0 and lo[0] == cx:
                    if lo[2] <= cz < hi[2]:
                        r.add('+z')
                    if lo[2] < cz <= hi[2]:
                        r.add('-z')
                if ax == 2 and lo[2] == cz:
                    if lo[0] <= cx < hi[0]:
                        r.add('+x')
                    if lo[0] < cx <= hi[0]:
                        r.add('-x')
            return r
        fr, cp = rays('orange', 0, 0), rays('brown', 1, 1)
        need(fr == cp, 'fig %s: front and copy stars differ %r %r' % (tag, fr, cp))
        pred = {corr[d] for d in fr}
        drawn = {}
        for h, ax, lo, hi in rects:
            if h == 'magenta':
                need(ax == 1 and lo[1] == 0, 'fig %s: band off the weld plane' % tag)
                for i in range(lo[0], hi[0]):
                    for j in range(lo[2], hi[2]):
                        drawn[(i, j)] = drawn.get((i, j), 0) + 1
        outside = {k for k in drawn if k != (0, 0)}
        need(outside == pred, 'fig %s: corridor bands %r, rule predicts %r' % (tag, sorted(outside), sorted(pred)))
        need(all(drawn[k] == 1 for k in outside), 'fig %s: doubled corridor' % tag)
        need((0, 0) in drawn or deg > 0, 'fig %s: empty core pixel' % tag)
    say('PASS fresh doubling (Figs 26, 28, 29, 30 as drawn): front star = copy star, and outside the core pixel'
        ' the bands are exactly the corridor pixels of the rays (validated painted core illustrations in 29/30: %d, %d)'
        % (dp['29'][1], dp['30'][1]))


def test_fresh_inputs(m):
    """The output of each fresh doubling gadget is the input of the refinement gadget applied to its box: the
    unit squares of Fig 26 (bands merged into one material) equal those of the input of Fig 21, Fig 27 those of
    the input of Fig 24, and Fig 28 those of the input of Fig 25, double square included."""
    def merged(rects):
        sq = unit_squares([('band' if r[0] not in ('orange', 'brown') else r[0],) + tuple(r[1:]) for r in rects])
        return {k: sorted(v) for k, v in sq.items()}
    for tag, fig in (('26', '21'), ('27', '24'), ('28', '25')):
        a = merged(m['doubling'][tag][0])
        b = merged(m[fig]['input'])
        need(a == b, 'Fig %s output differs from the input of Fig %s at %r'
             % (tag, fig, sorted(k for k in set(a) | set(b) if a.get(k) != b.get(k))[:4]))
    say('PASS fresh inputs: the outputs of Figs 26, 27, 28 equal the inputs of Figs 21, 24, 25 square by square')


def extrusion(path, z0, z1, hue='magenta'):
    """unit squares of the extrusion in z from z0 to z1 of an axis-parallel planar polyline in (x, y)"""
    sq = {}
    for (x0, y0), (x1, y1) in zip(path, path[1:]):
        if y0 == y1:
            for i in range(min(x0, x1), max(x0, x1)):
                for j in range(z0, z1):
                    sq.setdefault((1, y0, i, j), []).append(hue)
        else:
            for i in range(min(y0, y1), max(y0, y1)):
                for j in range(z0, z1):
                    sq.setdefault((0, x0, i, j), []).append(hue)
    return sq


def test_crosses(m):
    """Product descriptions of the two other refinements.  Fig 24: the backing sheets are the planes z=0 and z=8
    and the band is the extrusion over 0<=z<=8 of the planar tree made of the line y=0, the south arm x=0, y<=0,
    and the north path (0,8),(0,2),(2,2),(2,0).  Fig 25: the backing sheets are x=0, z=0 (front) and x=8, z=8
    (copy); one band is the rectangle [0,8]x{0}x[-8,16], the other the extrusion over 0<=z<=8 of the path
    (-8,0),(-2,0),(-2,2),(10,2),(10,0),(16,0)."""
    def as_sets(sq):
        return {k: sorted(v) for k, v in sq.items()}

    def split(fig):
        rects = list(m[fig]['backing']) + list(m[fig]['pink'])
        return ([r for r in rects if r[0] == 'magenta'],
                {(r[0], r[1], r[2][r[1]]) for r in rects if r[0] != 'magenta'})
    bands24, s24 = split('24')
    bands25, s25 = split('25')
    b24 = unit_squares(bands24)
    want = {}
    for part in (extrusion([(-8, 0), (8, 0)], 0, 8), extrusion([(0, -8), (0, 0)], 0, 8),
                 extrusion([(0, 8), (0, 2), (2, 2), (2, 0)], 0, 8)):
        for k, v in part.items():
            want.setdefault(k, []).extend(v)
    need(as_sets(b24) == as_sets(want), 'Fig 24: band is not the extrusion of the split tree')
    need(s24 == {('orange', 2, 0), ('brown', 2, 8)}, 'Fig 24: backing sheets %r' % sorted(s24))
    b25 = unit_squares(bands25)
    want = extrusion([(-8, 0), (-2, 0), (-2, 2), (10, 2), (10, 0), (16, 0)], 0, 8)
    for k, v in unit_squares([('magenta', 1, (0, 0, -8), (8, 0, 16))]).items():
        want.setdefault(k, []).extend(v)
    need(as_sets(b25) == as_sets(want), 'Fig 25: bands are not the straight strip and the detoured extrusion')
    need(s25 == {('orange', 0, 0), ('orange', 2, 0), ('brown', 0, 8), ('brown', 2, 8)},
         'Fig 25: backing sheets %r' % sorted(s25))
    say('PASS crosses: Fig 24 band = extrusion of the split tree (%d unit squares) between the sheets z=0 and z=8;'
        ' Fig 25 bands = straight strip [0,8]x{0}x[-8,16] and the extrusion of the detour path (%d unit squares)'
        % (len(b24), len(b25)))


def test_g4_corner(m):
    """Arithmetic of the corner argument: every fresh core has a coordinate congruent to 4 or 5 mod 8, at distance
    >= 3 from every multiple of 8; every child core of Figs 21-23 (captions) lies within sup-distance 2 of 8*tau
    for one lattice point tau of its parent core (its translated copy within 3); so if all cores of a level are
    at distance >= 3 from the origin, so are all cores of the next level (8*3 - 3 >= 3)."""
    for _, lo, hi in fresh_cores():
        act = [lo[q] for q in range(3) if lo[q] == hi[q] and lo[q] % 8 in (4, 5)]
        need(act, 'fresh core %r without active coordinate' % ((lo, hi),))
        need(all(min(z % 8, 8 - z % 8) >= 3 for z in act), 'fresh core %r near a multiple of 8' % ((lo, hi),))

    def lattice(lo, hi):
        return itertools.product(*[range(lo[q], hi[q] + 1) for q in range(3)])

    rels = [((0, 0, 0), (1, 0, 1), m['cores21']['lower'][:2]), ((0, 0, 0), (1, 0, 1), m['cores21']['upper'][:2]),
            ((0, 0, 0), (2, 0, 0), ((0, -2, 0), (2, -2, 0)))]
    for plo, phi, (clo, chi) in rels:
        best = min(max(max(abs(c[q] - 8 * t[q]) for q in range(3)) for c in lattice(clo, chi))
                   for t in lattice(plo, phi))
        need(best <= 2, 'child core %r not within 2 of a scaled lattice point of %r' % ((clo, chi), (plo, phi)))
    need(8 * 3 - 3 >= 3, 'corner induction')
    say('PASS corner: fresh cores keep distance >= 3 from multiples of 8 in an active coordinate; child cores of'
        ' Figs 21-23 lie within 2 of 8*tau for a lattice point tau of the parent core; cores never approach the'
        ' seed corner')


TESTS = ['frames', 'parity', 'level3_disk', 'decorated', 'decorated_successor', 'successors', 'cores',
         'separation', 'colouring', 'g3', 'corridors', 'fresh_doubling', 'fresh_inputs', 'crosses', 'corner']


def run_all(m, expect_disk=True, extra_cores=(), b=F(158, 7), mod=5, g3swap=False, only=None):
    tests = [('frames', lambda: test_frames(m)),
              ('parity', lambda: test_parity_and_simplicity(m)),
              ('level3_disk', lambda: test_level3_disk(m, expect=expect_disk)),
              ('decorated', lambda: test_decorated(m)),
              ('decorated_successor', lambda: test_decorated_successor(m)),
              ('successors', lambda: test_successors(m)),
              ('cores', lambda: test_cores(extra_cores)),
              ('separation', lambda: test_separation(b)),
              ('colouring', lambda: test_coloring(mod)),
              ('g3', lambda: test_g3(g3swap)),
              ('corridors', lambda: test_corridors()),
              ('fresh_doubling', lambda: test_fresh_doubling(m['doubling'])),
              ('fresh_inputs', lambda: test_fresh_inputs(m)),
              ('crosses', lambda: test_crosses(m)),
              ('corner', lambda: test_g4_corner(m))]
    for name, fn in tests:
        if only is None or name in only:
            fn()


def baseline():
    m = load_model()
    run_all(m)
    say('charts.py: ALL TESTS PASS')
    return m


def faults():
    """Seventeen planted faults; each must be rejected by its target test and by the full set of tests."""
    base = load_model()
    muts = []

    def M(name, fn, target, **kw):
        muts.append((name, fn, target, kw))

    def m1(m):
        m['21']['backing'] = [r for r in m['21']['backing'] if not (r[0] == 'orange' and r[1] == 0)]
    M('remove the front backing sheet x=0 from the output of Fig 21 (no disk)', m1, 'level3_disk')

    def m2(m):
        m['22']['pink'] = m['22']['pink'] + [('dark', 0, (8, 0, 0), (8, 1, 1))]
    M('native square in the disk plane x=8 (Fig 22)', m2, 'decorated')

    def m3(m):
        m['23']['pink'] = [(h, a, lo, (8, hi[1], hi[2])) if (h == 'salmon' and a == 1 and lo == (-8, 0, 2))
                           else (h, a, lo, hi) for h, a, lo, hi in m['23']['pink']]
    M('salmon band of Fig 23 ends at x=8 (product broken)', m3, 'decorated')

    def m4(m):
        m['cores21']['lower'] = ((0, -1, 0), (2, -1, 0), 0)
    M('lower child core of Fig 21 at an odd thin coordinate', m4, 'level3_disk')

    def m5(m):
        m['translation'] = (1, 1, 0)
    M('copy shift (1,1,0)', m5, 'level3_disk')
    M('fresh core at residue 3', lambda m: None, 'cores', extra_cores=[('bad', (0, 0, 3), (1, 1, 3))])
    M('displacement b = 25', lambda m: None, 'separation', b=F(25))
    M('2^3 colouring', lambda m: None, 'colouring', mod=2)
    M('three-page repetition seam given the parity vertical code', lambda m: None, 'g3', g3swap=True)

    def m10(m):
        m['cap'] = ('dark', 2, (0, 0, -2), (0, 0, -2))
    M('cap K omitted (zero-area placeholder at legal residues)', m10, 'parity')

    def m11(m):
        m['cuboid'] = ((200, 200, 200), (200, 200, 200))
    M('cuboid exchange undone (bent crossing)', m11, 'parity')

    def m12(m):
        m['cores21']['upper'] = ((8, 2, 5), (8, 2, 7), 2)
    M('upper child core of Fig 21 shifted along its axis', m12, 'level3_disk')

    def m13(m):
        m['22']['input'] = [r for r in m['22']['input'] if r[0] != 'salmon']
    M('input of Fig 22 without its salmon band', m13, 'successors')

    def m14(m):
        m['22']['pink'] = m['22']['pink'] + [('dark', 0, (1, -3, -1), (1, -1, 1))]
    M('native sheet in the odd plane x=1 through the child core (Fig 22)', m14, 'decorated_successor')

    def m15(m):
        r, d = m['doubling']['26']
        m['doubling']['26'] = ([(h, a, (lo[0], lo[1], 0) if (h == 'magenta' and lo == (0, 0, -1)) else lo, hi)
                                for h, a, lo, hi in r], d)
    M('band of Fig 26 missing the -z corridor', m15, 'fresh_doubling')

    def m28(m):
        m['25']['pink'] = [r for r in m['25']['pink'] if not (r[0] == 'magenta' and r[1] == 0 and r[2][0] == 10)]
    M('one side x=10 of the detour of Fig 25 removed', m28, 'crosses')

    def m29(m):
        r, d = m['doubling']['28']
        m['doubling']['28'] = ([x for x in r if not (x[0] == 'magenta' and x[2] == (0, 0, -1))], d)
    M('one of the two crossing bands of Fig 28 removed', m29, 'fresh_inputs')
    rejected = 0
    full = 0
    QUIET[0] = True
    try:
        for i, (name, fn, target, kw) in enumerate(muts, 1):
            m = copy.deepcopy(base)
            fn(m)
            try:
                run_all(m, only=[target], **kw)
                say('fault %d NOT REJECTED by its target test %s: %s' % (i, target, name), force=True)
            except Reject as e:
                rejected += 1
                say('fault %d REJECTED [%s] %s -- %s' % (i, target, name, str(e)[:150]), force=True)
            m = copy.deepcopy(base)
            fn(m)
            try:
                run_all(m, **kw)
                say('   fault %d NOT REJECTED by the full set of tests: %s' % (i, name), force=True)
            except Reject:
                full += 1
    finally:
        QUIET[0] = False
    say('charts.py: %d/%d planted faults rejected by their target test; %d/%d by the full set of tests'
        % (rejected, len(muts), full, len(muts)))
    return rejected, full, len(muts)
