# -*- coding: utf-8 -*-
"""Checks of a BPMN model before it is written: structure (every node connected, flows inside one pool)
and geometry (no overlapping shapes, nodes inside their lane, no line through a shape, line crossings)."""


from bpmn_lib import wrap


def _rect(n, pad=0):
    return (n.cx - n.w / 2 - pad, n.cy - n.h / 2 - pad, n.cx + n.w / 2 + pad, n.cy + n.h / 2 + pad)


def _hit(seg, r):
    (x0, y0), (x1, y1) = seg
    lx, hx, ly, hy = min(x0, x1), max(x0, x1), min(y0, y1), max(y0, y1)
    return hx > r[0] and lx < r[2] and hy > r[1] and ly < r[3]


def _segments(pts):
    return [(a, b) for a, b in zip(pts, pts[1:]) if a != b]


def _cross(s1, s2):
    """True when a horizontal and a vertical segment cross in their interior."""
    def split(s):
        (x0, y0), (x1, y1) = s
        return ('h', y0, min(x0, x1), max(x0, x1)) if abs(y0 - y1) < 0.6 else ('v', x0, min(y0, y1), max(y0, y1))
    a, b = split(s1), split(s2)
    if a[0] == b[0]:
        return False
    h, v = (a, b) if a[0] == 'h' else (b, a)
    return h[2] + 1 < v[1] < h[3] - 1 and v[2] + 1 < h[1] < v[3] - 1


def check_model(m):
    problems, nodes = [], list(m.nodes.values())
    lanes = {lid: (p, y, h) for p in m.pools for lid, _, y, h in p.lanes}
    pools = {p.proc: p for p in m.pools if p.proc}
    # structure
    for n in nodes:
        if n.kind in ('store', 'note'):
            continue
        if n.kind == 'start' and (n.incoming or not n.outgoing) or n.kind == 'end' and (n.outgoing or not n.incoming) \
                or n.kind not in ('start', 'end') and not (n.incoming and n.outgoing):
            problems.append('%s badly connected' % n.id)
        if n.category == 'task' and (len(n.incoming) > 1 or len(n.outgoing) > 1):
            problems.append('%s has an implicit gateway' % n.id)
        if n.category == 'gw' and len(n.outgoing) > 1:
            names = [f['name'] for f in m.seq if f['s'] is n]
            if n.kind == 'xor' and (not n.name or sorted(x or '' for x in names) != ['NO', 'YES']):
                problems.append('%s: unnamed split or branches %s' % (n.id, names))
    for f in m.seq:
        if f['s'].proc != f['t'].proc:
            problems.append('sequence flow %s leaves its pool' % f['id'])
    # geometry
    for i, a in enumerate(nodes):
        for b in nodes[i + 1:]:
            ra, rb = _rect(a), _rect(b)
            if ra[2] > rb[0] and rb[2] > ra[0] and ra[3] > rb[1] and rb[3] > ra[1]:
                problems.append('%s overlaps %s' % (a.id, b.id))
        r = _rect(a)
        if a.proc in pools:
            p = pools[a.proc]
            if r[0] < p.x + 30 or r[2] > p.x + p.w or r[1] < p.y or r[3] > p.y + p.h:
                problems.append('%s outside pool' % a.id)
        if a.lane in lanes:
            p, y, h = lanes[a.lane]
            if r[1] < y or r[3] > y + h:
                problems.append('%s outside lane' % a.id)
    lines = [(f['id'], {f['s'].id, f['t'].id}, f['pts']) for f in m.seq] + \
            [(f['id'], {f['s'], f['t']}, f['pts']) for f in m.msg]
    for lid, ends, pts in lines:
        for (x0, y0), (x1, y1) in _segments(pts):
            if abs(x0 - x1) > 0.6 and abs(y0 - y1) > 0.6:
                problems.append('%s is not orthogonal' % lid)
        for n in nodes:
            if n.id not in ends and any(_hit(s, _rect(n, -1)) for s in _segments(pts)):
                problems.append('%s runs through %s' % (lid, n.id))
    # labels of events, gateways and stores: inside the pool, not over shapes, lines or lane borders
    boxes = {n.id: b for n in nodes for b in [m._node_label_bounds(n)] if b}
    rect = {k: (x + 2, y + 1, x + w - 2, y + h - 1) for k, (x, y, w, h) in boxes.items()}
    for k, r in rect.items():
        n = m.nodes[k]
        if n.proc in pools:
            p = pools[n.proc]
            if r[0] < p.x + (60 if p.lanes else 30) or r[2] > p.x + p.w or r[1] < p.y or r[3] > p.y + p.h:
                problems.append('label of %s outside pool' % k)
            if any(r[1] < y < r[3] for _, _, y, _ in p.lanes):
                problems.append('label of %s on a lane border' % k)
        for o in nodes:
            ro = _rect(o)
            if r[2] > ro[0] and ro[2] > r[0] and r[3] > ro[1] and ro[3] > r[1]:
                problems.append('label of %s over %s' % (k, o.id))
        for j, r2 in rect.items():
            if j > k and r[2] > r2[0] and r2[2] > r[0] and r[3] > r2[1] and r2[3] > r[1]:
                problems.append('labels of %s and %s overlap' % (k, j))
        for lid, _, pts in lines + [(aid, None, q) for o in nodes for aid, _, q in o.data_out + o.data_in]:
            if any(_hit(s, r) for s in _segments(pts)):
                problems.append('label of %s on line %s' % (k, lid))
    for p in m.pools:
        for lid, name, _, h in p.lanes:
            if len(wrap(name, h - 2, 12)) > 2:
                problems.append('lane name %s needs more than two lines' % name)
    for f in m.msg:
        if f['name']:
            x, y, w, h = m._msg_label_bounds(f['pts'], f['name'])
            if f['lab']:
                x, y = f['lab'][0] - w / 2, f['lab'][1] - h / 2
            r = (x + 2, y + 1, x + w - 2, y + h - 1)
            for n in nodes:
                ro = _rect(n)
                if r[2] > ro[0] and ro[2] > r[0] and r[3] > ro[1] and ro[3] > r[1]:
                    problems.append('message label %s over %s' % (f['id'], n.id))
            for lid, _, pts in lines:
                if any(_hit(sg, r) for sg in _segments(pts)):
                    problems.append('message label %s on line %s' % (f['id'], lid))
    # black boxes must not overlap each other
    for i, a in enumerate(m.pools):
        for b in m.pools[i + 1:]:
            if a.x < b.x + b.w and b.x < a.x + a.w and a.y < b.y + b.h and b.y < a.y + a.h:
                problems.append('pools %s and %s overlap' % (a.id, b.id))
    crossings = [(l1[0], l2[0]) for i, l1 in enumerate(lines) for l2 in lines[i + 1:]
                 if any(_cross(a, b) for a in _segments(l1[2]) for b in _segments(l2[2]))]
    return problems, crossings
