# -*- coding: utf-8 -*-
"""Automatic drawings of the mined models.

tree_model()   process tree of the Inductive Miner -> BPMN, block by block, so that lines never cross
map_model()    map-based model -> BPMN, with the tasks in the same rows as the normative workflow (4.1)
map_svg()      transition map with frequencies, like the map of Disco
"""
import collections
import math
from xml.sax.saxutils import escape

from bpmn_lib import Model
from collapsed import NEW, NEW_FILL
from mining import END, START, TAU, directly_follows

TW, TH, GW, GAP, VGAP, BY = 136, 88, 50, 30, 30, 28     # sizes of tasks and gateways, gaps, height of a bypass


# ---------------------------------------------------------------------------------------------
# Process tree
# ---------------------------------------------------------------------------------------------
def tree_model(tree, def_id, title, max_width=1300):
    m = Model(def_id, title)
    m.process('Process_' + def_id, title)
    count = collections.Counter()

    def rows_of(kids):
        """A long sequence is folded in rows."""
        rows, w = [[]], 0
        for k in kids:
            kw = measure(k)[0]
            if rows[-1] and w + GAP + kw > max_width:
                rows.append([])
                w = 0
            w += kw + (GAP if rows[-1] else 0)
            rows[-1].append(k)
        return rows

    def measure(t):
        """width, height above the entry line, height below it, exit line - entry line"""
        if t[0] == 'act':
            return TW, TH / 2, TH / 2, 0
        if t[0] == 'seq':
            rows, up0, y, low, width = rows_of(t[1]), None, 0, 0, 0
            for r, row in enumerate(rows):
                w, up, down, dy = -GAP, 0, 0, 0
                for k in row:
                    kw, ku, kd, kdy = measure(k)
                    w, up, down, dy = w + GAP + kw, max(up, ku - dy), max(down, kd + dy), dy + kdy
                if r:
                    y = low + 2 * VGAP + up
                else:
                    up0 = up
                width, low, y = max(width, w), y + down, y + dy
            return width + (2 * GAP if len(rows) > 1 else 0), up0, low, y
        if t[0] == 'loop':
            w, up, down, dy = measure(t[1][0])
            if t[1][1] == TAU:
                return w + 2 * (GW + GAP), up, down + BY, dy
            rw, ru, rd, _ = measure(t[1][1])
            return max(w, rw + 4 * GAP) + 2 * (GW + GAP), up, down + 2 * VGAP + ru + rd + BY, dy
        kids = [k for k in t[1] if k != TAU]
        w, up, down, dy = measure(kids[0])
        low = down
        for k in kids[1:]:
            kw, ku, kd, _ = measure(k)
            w, low = max(w, kw), low + VGAP + ku + kd
        return w + 2 * (GW + GAP), max(up, GW / 2) + (BY if TAU in t[1] else 0), low, dy

    def node(kind, name, x, y):
        count[kind] += 1
        nid = '%s%d' % (kind, count[kind])
        m.node(nid, kind, name, x, y, w=TW if kind == 'user' else None, h=TH if kind == 'user' else None)
        return nid

    def link(a, b, points=None):
        count['f'] += 1
        m.flow(a, b, points=points, fid='f%d' % count['f'])

    def port(nid, side):
        return m.nodes[nid].side(side)

    def place(t, x, y):
        """Draws t with its entry at (x, y) and returns (entry node, exit node, right edge)."""
        if t[0] == 'act':
            n = node('user', t[1], x + TW / 2, y)
            return n, n, x + TW
        w, up, down, dy = measure(t)
        if t[0] == 'seq':
            rows, first, last, low = rows_of(t[1]), None, None, y
            x0 = x + (GAP if len(rows) > 1 else 0)
            for r, row in enumerate(rows):
                cx, cum, h = x0, 0, [0, 0]
                for k in row:
                    _, ku, kd, kdy = measure(k)
                    h, cum = [max(h[0], ku - cum), max(h[1], kd + cum)], cum + kdy
                if r:
                    prev_low, y = low, low + 2 * VGAP + h[0]
                low = y + h[1]
                for i, k in enumerate(row):
                    a, b, right = place(k, cx, y)
                    if last and i:
                        link(last, a)
                    elif last:
                        (px, py), (qx, qy) = port(last, 'r'), port(a, 'l')
                        edge = x + w - 6
                        link(last, a, [(px, py), (edge, py), (edge, prev_low + VGAP), (x + 6, prev_low + VGAP), (x + 6, qy), (qx, qy)])
                    first, last = first or a, b
                    cx, y = right + GAP, y + measure(k)[3]
            return first, last, x + w
        xa, xb = x + GW / 2, x + w - GW / 2
        inner = x + GW + GAP
        if t[0] == 'loop':
            join = node('xor', '', xa, y)
            a, b, _ = place(t[1][0], inner, y)
            split = node('xor', '', xb, y + dy)
            link(join, a)
            link(b, split)
            _, _, d0, _ = measure(t[1][0])
            back = y + down - 6
            if t[1][1] == TAU:
                link(split, join, [port(split, 'b'), (xb, back), (xa, back), port(join, 'b')])
            else:
                _, ru, _, _ = measure(t[1][1])
                ry = y + d0 + 2 * VGAP + ru
                a, b, right = place(t[1][1], inner + 2 * GAP, ry)
                link(split, a, [port(split, 'b'), (xb, y + d0 + VGAP), (inner + GAP, y + d0 + VGAP), (inner + GAP, ry), port(a, 'l')])
                (px, py) = port(b, 'r')
                link(b, join, [(px, py), (right + GAP / 2, py), (right + GAP / 2, back), (xa, back), port(join, 'b')])
            return join, split, x + w
        kind = 'and' if t[0] == 'and' else 'xor'
        split, join = node(kind, '', xa, y), node(kind, '', xb, y + dy)
        if TAU in t[1]:
            top = y - up + 6
            link(split, join, [port(split, 't'), (xa, top), (xb, top), port(join, 't')])
        ky = y
        for i, k in enumerate([k for k in t[1] if k != TAU]):
            _, ku, kd, kdy = measure(k)
            if i:
                ky = low + VGAP + ku
            a, b, _ = place(k, inner, ky)
            low = ky + kd
            if i:
                link(split, a, [port(split, 'b'), (xa, ky), port(a, 'l')])
                link(b, join, [port(b, 'r'), (xb, ky + kdy), port(join, 'b')])
            else:
                link(split, a)
                link(b, join)
        return split, join, x + w

    _, up, _, _ = measure(tree)
    y0 = 40 + up
    m.node('start', 'start', START, 60, y0, label='bottom')
    a, b, right = place(tree, 60 + 18 + GAP, y0)
    m.node('end', 'end', END, right + GAP + 18, m.nodes[b].cy, label='bottom')
    link('start', a)
    link(b, 'end')
    return m


# ---------------------------------------------------------------------------------------------
# Map-based model
# ---------------------------------------------------------------------------------------------
def map_model(log, rows, def_id, title, new=()):
    """rows: three lists of activities. new: arcs (a, b) to highlight."""
    d, _, _ = directly_follows(log)
    m = Model(def_id, title)
    m.process('Process_' + def_id, title)
    grid = [rows[0], [START] + rows[1] + [END], rows[2]]
    row = {a: r for r, g in enumerate(grid) for a in g}
    pos = {a: i for g in grid for i, a in enumerate(g)}
    nin, nout = collections.Counter(b for _, b in d), collections.Counter(a for a, _ in d)

    def kind(a, b):
        """How the arc is drawn, and the gaps between the rows that it uses (gap r = above row r)."""
        ra, rb = row[a], row[b]
        if ra == rb and pos[b] == pos[a] + 1:
            return 'straight', []
        if ra == rb:
            return 'same', [ra + 1 if (pos[b] > pos[a]) == (ra == 2) else ra]
        if abs(ra - rb) == 1:
            return 'near', [max(ra, rb)]
        return 'far', [3 if ra == 2 else 1]

    users = collections.defaultdict(list)                       # gap -> targets, each one with its own track
    for a, b in sorted(d, key=lambda x: (row[x[1]], -pos[x[1]])):
        for g in kind(a, b)[1]:
            if b not in users[g]:
                users[g].append(b)
    STEP, PAD = 13, 24
    ys, y = [], 0
    for r in range(3):
        y += (TH / 2 if r else 0) + 2 * PAD + STEP * max(0, len(users[r]) - 1) + TH / 2
        ys.append(y)
    track = {(g, b): (ys[g] - TH / 2 - PAD - STEP * i if g < 3 else ys[2] + TH / 2 + PAD + STEP * i)
             for g in users for i, b in enumerate(users[g])}
    first, last = {}, {}
    for r, g in enumerate(grid):
        x = 90 + (150, 0, 172)[r]                               # different offsets, so that vertical lines do not overlap
        for a in g:
            if nin[a] > 1:
                first[a] = m.node('J%d%d' % (r, pos[a]), 'xor', '', x + 25, ys[r]).id
                x += 50 + 24
            k, w = ('start', 36) if a == START else ('end', 36) if a == END else ('user', TW)
            n = m.node('T%d%d' % (r, pos[a]), k, a, x + w / 2, ys[r], w=w if k == 'user' else None, h=TH if k == 'user' else None,
                       label=None if k == 'user' else 'bottom').id
            x += w + 24
            first.setdefault(a, n)
            last[a] = n
            if nin[a] > 1:
                m.flow(first[a], n)
            if nout[a] > 1:
                last[a] = m.node('S%d%d' % (r, pos[a]), 'xor', '', x + 25, ys[r]).id
                m.flow(n, last[a])
                x += 50 + 24
    left, mid = 30, m.nodes[last[START]].cx + 38
    for (a, b), _ in sorted(d.items(), key=lambda kv: (kv[0] in new, kv[0])):
        s, t = m.nodes[last[a]], m.nodes[first[b]]
        how, gaps = kind(a, b)
        color = NEW if (a, b) in new else None
        if how == 'straight':
            m.flow(s.id, t.id, color=color)
            continue
        g = gaps[0]
        ty = track[g, b]
        p = s.side('t' if ty < s.cy else 'b')
        if how == 'far':                                        # to the first task of a row, along a vertical line on the left
            bus = left if row[b] == 0 else mid
            pts = [p, (p[0], ty), (bus, ty), (bus, t.cy), t.side('l')]
        else:
            q = t.side('t' if ty < t.cy else 'b')
            pts = [p, (p[0], ty), (q[0], ty), q]
        m.flow(s.id, t.id, points=pts, color=color)
    return m


# ---------------------------------------------------------------------------------------------
# Transition map
# ---------------------------------------------------------------------------------------------
def map_svg(log, order, title, new=()):
    """Boxes from top to bottom in the order of the normative workflow, forward arcs on the right, backward arcs on the left."""
    d, _, _ = directly_follows(log)
    count = collections.Counter()
    for t, n in log.items():
        for a in t:
            count[a] += n
    order = [a for a in order if count[a]]
    idx = {a: i for i, a in enumerate(order)}
    BW, BH, STEP, CX, TOP = 460, 30, 48, 570, 66
    y = {a: TOP + i * STEP for i, a in enumerate(order)}
    W, H, big = 1190, TOP + len(order) * STEP + 6, max(d.values())
    out = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" width="%d" height="%d" font-family="Arial, Helvetica, sans-serif">' % (W, H, W, H), '<defs>']
    for k, c in (('n', '#5B43A8'), ('v', NEW)):
        out.append('<marker id="m%s" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="11" markerHeight="11" markerUnits="userSpaceOnUse" '
                   'orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="%s"/></marker>' % (k, c))
    out += ['</defs>', '<rect width="%d" height="%d" fill="#FFFFFF"/>' % (W, H),
            '<text x="20" y="28" font-size="17" font-weight="bold" fill="#14213D">%s</text>' % escape(title),
            '<text x="20" y="47" font-size="12" fill="#525D74">Box: activity and how many times it happens. Arrow: how many times the second '
            'activity directly follows the first.%s</text>' % (' Orange: not possible in the normative model.' if new else '')]
    xr, xl = CX + BW / 2, CX - BW / 2
    texts = []
    for (a, b), n in sorted(d.items(), key=lambda kv: (kv[0] in new, kv[1])):
        c, mk = (NEW, 'v') if (a, b) in new else ('#5B43A8', 'n')
        w = 1.2 + 4.8 * math.log(1 + n) / math.log(1 + big)
        ia, ib = idx[a], idx[b]
        if ib == ia + 1:
            out.append('<line x1="%d" y1="%d" x2="%d" y2="%d" stroke="%s" stroke-width="%.1f" marker-end="url(#m%s)"/>' % (CX, y[a] + BH, CX, y[b] - 1, c, w, mk))
            texts.append((CX + 8, (y[a] + BH + y[b]) / 2 + 4, 'start', n, c))
            continue
        side = 1 if ib > ia else -1
        x0, ya, yb = (xr if side > 0 else xl), y[a] + BH / 2 + 5, y[b] + BH / 2 - 5
        off = 40 + 21 * max(1, abs(ib - ia))
        if ia == ib:
            ya, yb = y[a] + BH - 6, y[a] + 6
        out.append('<path d="M%d,%d C %d,%d %d,%d %d,%d" fill="none" stroke="%s" stroke-opacity="0.8" stroke-width="%.1f" marker-end="url(#m%s)"/>'
                   % (x0, ya, x0 + side * off, ya, x0 + side * off, yb, x0 + side * 2, yb, c, w, mk))
        texts.append((x0 + side * (off * 0.75 + 5), (ya + yb) / 2 + 4, 'start' if side > 0 else 'end', n, c))
    for x, ty, anchor, n, c in texts:
        out.append('<text x="%.0f" y="%.0f" font-size="11.5" font-weight="bold" fill="%s" text-anchor="%s" stroke="#FFFFFF" stroke-width="3" '
                   'paint-order="stroke">%d</text>' % (x, ty, c if c == NEW else '#14213D', anchor, n))
    for a in order:
        fill = {START: '#E7F4EC', END: '#FCEDED'}.get(a, '#F0ECFA')
        out.append('<rect x="%d" y="%d" width="%d" height="%d" rx="%d" fill="%s" stroke="#14213D" stroke-width="1.2"/>'
                   % (xl, y[a], BW, BH, 15 if a in (START, END) else 6, fill))
        out.append('<text x="%d" y="%d" font-size="12" fill="#14213D">%s</text>' % (xl + 12, y[a] + 20, escape(a)))
        out.append('<text x="%d" y="%d" font-size="12" font-weight="bold" fill="#14213D" text-anchor="end">%d</text>' % (xr - 12, y[a] + 20, count[a]))
    out.append('</svg>')
    return '\n'.join(out)
