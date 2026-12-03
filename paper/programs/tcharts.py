"""Intrinsic part of the finite verification: the marked T charts (Sections 3 and 4 and Appendix A of the paper).

t-charts.json gives the six full three-page T charts (inputs and outputs of Figs. 21, 22, 23 of BDLin) as
abstract polygon complexes: vertices with coordinates (distinct vertices may share coordinates), edges with
a role (weld = attaching edge, inherited = spine or through seam, cut = edge of the drawing window,
ordinary), and faces with a named region (a band page, or a sector of a backing sheet) and a signed cyclic
list of edges.  The outputs of Figs. 22 and 23 contain the cap and the cuboid exchange.  Tests:

  T1 atlas against figures: for every chart, the positive-area unit squares of each material equal those
     lifted from the published figure (outputs of Figs. 22, 23 with the two repairs);
  T2 disks: every named region of every chart is a disk (connected, at most two faces per edge, every vertex
     link an interval or a circle, Euler characteristic 1, one boundary cycle);
  T3 relative equivalence: inside the clipping cuboid C (Fig. 21: [-9/4,41/4]x[-9/4,9/4]x[-9/4,41/4];
     Figs. 22, 23: [-9/4,73/4]x[-9/4,9/4]^2) each component of each region, for the input dilated by eight
     and for the output, is a disk; the multisets of (cyclic boundary word, trace on the boundary of C) agree,
     where the word lists the roles of the boundary arcs and the regions on their other side;
  T4 exterior: outside C the dilated input and the output have the same unit squares in every region and the
     same marked seam segments;
  T5 successors: the germ of each child box (cells meeting the open 1/4-neighbourhood of the child core),
     after the successor frame map, is isomorphic as a labelled incidence structure to the germ of the input
     chart of Fig. 22 or 23, for each of the seven nonempty sets of retained pages (28 comparisons).
faults() plants six faults.  Standard library only."""
import copy
import hashlib
import itertools
import json
import os
from fractions import Fraction as F

import charts as E

ATLAS_SHA256 = '428ccbcee0068c93a7a37bb4417d609f55e74daa477cae7aa73733c21a7be7b2'
HERE = os.path.dirname(os.path.abspath(__file__))
HUE = {'bright': 'magenta', 'dark': 'dark', 'salmon': 'salmon'}
CLIP = {21: ((F(-9, 4), F(41, 4)), (F(-9, 4), F(9, 4)), (F(-9, 4), F(41, 4))),
        22: ((F(-9, 4), F(73, 4)), (F(-9, 4), F(9, 4)), (F(-9, 4), F(9, 4))),
        23: ((F(-9, 4), F(73, 4)), (F(-9, 4), F(9, 4)), (F(-9, 4), F(9, 4)))}


def say(*a):
    E.say(*a)


def need(c, msg):
    E.need(c, msg)


def load_atlas():
    path = os.path.join(HERE, 't-charts.json')
    with open(path, 'rb') as f:
        data = f.read()
    need(hashlib.sha256(data).hexdigest() == ATLAS_SHA256, 't-charts.json has an unexpected SHA-256')
    raw = json.loads(data.decode('utf-8'))
    charts = {}
    for ch in raw['charts']:
        V = [tuple(F(c) for c in v) for v in ch['vertices']]
        Ed = [(a, b, r) for a, b, r in ch['edges']]
        Fc = [(f[0], list(f[1:])) for f in ch['faces']]
        charts[(ch['figure'], ch['stage'])] = {'V': V, 'E': Ed, 'F': Fc,
                                                'regions': [tuple(r) for r in ch['regions']]}
    return charts


# ------------------------------------------------------------------ elementary geometry of a chart
def face_cycle(ch, f):
    """oriented edges (edge id, from vertex, to vertex) of face f, required to close up"""
    reg, sl = ch['F'][f]
    out = []
    for s in sl:
        a, b, _ = ch['E'][abs(s) - 1]
        out.append((abs(s) - 1, a, b) if s > 0 else (abs(s) - 1, b, a))
    for k in range(len(out)):
        need(out[k][2] == out[(k + 1) % len(out)][1], 'face %d does not close' % f)
    verts = [o[1] for o in out]
    need(len(set(verts)) == len(verts), 'face %d repeats a vertex' % f)
    return out


def plane_of(pts):
    axes = [q for q in range(3) if len({p[q] for p in pts}) == 1]
    return axes


def face_unit_squares(ch, f, scale=1):
    """positive-area unit squares (key as in charts.unit_squares) covered by face f, coordinates times scale"""
    cyc = face_cycle(ch, f)
    pts = [tuple(c * scale for c in ch['V'][o[1]]) for o in cyc]
    axes = plane_of(pts)
    if not axes:
        raise E.Reject('face %d not planar' % f)
    ax = axes[0]
    o = [q for q in range(3) if q != ax]
    poly = [(p[o[0]], p[o[1]]) for p in pts]
    area = sum(poly[k][0] * poly[(k + 1) % len(poly)][1] - poly[(k + 1) % len(poly)][0] * poly[k][1]
               for k in range(len(poly))) / 2
    if area == 0:
        return []
    xs = [p[0] for p in poly]
    ys = [p[1] for p in poly]
    out = []
    for i in range(int(min(xs)), int(max(xs))):
        for j in range(int(min(ys)), int(max(ys))):
            cx, cy = F(2 * i + 1, 2), F(2 * j + 1, 2)
            inside = False
            for k in range(len(poly)):
                (x1, y1), (x2, y2) = poly[k], poly[(k + 1) % len(poly)]
                if (y1 > cy) != (y2 > cy):
                    xc = x1 + (cy - y1) * (x2 - x1) / (y2 - y1)
                    if xc > cx:
                        inside = not inside
            if inside:
                out.append((ax, int(pts[0][ax]), i, j))
    return out


def hue_of(region):
    kind, idx, mat, side = region
    if kind == 'band':
        return HUE[mat]
    return 'orange' if idx == 0 else 'brown'


# ------------------------------------------------------------------ T1
def figure_squares(m, fig, stage):
    if stage == 'input':
        return E.unit_squares(m[str(fig)]['input'])
    if fig == 21:
        return E.unit_squares(m['21']['backing'] + m['21']['pink'])
    return E.repaired_output(m, str(fig))


def test_atlas_vs_figures(atlas, m):
    rows = []
    for (fig, stage), ch in sorted(atlas.items()):
        got = {}
        for f, (reg, _) in enumerate(ch['F']):
            for k in face_unit_squares(ch, f):
                got.setdefault(k, []).append(hue_of(ch['regions'][reg]))
        want = figure_squares(m, fig, stage)
        a = {k: sorted(v) for k, v in got.items()}
        b = {k: sorted(v) for k, v in want.items()}
        diff = sorted(k for k in set(a) | set(b) if a.get(k) != b.get(k))
        need(not diff, 'T1 Fig %d %s: positive-area squares differ from the figure at %r' % (fig, stage, diff[:4]))
        rows.append('%d %s (%d squares)' % (fig, stage, len(a)))
    say('PASS T1 atlas against figures: the positive-area unit squares of every material agree with the lifted'
        ' figures (outputs of 22, 23 with cap and cuboid exchange): ' + '; '.join(rows))


# ------------------------------------------------------------------ T2 and the disk test
def disk_components(faces):
    """faces: list of (face key, region, [(edge key, u, v)]).  Returns the components, each a dict with
    'faces', 'boundary' (oriented boundary edges in cyclic order) after verifying that it is a disk."""
    edge_faces = {}
    for fk, reg, cyc in faces:
        for e, u, v in cyc:
            edge_faces.setdefault(e, []).append(fk)
    for e, fl in edge_faces.items():
        need(len(fl) <= 2, 'edge %r has %d faces in one region' % (e, len(fl)))
    adj = {fk: set() for fk, _, _ in faces}
    for e, fl in edge_faces.items():
        if len(fl) == 2:
            adj[fl[0]].add(fl[1])
            adj[fl[1]].add(fl[0])
    seen = set()
    comps = []
    byk = {fk: (reg, cyc) for fk, reg, cyc in faces}
    for fk in adj:
        if fk in seen:
            continue
        stack = [fk]
        comp = []
        seen.add(fk)
        while stack:
            x = stack.pop()
            comp.append(x)
            for y in adj[x]:
                if y not in seen:
                    seen.add(y)
                    stack.append(y)
        comps.append(comp)
    out = []
    for comp in comps:
        cf = [(fk,) + byk[fk] for fk in comp]
        verts = set()
        edges = set()
        corners = {}
        for fk, reg, cyc in cf:
            n = len(cyc)
            for k in range(n):
                e, u, v = cyc[k]
                verts.add(u)
                edges.add(e)
                ein, eout = cyc[k - 1][0], e        # the two edges of the face at vertex u
                corners.setdefault(u, []).append((ein, eout))
        chi = len(verts) - len(edges) + len(cf)
        need(chi == 1, 'region component has Euler characteristic %d' % chi)
        bd = [e for e in edges if len(edge_faces[e]) == 1]
        for v, cl in corners.items():
            deg = {}
            for a, b in cl:
                deg[a] = deg.get(a, 0) + 1
                deg[b] = deg.get(b, 0) + 1
            need(all(d <= 2 for d in deg.values()), 'vertex %r: link not a graph of degree <= 2' % (v,))
            nodes = set(deg)
            start = next(iter(nodes))
            reach = {start}
            stack = [start]
            while stack:
                x = stack.pop()
                for a, b in cl:
                    for p, q in ((a, b), (b, a)):
                        if p == x and q not in reach:
                            reach.add(q)
                            stack.append(q)
            need(reach == nodes, 'vertex %r: disconnected link' % (v,))
        # boundary: every boundary vertex meets exactly two boundary edges, and they form one cycle
        ends = {}
        for fk, reg, cyc in cf:
            for e, u, v in cyc:
                if len(edge_faces[e]) == 1:
                    ends[e] = (u, v)
        need(bd, 'region component without boundary')
        at = {}
        for e, (u, v) in ends.items():
            at.setdefault(u, []).append(e)
            at.setdefault(v, []).append(e)
        need(all(len(x) == 2 for x in at.values()), 'boundary pinched')
        e0 = min(ends, key=repr)
        u0, u = ends[e0]
        order = [(e0, u0, u)]
        prev = e0
        while u != u0:
            e = [x for x in at[u] if x != prev][0]
            a, b = ends[e]
            v = b if a == u else a
            order.append((e, u, v))
            prev, u = e, v
            need(len(order) <= len(ends), 'boundary does not close')
        need(len(order) == len(ends), 'more than one boundary cycle')
        out.append({'faces': comp, 'boundary': order})
    return out


def test_disks(atlas):
    n = 0
    for (fig, stage), ch in sorted(atlas.items()):
        for r in range(len(ch['regions'])):
            faces = []
            for f, (reg, _) in enumerate(ch['F']):
                if reg == r:
                    faces.append((f, reg, [(('e', e), ('v', u), ('v', v)) for e, u, v in face_cycle(ch, f)]))
            comps = disk_components(faces)
            need(len(comps) == 1, 'T2 Fig %d %s region %r: %d components' % (fig, stage, ch['regions'][r], len(comps)))
            n += 1
    say('PASS T2 disks: all %d named regions of the six charts are disks' % n)


# ------------------------------------------------------------------ clipping to the cuboid C
def inside(p, box):
    return all(box[q][0] < p[q] < box[q][1] for q in range(3))


def clip_chart(ch, box, scale):
    """Faces of the chart (coordinates times scale) intersected with the closed cuboid box.  Returns a list of
    (face key, region, cycle of (edge key, vertex key, vertex key)) and a role table for the edge keys."""
    V = [tuple(c * scale for c in v) for v in ch['V']]
    role = {}
    out = []

    def cut_point(e, a, b):
        pa, pb = V[a], V[b]
        d = [q for q in range(3) if pa[q] != pb[q]]
        need(len(d) == 1, 'edge %d not axis parallel' % e)
        d = d[0]
        lo, hi = box[d]
        if pa[d] < lo < pb[d] or pb[d] < lo < pa[d]:
            c = lo
        else:
            c = hi
        p = list(pa)
        p[d] = c
        return tuple(p)

    for f, (reg, _) in enumerate(ch['F']):
        cyc = face_cycle(ch, f)
        pts = [V[o[1]] for o in cyc]
        flags = [inside(p, box) for p in pts]
        if all(flags):
            out.append((f, reg, [(('e', e), ('v', u), ('v', v)) for e, u, v in cyc]))
            for e, u, v in cyc:
                role[('e', e)] = ch['E'][e][2]
            continue
        lo = [min(p[q] for p in pts) for q in range(3)]
        hi = [max(p[q] for p in pts) for q in range(3)]
        if any(hi[q] <= box[q][0] or lo[q] >= box[q][1] for q in range(3)):
            continue                                   # entirely outside
        axes = plane_of(pts)
        dist = [p for k, p in enumerate(pts) if p != pts[k - 1]]
        need(len(axes) == 1 and len(dist) == 4, 'face %d crosses the clipping cuboid but is not a rectangle' % f)
        ax = axes[0]
        o = [q for q in range(3) if q != ax]
        need({(p[o[0]], p[o[1]]) for p in dist} ==
             {(x, y) for x in (lo[o[0]], hi[o[0]]) for y in (lo[o[1]], hi[o[1]])} and lo[o[0]] < hi[o[0]] and
             lo[o[1]] < hi[o[1]], 'face %d crosses the clipping cuboid but is not a rectangle' % f)
        need(box[ax][0] < pts[0][ax] < box[ax][1], 'face %d plane outside the cuboid' % f)
        qlo = {q: max(lo[q], box[q][0]) for q in o}
        qhi = {q: min(hi[q], box[q][1]) for q in o}
        poly = [(p[o[0]], p[o[1]]) for p in dist]
        ccw = sum(poly[k][0] * poly[(k + 1) % 4][1] - poly[(k + 1) % 4][0] * poly[k][1] for k in range(4)) > 0

        # walk the original boundary; keep pieces inside, then close with clip edges
        pieces = []
        for e, u, v in cyc:
            pu, pv = V[u], V[v]
            iu, iv = inside(pu, box), inside(pv, box)
            if iu and iv:
                pieces.append((('e', e), ('v', u), ('v', v), pu, pv))
                role[('e', e)] = ch['E'][e][2]
            elif iu or iv:
                c = cut_point(e, u, v)
                key = ('piece', e)
                role[key] = ch['E'][e][2]
                if iu:
                    pieces.append((key, ('v', u), ('cut', e, c), pu, c))
                else:
                    pieces.append((key, ('cut', e, c), ('v', v), c, pv))
            else:
                # an edge with both ends outside may still cross the cuboid (long edges of a dilated input)
                d = [q for q in range(3) if pu[q] != pv[q]]
                if d and box[d[0]][0] < max(pu[d[0]], pv[d[0]]) and min(pu[d[0]], pv[d[0]]) < box[d[0]][1] and \
                        all(box[q][0] < pu[q] < box[q][1] for q in range(3) if q != d[0]):
                    d = d[0]
                    c1 = list(pu)
                    c2 = list(pu)
                    if pu[d] < pv[d]:
                        c1[d], c2[d] = box[d][0], box[d][1]
                    else:
                        c1[d], c2[d] = box[d][1], box[d][0]
                    c1, c2 = tuple(c1), tuple(c2)
                    key = ('piece', e)
                    role[key] = ch['E'][e][2]
                    pieces.append((key, ('cut', e, c1), ('cut', e, c2), c1, c2))
        # assemble the clipped rectangle: consecutive pieces are joined along the cuboid boundary
        newcyc = []
        n = len(pieces)
        need(n >= 1, 'face %d: no boundary piece inside the cuboid' % f)
        for k in range(n):
            key, a, b, pa, pb = pieces[k]
            newcyc.append((key, a, b))
            nkey, na, nb, npa, npb = pieces[(k + 1) % n]
            if b != na:
                # go from pb to npa around the clipped rectangle through interior corners
                path = rect_path(pb, npa, ax, pts[0][ax], o, qlo, qhi, ccw)
                prev = b
                for j in range(len(path) - 1):
                    s, t = path[j], path[j + 1]
                    tk = na if j == len(path) - 2 else ('corner', f, t)
                    ck = ('clip', f, s, t)
                    role[ck] = 'clip'
                    newcyc.append((ck, prev, tk))
                    prev = tk
        out.append((f, reg, newcyc))
    return out, role


def rect_path(p, q, ax, c, o, qlo, qhi, ccw):
    """Points of the clipped rectangle boundary from p to q, turning at its corners, in the direction of the
    face's own cyclic order (ccw: counterclockwise in the coordinates o)."""
    def pos(pt):
        x, y = pt[o[0]], pt[o[1]]
        w, h = qhi[o[0]] - qlo[o[0]], qhi[o[1]] - qlo[o[1]]
        if y == qlo[o[1]]:
            return x - qlo[o[0]]
        if x == qhi[o[0]]:
            return w + (y - qlo[o[1]])
        if y == qhi[o[1]]:
            return w + h + (qhi[o[0]] - x)
        return 2 * w + h + (qhi[o[1]] - y)
    corners = []
    for x, y in ((qlo[o[0]], qlo[o[1]]), (qhi[o[0]], qlo[o[1]]), (qhi[o[0]], qhi[o[1]]), (qlo[o[0]], qhi[o[1]])):
        pt = [0, 0, 0]
        pt[ax] = c
        pt[o[0]] = x
        pt[o[1]] = y
        corners.append(tuple(pt))
    per = 2 * ((qhi[o[0]] - qlo[o[0]]) + (qhi[o[1]] - qlo[o[1]]))
    a, b = pos(p), pos(q)
    fwd = (b - a) % per
    bwd = (a - b) % per
    path = [p]
    if ccw:
        for cpt in sorted(corners, key=lambda t: (pos(t) - a) % per):
            if 0 < (pos(cpt) - a) % per < fwd:
                path.append(cpt)
    else:
        for cpt in sorted(corners, key=lambda t: (a - pos(t)) % per):
            if 0 < (a - pos(cpt)) % per < bwd:
                path.append(cpt)
    path.append(q)
    return path


def words_and_traces(clipped, role, nreg):
    edge_regs = {}
    for fk, reg, cyc in clipped:
        for e, u, v in cyc:
            edge_regs.setdefault(e, []).append(reg)
    result = {}
    for r in range(nreg):
        faces = [(fk, reg, cyc) for fk, reg, cyc in clipped if reg == r]
        if not faces:
            result[r] = []
            continue
        comps = disk_components(faces)
        items = []
        for comp in comps:
            labels = []
            trace = set()
            for e, u, v in comp['boundary']:
                others = tuple(sorted(set(edge_regs[e]) - {r}))
                labels.append((role[e], others))
                if role[e] == 'clip':
                    trace.add(e[2:])
            runs = []
            for lab in labels:
                if not runs or runs[-1] != lab:
                    runs.append(lab)
            if len(runs) > 1 and runs[0] == runs[-1]:
                runs.pop()
            items.append((canonical_cycle(runs), frozenset(quarter_segments(trace))))
        result[r] = sorted(items, key=repr)
    return result


def canonical_cycle(runs):
    cands = []
    for seq in (runs, runs[::-1]):
        for k in range(len(seq)):
            cands.append(tuple(seq[k:] + seq[:k]))
    return min(cands, key=repr)


def quarter_segments(trace):
    out = set()
    for s, t in trace:
        d = [q for q in range(3) if s[q] != t[q]]
        if not d:
            continue
        d = d[0]
        a, b = sorted((s[d], t[d]))
        x = a
        while x < b:
            p = list(s)
            p[d] = x
            out.add((d, tuple(int(4 * c) for c in p)))
            x += F(1, 4)
            need(x <= b, 'clip segment not on the quarter grid')
    return out


def test_relative(atlas):
    rows = []
    for fig in (21, 22, 23):
        cin, cout = atlas[(fig, 'input')], atlas[(fig, 'output')]
        need(cin['regions'] == cout['regions'], 'Fig %d: region lists differ' % fig)
        box = CLIP[fig]
        clipped_in, role_in = clip_chart(cin, box, 8)
        clipped_out, role_out = clip_chart(cout, box, 1)
        need(not [e for e, r in list(role_in.items()) + list(role_out.items()) if r == 'cut'],
             'Fig %d: a window edge lies inside the clipping cuboid' % fig)
        win = words_and_traces(clipped_in, role_in, len(cin['regions']))
        wout = words_and_traces(clipped_out, role_out, len(cout['regions']))
        ncomp = 0
        for r in range(len(cin['regions'])):
            need(win[r] == wout[r], 'T3 Fig %d region %r: boundary words or traces differ inside C'
                 % (fig, cin['regions'][r]))
            ncomp += len(win[r])
        rows.append('Fig %d: %d regions, %d disk components' % (fig, len(cin['regions']), ncomp))
    say('PASS T3 relative equivalence inside the clipping cuboids: every component of every region is a disk in the'
        ' dilated input and in the output, with the same boundary word and the same trace on the cuboid; ' + '; '.join(rows))


# ------------------------------------------------------------------ T4
def exterior_data(ch, box, scale):
    sq = {}
    for f, (reg, _) in enumerate(ch['F']):
        for k in face_unit_squares(ch, f, scale):
            ax, c, i, j = k
            o = [q for q in range(3) if q != ax]
            lo = [0, 0, 0]
            lo[ax] = c
            lo[o[0]] = i
            lo[o[1]] = j
            hi = list(lo)
            hi[o[0]] += 1
            hi[o[1]] += 1
            if all(box[q][0] < lo[q] and hi[q] < box[q][1] for q in range(3)):
                continue
            sq.setdefault(k, []).append(reg)
    seams = {}
    V = [tuple(c * scale for c in v) for v in ch['V']]
    ef = {}
    for f, (reg, sl) in enumerate(ch['F']):
        for s in sl:
            ef.setdefault(abs(s) - 1, set()).add(reg)
    for e, (a, b, r) in enumerate(ch['E']):
        if r not in ('weld', 'inherited'):
            continue
        pa, pb = V[a], V[b]
        d = [q for q in range(3) if pa[q] != pb[q]]
        if not d:
            continue
        d = d[0]
        lo_, hi_ = sorted((pa[d], pb[d]))
        x = lo_
        while x < hi_:
            p = list(pa)
            p[d] = x
            q = list(p)
            q[d] = x + 1
            if not (all(box[k][0] < p[k] < box[k][1] for k in range(3)) and
                    all(box[k][0] < q[k] < box[k][1] for k in range(3))):
                key = (d, tuple(p))
                seams.setdefault(key, []).append((r, tuple(sorted(ef.get(e, ())))))
            x += 1
    return ({k: sorted(v) for k, v in sq.items()}, {k: sorted(v) for k, v in seams.items()})


def test_exterior(atlas):
    rows = []
    for fig in (21, 22, 23):
        box = CLIP[fig]
        si, ki = exterior_data(atlas[(fig, 'input')], box, 8)
        so, ko = exterior_data(atlas[(fig, 'output')], box, 1)
        need(si == so, 'T4 Fig %d: unit squares outside C differ at %r' %
             (fig, sorted(k for k in set(si) | set(so) if si.get(k) != so.get(k))[:4]))
        need(ki == ko, 'T4 Fig %d: seam segments outside C differ at %r' %
             (fig, sorted(k for k in set(ki) | set(ko) if ki.get(k) != ko.get(k))[:4]))
        rows.append('Fig %d: %d squares, %d seam segments' % (fig, len(si), len(ki)))
    say('PASS T4 exterior: outside the clipping cuboid the output equals the input dilated by eight, region by'
        ' region and seam by seam; ' + '; '.join(rows))


# ------------------------------------------------------------------ T5
def germ(ch, fmap, core_box, relabel, mask):
    """labelled incidence structure of the cells meeting the open box, coordinates through fmap"""
    V = [fmap(v) for v in ch['V']]
    regions = [relabel(r) for r in ch['regions']]

    def vin(i):
        return all(core_box[q][0] < V[i][q] < core_box[q][1] for q in range(3))

    def emeets(a, b):
        pa, pb = V[a], V[b]
        t0, t1 = F(0), F(1)
        for q in range(3):
            d = pb[q] - pa[q]
            lo, hi = core_box[q]
            if d == 0:
                if not (lo < pa[q] < hi):
                    return False
            else:
                ta, tb = (lo - pa[q]) / d, (hi - pa[q]) / d
                if ta > tb:
                    ta, tb = tb, ta
                t0, t1 = max(t0, ta), min(t1, tb)
        return t0 < t1 or (t0 == t1 and any(vin(x) for x in (a, b)))

    def sgn(x):
        return (x > 0) - (x < 0)
    nodes = {}
    inc = []
    for f, (reg, sl) in enumerate(ch['F']):
        if regions[reg][2] not in mask:
            continue
        cyc = face_cycle(ch, f)
        es = [o[0] for o in cyc]
        if not any(emeets(ch['E'][e][0], ch['E'][e][1]) for e in es):
            continue
        vs = [o[1] for o in cyc]
        inbox = frozenset(V[v] for v in vs if vin(v))
        outs = frozenset(tuple(sgn(V[v][q]) if q else 'x' for q in range(3)) for v in vs if not vin(v))
        nodes[('F', f)] = ('F', regions[reg], inbox, outs)
        for e in es:
            a, b, r = ch['E'][e]
            if emeets(a, b):
                ends = []
                for x in (a, b):
                    if vin(x):
                        ends.append(('in', V[x]))
                    else:
                        base = V[b] if x == a else V[a]
                        ends.append(('dir', tuple(sgn(V[x][q] - base[q]) for q in range(3))))
                nodes[('E', e)] = ('E', r, tuple(sorted(ends, key=repr)))
                inc.append((('F', f), ('E', e)))
                for x in (a, b):
                    if vin(x):
                        nodes[('V', x)] = ('V', V[x])
                        inc.append((('E', e), ('V', x)))
        for v in vs:
            if vin(v):
                nodes[('V', v)] = ('V', V[v])
                inc.append((('F', f), ('V', v)))
    return nodes, set(inc)


def isomorphic(g1, g2):
    """labelled incidence structures; colour refinement on the disjoint union, then a backtracking search for a
    label- and incidence-preserving bijection"""
    n1, i1 = g1
    n2, i2 = g2
    if sorted(map(repr, n1.values())) != sorted(map(repr, n2.values())):
        return False
    nodes = [(1, k) for k in n1] + [(2, k) for k in n2]
    lab = {(1, k): repr(v) for k, v in n1.items()}
    lab.update({(2, k): repr(v) for k, v in n2.items()})
    nb = {x: set() for x in nodes}
    for a, b in i1:
        nb[(1, a)].add((1, b))
        nb[(1, b)].add((1, a))
    for a, b in i2:
        nb[(2, a)].add((2, b))
        nb[(2, b)].add((2, a))
    ids = {s: i for i, s in enumerate(sorted(set(lab.values())))}
    col = {x: ids[lab[x]] for x in nodes}
    for _ in range(len(nodes)):
        sig = {x: (col[x], tuple(sorted(col[y] for y in nb[x]))) for x in nodes}
        ids = {s: i for i, s in enumerate(sorted(set(sig.values())))}
        new = {x: ids[sig[x]] for x in nodes}
        stable = len(ids) == len(set(col.values()))
        col = new
        if stable:
            break
    c1 = sorted(col[(1, k)] for k in n1)
    c2 = sorted(col[(2, k)] for k in n2)
    if c1 != c2:
        return False
    order = sorted(n1, key=lambda k: (sum(1 for k2 in n1 if col[(1, k2)] == col[(1, k)]), repr(k)))
    cand = {k: [k2 for k2 in n2 if col[(2, k2)] == col[(1, k)]] for k in n1}
    nb1 = {k: {y[1] for y in nb[(1, k)]} for k in n1}
    nb2 = {k: {y[1] for y in nb[(2, k)]} for k in n2}
    assign = {}
    used = set()

    def ok(k, k2):
        for y in nb1[k]:
            if y in assign and assign[y] not in nb2[k2]:
                return False
        return True

    def bt(i):
        if i == len(order):
            return True
        k = order[i]
        for k2 in cand[k]:
            if k2 not in used and ok(k, k2):
                assign[k] = k2
                used.add(k2)
                if bt(i + 1):
                    return True
                del assign[k]
                used.discard(k2)
        return False
    if not bt(0):
        return False
    return all((assign[a], assign[b]) in i2 or (assign[b], assign[a]) in i2 for a, b in i1) and len(i1) == len(i2)


def thin_box(lo, hi):
    w = F(1, 4)
    return [(F(lo[q]) - w, F(hi[q]) + w) for q in range(3)]


def test_successors(atlas, label_maps=None):
    q = F(1, 4)
    box = ((-q, 2 + q), (-q, q), (-q, q))

    def ident(r):
        return r

    def upper(r):
        kind, idx, mat, side = r
        mat = {'bright': 'dark', 'dark': 'bright'}.get(mat, mat)
        if kind == 'end':
            return (kind, 1 - idx, mat, 1 - side)
        return (kind, idx, mat, side)
    maps = label_maps or {'upper': upper}
    cases = [('21->22', (21, 'output'), lambda v: (v[0], v[1] + 2, v[2]), ident, (22, 'input')),
             ('21->23', (21, 'output'), lambda v: (8 - v[2], 2 - v[1], 8 - v[0]), maps['upper'], (23, 'input')),
             ('22->22', (22, 'output'), lambda v: (v[0], v[1] + 2, v[2]), ident, (22, 'input')),
             ('23->23', (23, 'output'), lambda v: (v[0], v[1] + 2, v[2]), ident, (23, 'input'))]
    n = 0
    sizes = {}
    for name, src, fmap, relabel, dst in cases:
        for r in (1, 2, 3):
            for mask in itertools.combinations(('salmon', 'bright', 'dark'), r):
                g1 = germ(atlas[src], fmap, box, relabel, set(mask))
                g2 = germ(atlas[dst], lambda v: v, box, ident, set(mask))
                need(g1[0], '%s: empty germ' % name)
                need(isomorphic(g1, g2), 'T5 successor %s with pages %s: germs not isomorphic' % (name, '+'.join(mask)))
                n += 1
                if r == 3:
                    sizes[name] = len(g1[0])
    say('PASS T5 successors: %d incidence comparisons (4 transitions x 7 page sets); full germs have %s cells'
        % (n, ', '.join('%s %d' % kv for kv in sorted(sizes.items()))))


# ------------------------------------------------------------------ driver
def run_all(atlas, m, only=None, label_maps=None):
    tests = [('T1', lambda: test_atlas_vs_figures(atlas, m)),
             ('T2', lambda: test_disks(atlas)),
             ('T3', lambda: test_relative(atlas)),
             ('T4', lambda: test_exterior(atlas)),
             ('T5', lambda: test_successors(atlas, label_maps))]
    for name, fn in tests:
        if only is None or name in only:
            fn()


def baseline(m=None):
    atlas = load_atlas()
    run_all(atlas, m if m is not None else E.load_model())
    say('tcharts.py: ALL TESTS PASS')


def faults():
    base = load_atlas()
    m = E.load_model()
    muts = []

    def f22(a):
        ch = a[(22, 'output')]
        reg = [i for i, r in enumerate(ch['regions']) if r == ('band', 0, 'bright', 0)][0]
        new = [i for i, r in enumerate(ch['regions']) if r == ('band', 0, 'dark', 0)][0]
        for f, (r, sl) in enumerate(ch['F']):
            if r == reg:
                ch['F'][f] = (new, sl)
                break
    muts.append(('one bright face of the output of Fig 22 relabelled dark', f22, 'T1'))

    def f23(a):
        ch = a[(22, 'output')]
        cap = set()
        for f in range(len(ch['F'])):
            for k in face_unit_squares(ch, f):
                if k[0] == 2 and k[1] == -2 and 0 <= k[2] < 2 and -2 <= k[3] < 0:
                    cap.add(f)
        ch['F'] = [x for f, x in enumerate(ch['F']) if f not in cap]
    muts.append(('the four cap faces removed from the output of Fig 22', f23, 'T1'))

    def f24(a):
        ch = a[(22, 'output')]
        seen = {}
        for i, v in enumerate(ch['V']):
            if v in seen and v == (F(1), F(-2), F(0)):
                keep = seen[v]
                ch['E'] = [(keep if x == i else x, keep if y == i else y, r) for x, y, r in ch['E']]
                ch['E'] = [(min(x, y), max(x, y), r) for x, y, r in ch['E']]
                return
            seen.setdefault(v, i)
        raise E.Reject('no coincident vertices found to merge')
    muts.append(('two coincident vertices on the child core of Fig 22 identified', f24, 'T2'))

    def f25(a):
        ch = a[(23, 'output')]
        box = CLIP[23]
        for e, (x, y, r) in enumerate(ch['E']):
            if r == 'weld' and inside(ch['V'][x], box) and inside(ch['V'][y], box) and ch['V'][x] != ch['V'][y]:
                ch['E'][e] = (x, y, 'inherited')
                return
        raise E.Reject('no weld edge found')
    muts.append(('one attaching edge inside C of the output of Fig 23 given the inherited role', f25, 'T3'))

    def f26(a):
        ch = a[(21, 'output')]
        bands = [i for i, r in enumerate(ch['regions']) if r[0] == 'band']
        box = CLIP[21]
        for f, (r, sl) in enumerate(ch['F']):
            if r not in bands:
                continue
            pts = [ch['V'][o[1]] for o in face_cycle(ch, f)]
            if any(not (box[q][0] < p[q] < box[q][1]) for p in pts for q in range(3)):
                ch['F'][f] = ([b for b in bands if b != r][0], sl)
                return
        raise E.Reject('no exterior band face found')
    muts.append(('one band face outside C of the output of Fig 21 given to another page', f26, 'T4'))

    def f27(a):
        ch = a[(23, 'input')]
        b = [i for i, r in enumerate(ch['regions']) if r == ('band', 0, 'bright', 0)][0]
        d = [i for i, r in enumerate(ch['regions']) if r == ('band', 0, 'dark', 0)][0]
        ch['F'] = [((d if r == b else b if r == d else r), sl) for r, sl in ch['F']]
    muts.append(('bright and dark exchanged in the input chart of Fig 23', f27, 'T5'))
    rej = 0
    full = 0
    E.QUIET[0] = True
    try:
        for i, (name, fn, target) in enumerate(muts, 24):
            a = copy.deepcopy(base)
            try:
                fn(a)
                run_all(a, m, only=[target])
                E.say('fault %d NOT REJECTED by its target test %s: %s' % (i, target, name), force=True)
            except E.Reject as e:
                rej += 1
                E.say('fault %d REJECTED [%s] %s -- %s' % (i, target, name, str(e)[:160]), force=True)
            a = copy.deepcopy(base)
            try:
                fn(a)
                run_all(a, m)
                E.say('   fault %d NOT REJECTED by the full set of tests: %s' % (i, name), force=True)
            except E.Reject:
                full += 1
    finally:
        E.QUIET[0] = False
    say('tcharts.py: %d/%d planted faults rejected by their target test; %d/%d by the full set of tests'
        % (rej, len(muts), full, len(muts)))
    return rej, full, len(muts)
