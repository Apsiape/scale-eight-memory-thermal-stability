"""A small PDF content-stream interpreter: every painted path of a figure with its colours, line width,
clipping rectangle and points in page coordinates.  Standard library only."""
import re
import zlib

import source


def raw_streams(data):
    objs = {}
    for m in re.finditer(rb'(\d+)\s+0\s+obj(.*?)endobj', data, re.S):
        body = m.group(2)
        s = body.find(b'stream')
        if s < 0:
            objs[int(m.group(1))] = (body, None)
            continue
        head = body[:s]
        start = s + 6
        if body[start:start + 2] == b'\r\n':
            start += 2
        elif body[start:start + 1] in (b'\n', b'\r'):
            start += 1
        end = body.rfind(b'endstream')
        raw = body[start:end]
        if b'FlateDecode' in head:
            raw = zlib.decompressobj().decompress(raw)
        objs[int(m.group(1))] = (head, raw)
    return objs


TOK = re.compile(rb'/[^\s/\[\]<>()%]+|\[|\]|<<|>>|\((?:\\.|[^\\)])*\)|<[0-9A-Fa-f\s]*>|[-+]?(?:\d+\.?\d*|\.\d+)'
                 rb'|[A-Za-z\'"*]+[0-9]?\*?|%[^\n]*')


def mat_mul(a, b):
    """a then b in the PDF row-vector convention: p' = p * a * b."""
    a0, a1, a2, a3, a4, a5 = a
    b0, b1, b2, b3, b4, b5 = b
    return (a0 * b0 + a1 * b2, a0 * b1 + a1 * b3, a2 * b0 + a3 * b2, a2 * b1 + a3 * b3,
            a4 * b0 + a5 * b2 + b4, a4 * b1 + a5 * b3 + b5)


def apply(m, x, y):
    return (m[0] * x + m[2] * y + m[4], m[1] * x + m[3] * y + m[5])


def interpret(content):
    st = {'ctm': (1, 0, 0, 1, 0, 0), 'fill': (0, 0, 0), 'stroke': (0, 0, 0), 'w': 1.0, 'clip': None, 'dash': None}
    stack = []
    ops = []
    path = []
    cur = None
    pending_clip = False
    stk = []
    tm = tlm = (1, 0, 0, 1, 0, 0)
    for t in TOK.findall(content):
        if t.startswith(b'%'):
            continue
        if re.fullmatch(rb'[-+]?(?:\d+\.?\d*|\.\d+)', t):
            stk.append(float(t))
            continue
        if t.startswith(b'/') or t in (b'[', b']', b'<<', b'>>') or t.startswith(b'(') or t.startswith(b'<'):
            stk.append(t)
            continue
        op = t.decode('latin-1')
        if op == 'q':
            stack.append(dict(st))
        elif op == 'Q':
            st = stack.pop()
        elif op == 'cm':
            st['ctm'] = mat_mul(tuple(stk[-6:]), st['ctm'])
        elif op == 'w':
            st['w'] = stk[-1]
        elif op == 'rg':
            st['fill'] = tuple(stk[-3:])
        elif op == 'RG':
            st['stroke'] = tuple(stk[-3:])
        elif op == 'g':
            st['fill'] = (stk[-1],) * 3
        elif op == 'G':
            st['stroke'] = (stk[-1],) * 3
        elif op == 'd':
            try:
                i = len(stk) - 1 - stk[::-1].index(b'[')
                arr = [v for v in stk[i + 1:] if isinstance(v, float)]
                st['dash'] = tuple(arr[:-1]) if arr else None
                if st['dash'] == ():
                    st['dash'] = None
            except ValueError:
                pass
        elif op == 'm':
            if cur:
                path.append(cur)
            cur = [apply(st['ctm'], stk[-2], stk[-1])]
        elif op in ('l', 'c', 'v', 'y'):
            cur.append(apply(st['ctm'], stk[-2], stk[-1]))
        elif op == 're':
            if cur:
                path.append(cur)
            x, y, w, h = stk[-4:]
            cur = [apply(st['ctm'], x, y), apply(st['ctm'], x + w, y), apply(st['ctm'], x + w, y + h),
                   apply(st['ctm'], x, y + h), apply(st['ctm'], x, y)]
        elif op == 'h':
            if cur:
                cur.append(cur[0])
        elif op in ('W', 'W*'):
            pending_clip = True
        elif op in ('f', 'F', 'f*', 'B', 'B*', 'b', 'b*', 'S', 's', 'n'):
            if cur:
                path.append(cur)
            cur = None
            if pending_clip:
                pts = [p for sub in path for p in sub]
                xs = [p[0] for p in pts]
                ys = [p[1] for p in pts]
                st['clip'] = (min(xs), min(ys), max(xs), max(ys))
                pending_clip = False
            if op != 'n':
                ops.append({'op': op, 'fill': st['fill'], 'stroke': st['stroke'], 'w': st['w'],
                            'clip': st['clip'], 'dash': st['dash'], 'paths': path})
            path = []
        elif op == 'Do':
            ops.append({'op': 'Do', 'name': stk[-1].decode('latin-1'), 'ctm': st['ctm'], 'clip': st['clip']})
        elif op == 'BT':
            tm = tlm = (1, 0, 0, 1, 0, 0)
        elif op in ('Td', 'TD'):
            tlm = mat_mul((1, 0, 0, 1, stk[-2], stk[-1]), tlm)
            tm = tlm
        elif op == 'Tm':
            tm = tlm = tuple(stk[-6:])
        elif op in ('Tj', 'TJ'):
            s = b''.join(x[1:-1] for x in stk if isinstance(x, bytes) and x.startswith(b'('))
            pos = apply(mat_mul(tm, st['ctm']), 0, 0)
            ops.append({'op': 'text', 'fill': st['fill'], 's': s.decode('latin-1'), 'pos': pos, 'clip': st['clip']})
        stk = []
    return ops


def figure_ops(name):
    """Painting operations of the largest content stream of figure/<name>."""
    objs = raw_streams(source.figure_bytes(name))
    best = max((v for v in objs.values() if v[1] is not None), key=lambda v: len(v[1]))
    return interpret(best[1])
