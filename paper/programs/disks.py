"""Three further properties of the transverse disks (Appendix A of the paper).

  A. Frame independence: for every one of the eight signed frames of the copy shift (1,1,1), some child box of a
     full output of Fig. 21 (the front box under +t, or the copy's box under -t) receives a complete disk of the
     other layer in its midplane.
  B. Page uniformity: the 2x2 source block of every such disk (children of Fig. 21 and of the decorated outputs of
     Figs. 22 and 23) lies in one page: its four internal edges are ordinary, so every page deletion keeps the
     whole disk or none of it.
  C. Disk depth: in each recursive output the scaled plane x=8 of an old disk stays at distance at least 2 from
     the child core over three generations.
faults() plants five faults.  Standard library only."""
import copy
import itertools

import charts as E


def say(*a):
    E.say(*a)


def disk_sources(sq, core, t):
    """translated squares meeting the open padded box, with their untranslated keys"""
    lo, hi, ax = core
    box = E.box_from(lo, hi)
    tsq = E.translate(sq, t)
    hits = [k for k in tsq if E.square_meets_open_box(k, box)]
    back = []
    for k in hits:
        a, c, i, j = k
        o = [q for q in range(3) if q != a]
        back.append((a, c - t[a], i - t[o[0]], j - t[o[1]]))
    return hits, back


def test_orientation_independence(sq, cores, name):
    table = {}
    for t in itertools.product((1, -1), repeat=3):
        got = []
        for cname, core in cores.items():
            for sgn, who in ((1, 'front box'), (-1, 'copy box')):
                tt = tuple(sgn * v for v in t)
                r = E.disk_test(sq, core, tt, '%s-%s' % (name, cname))
                if r:
                    got.append((cname, who, tuple(r)))
        E.need(got, '%s: frame shift %r gives no disk in any child box' % (name, t))
        table[t] = got
    return table


def test_page_uniform(sq, core, t, name):
    hits, back = disk_sources(sq, core, t)
    if not hits:
        return None
    hues = {h for k in back for h in sq[k]}
    E.need(len(hues) == 1, '%s t=%r: disk source block has hues %r' % (name, t, sorted(hues)))
    a = back[0][0]
    c = back[0][1]
    o = [q for q in range(3) if q != a]
    i0 = min(k[2] for k in back)
    j0 = min(k[3] for k in back)
    centre = [0, 0, 0]
    centre[a] = c
    centre[o[0]] = i0 + 1
    centre[o[1]] = j0 + 1
    tab = E.edge_table(sq)
    for d in o:
        for off in (-1, 0):
            p = list(centre)
            p[d] += off
            e = (d, tuple(p))
            inc = tab.get(e, [])
            E.need(len(inc) == 2 and E.edge_type(inc) == 'ordinary' and len({h for _, h in inc}) == 1,
                   '%s t=%r: internal edge %r of the disk source block is %s (%d incident squares)'
                   % (name, t, e, E.edge_type(inc) if inc else 'empty', len(inc)))
    return sorted(hues)[0]


def compose_generations(m, gens=3):
    lo, hi, ax = m['core22']
    box = E.box_from(lo, hi)
    planes = [8 * 8 ** g for g in range(gens)]
    for fig in ('22', '23'):
        for x in planes:
            E.need(not (box[0][0] < x < box[0][1]), 'fig %s: old disk plane x=%d meets the child box' % (fig, x))
            E.need(x - hi[0] >= 2, 'fig %s: old disk plane x=%d within 2 of the child core' % (fig, x))
    return planes


def run(m):
    sq21 = E.unit_squares(m['21']['backing'] + m['21']['pink'])
    tab = test_orientation_independence(sq21, m['cores21'], 'Fig21')
    say('PASS A frame independence (Fig 21): every one of the 8 signed frames of the copy shift puts a complete'
        ' midplane disk of the other layer into a child box:')
    for t, got in sorted(tab.items()):
        say('      t=%r:' % (t,), '; '.join('%s %s %s' % g for g in got))
    n = 0
    for cname, core in m['cores21'].items():
        for t in itertools.product((1, -1), repeat=3):
            if test_page_uniform(sq21, core, t, 'Fig21-' + cname) is not None:
                n += 1
    for fig in ('22', '23'):
        sq = E.repaired_output(m, fig)
        for t in itertools.product((1, -1), repeat=3):
            if test_page_uniform(sq, m['core22'], t, 'Fig' + fig) is not None:
                n += 1
    say('PASS B page uniformity: %d disks (children of Fig 21 and of the decorated outputs of Figs 22/23, all'
        ' signed shifts); each source block is one hue with four ordinary internal edges, so every page mask'
        ' keeps the whole disk or none' % n)
    planes = compose_generations(m)
    say('PASS C disk depth: old disk planes x=%r (three generations) miss every successor child box by >= 2'
        % (planes,))
    return n


def baseline(m=None):
    run(m if m is not None else E.load_model())
    say('disks.py: ALL TESTS PASS')


def faults():
    base = E.load_model()
    muts = []

    def m16(m):
        m['21']['backing'] = list(m['21']['backing']) + [('brown', 0, (0, -4, -2), (0, -3, -1))]
    muts.append(('second hue on a disk source square (Fig 21)', m16))

    def m17(m):
        m['21']['pink'] = m['21']['pink'] + [('dark', 1, (0, -3, -1), (1, -3, 0))]
    muts.append(('seam through the centre of a disk source block (Fig 21)', m17))

    def m18(m):
        for part in ('backing', 'pink'):
            m['21'][part] = [r for r in m['21'][part] if r[1] == 1]
    muts.append(('no sheet normal to either long axis in Fig 21 (frame independence must fail)', m18))

    def m19(m):
        m['core22'] = ((6, -2, 0), (8, -2, 0), 0)
    muts.append(('decorated child core moved to touch the old disk plane', m19))

    def m20(m):
        m['cap'] = ('dark', 2, (0, -2, -2), (0, -2, -2))
    muts.append(('cap K omitted with a zero-area placeholder at legal residues (free-edge test)', m20))
    rej = 0
    E.QUIET[0] = True
    try:
        for i, (name, fn) in enumerate(muts, 18):
            m = copy.deepcopy(base)
            fn(m)
            try:
                if name.startswith('cap K omitted'):
                    E.run_all(m, only=['parity'])
                else:
                    run(m)
                E.say('fault %d NOT REJECTED: %s' % (i, name), force=True)
            except E.Reject as e:
                rej += 1
                E.say('fault %d REJECTED %s -- %s' % (i, name, str(e)[:160]), force=True)
    finally:
        E.QUIET[0] = False
    say('disks.py: %d/%d planted faults rejected' % (rej, len(muts)))
    return rej, len(muts)
