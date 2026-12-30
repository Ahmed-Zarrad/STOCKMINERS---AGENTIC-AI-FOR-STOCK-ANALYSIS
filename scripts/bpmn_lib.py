# -*- coding: utf-8 -*-
"""Small BPMN 2.0 writer (model + diagram interchange) for the StockMiners project.

The generated files open in Signavio, Camunda Modeler, bpmn.io and BIMP.
Coordinates are given explicitly by the model definitions in models.py.
"""
from xml.sax.saxutils import escape, quoteattr

TASK_TAG = {'task': 'task', 'user': 'userTask', 'script': 'scriptTask', 'send': 'sendTask',
            'receive': 'receiveTask', 'rule': 'businessRuleTask', 'service': 'serviceTask',
            'manual': 'manualTask'}
EVENT_TAG = {'start': 'startEvent', 'end': 'endEvent', 'catch': 'intermediateCatchEvent',
             'throw': 'intermediateThrowEvent'}
GW_TAG = {'xor': 'exclusiveGateway', 'and': 'parallelGateway', 'or': 'inclusiveGateway'}
SIZE = {'task': (120, 80), 'event': (36, 36), 'gw': (50, 50), 'store': (50, 50), 'note': (190, 70)}
EVENT_DEF = {'message': 'messageEventDefinition', 'timer': 'timerEventDefinition',
             'terminate': 'terminateEventDefinition', 'signal': 'signalEventDefinition'}


try:  # real text widths, so that labels never touch lines or borders
    from PIL import ImageFont
    _ARIAL = ImageFont.truetype('arial.ttf', 100)

    def text_width(text, size):
        return _ARIAL.getlength(text) * size / 100
except Exception:  # no PIL or no Arial: a good estimate for capital letters
    def text_width(text, size):
        return 0.68 * size * len(text)

LABEL_SIZE, LABEL_WIDTH = 10.5, 90   # bpmn-js wraps the labels of events and gateways at 90 px


def wrap(text, width=LABEL_WIDTH, size=LABEL_SIZE):
    """Greedy word wrap, the way bpmn-js does it."""
    lines = ['']
    for word in text.split():
        trial = (lines[-1] + ' ' + word).strip()
        if lines[-1] and text_width(trial, size) > width:
            lines.append(word)
        else:
            lines[-1] = trial
    return lines


def qa(v):
    return quoteattr(str(v))


def num(v):
    v = round(float(v), 1)
    return str(int(v)) if v == int(v) else str(v)


class Node:
    def __init__(self, nid, kind, name, cx, cy, proc=None, lane=None, event=None, marker=None,
                 w=None, h=None, label=None):
        self.id, self.kind, self.name, self.cx, self.cy = nid, kind, name, cx, cy
        self.proc, self.lane, self.event, self.marker = proc, lane, event, marker
        self.label = label  # side of the external label: top / bottom / left / right (None = automatic)
        self.fill = self.stroke = None  # shape colours (used by the heatmaps)
        dw, dh = (140, 90) if kind == 'user' else SIZE[self.category]
        self.w, self.h = (w or dw), (h or dh)
        self.incoming, self.outgoing = [], []
        self.data_out, self.data_in = [], []

    @property
    def category(self):
        if self.kind in TASK_TAG:
            return 'task'
        if self.kind in EVENT_TAG:
            return 'event'
        if self.kind in GW_TAG:
            return 'gw'
        return self.kind

    def side(self, s):
        return {'l': (self.cx - self.w / 2, self.cy), 'r': (self.cx + self.w / 2, self.cy),
                't': (self.cx, self.cy - self.h / 2), 'b': (self.cx, self.cy + self.h / 2)}[s]


class Pool:
    def __init__(self, pid, name, x, y, w, h, blackbox=False):
        self.id, self.name, self.x, self.y, self.w, self.h = pid, name, x, y, w, h
        self.blackbox = blackbox
        self.proc = None if blackbox else 'Process_' + pid
        self.lanes = []

    def lane(self, lid, name, y, h):
        self.lanes.append((lid, name, y, h))
        return self


def route(s, t, mode='h', via=None):
    """Orthogonal waypoints from node s to node t."""
    if mode == 'h':
        p = s.side('r') if t.cx >= s.cx else s.side('l')
        q = t.side('l') if t.cx >= s.cx else t.side('r')
        return [p, (q[0], p[1])]
    if mode == 'v':
        p = s.side('b') if t.cy > s.cy else s.side('t')
        q = t.side('t') if t.cy > s.cy else t.side('b')
        return [p, (p[0], q[1])]
    if mode == 'hv':
        p = s.side('r') if t.cx > s.cx else s.side('l')
        q = t.side('t') if t.cy > s.cy else t.side('b')
        return [p, (q[0], p[1]), q]
    if mode == 'vh':
        p = s.side('b') if t.cy > s.cy else s.side('t')
        q = t.side('l') if t.cx > s.cx else t.side('r')
        return [p, (p[0], q[1]), q]
    if mode == 'hvh':
        p, q = s.side('r'), t.side('l')
        mx = via if via is not None else (p[0] + q[0]) / 2
        return [p, (mx, p[1]), (mx, q[1]), q]
    if mode == 'loop':  # leave vertically, travel at y=via, enter vertically
        p = s.side('t') if via < s.cy else s.side('b')
        q = t.side('t') if via < t.cy else t.side('b')
        return [p, (p[0], via), (q[0], via), q]
    raise ValueError(mode)


class Model:
    def __init__(self, def_id, name):
        self.def_id, self.name = def_id, name
        self.pools, self.nodes, self.order = [], {}, []
        self.seq, self.msg, self.assoc = [], [], []
        self.single = None  # (process id, process name) for models without pools

    # ---------- building ----------
    def pool(self, pid, name, x, y, w, h, blackbox=False):
        p = Pool(pid, name, x, y, w, h, blackbox)
        self.pools.append(p)
        return p

    def process(self, proc_id, name):
        self.single = (proc_id, name)

    def _proc_of(self, pool):
        if pool is None:
            return self.single[0]
        return pool.proc

    def node(self, nid, kind, name, cx, cy, pool=None, lane=None, **kw):
        n = Node(nid, kind, name, cx, cy, proc=self._proc_of(pool), lane=lane, **kw)
        self.nodes[nid] = n
        self.order.append(nid)
        return n

    def row(self, y, x, items, gap=50, pool=None, lane=None):
        """Place nodes from left to right with a constant gap; x is the left edge of the first node.
        item = (id, kind, name) or (id, kind, name, options), options: dx (extra gap before), y, lane, w, h, label..."""
        for it in items:
            nid, kind, name = it[:3]
            opt = dict(it[3]) if len(it) > 3 else {}
            x += opt.pop('dx', 0)
            cy, ln = opt.pop('y', y), opt.pop('lane', lane)
            w = opt.get('w') or (140 if kind == 'user' else SIZE['task' if kind in TASK_TAG else
                                                               'event' if kind in EVENT_TAG else 'gw'][0])
            self.node(nid, kind, name, x + w / 2, cy, pool, ln, **opt)
            x += w + gap
        return x

    def x(self, nid):
        return self.nodes[nid].cx

    def flow(self, s, t, name=None, mode='h', via=None, points=None, fid=None, color=None):
        s, t = self.nodes[s], self.nodes[t]
        fid = fid or 'Flow_%s__%s' % (s.id, t.id)
        pts = points or route(s, t, mode, via)
        self.seq.append({'id': fid, 's': s, 't': t, 'name': name, 'pts': pts, 'color': color})
        s.outgoing.append(fid)
        t.incoming.append(fid)
        return fid

    def message(self, s, t, name=None, points=None, x=None, mid=None, fid=None, lab=None):
        """Message flow; s and t are node ids or pool ids (black boxes). lab = centre of the label (optional)."""
        pools = {p.id: p for p in self.pools}
        src = self.nodes.get(s) or pools[s]
        dst = self.nodes.get(t) or pools[t]
        if points is None:
            sx = x if x is not None else (src.cx if isinstance(src, Node) else dst.cx)
            tx = x if x is not None else (dst.cx if isinstance(dst, Node) else sx)
            s_mid = src.cy if isinstance(src, Node) else src.y + src.h / 2
            t_mid = dst.cy if isinstance(dst, Node) else dst.y + dst.h / 2
            down = t_mid > s_mid
            if isinstance(src, Node):
                sy = src.side('b')[1] if down else src.side('t')[1]
            else:
                sy = src.y + src.h if down else src.y
            if isinstance(dst, Node):
                ty = dst.side('t')[1] if down else dst.side('b')[1]
            else:
                ty = dst.y if down else dst.y + dst.h
            if abs(sx - tx) < 0.5:
                points = [(sx, sy), (tx, ty)]
            else:
                my = mid if mid is not None else (sy + ty) / 2
                points = [(sx, sy), (sx, my), (tx, my), (tx, ty)]
        fid = fid or 'Msg_%s__%s' % (s, t)
        self.msg.append({'id': fid, 's': s, 't': t, 'name': name, 'pts': points, 'lab': lab})
        return fid

    def store(self, sid, name, cx, cy, pool=None, label=None):
        return self.node(sid, 'store', name, cx, cy, pool=pool, label=label)

    def note(self, nid, text, cx, cy, pool=None, w=None, h=None):
        return self.node(nid, 'note', text, cx, cy, pool=pool, w=w, h=h)

    def writes(self, task, store, points=None):
        t, s = self.nodes[task], self.nodes[store]
        aid = 'DOA_%s__%s' % (task, store)
        pts = points or [t.side('b') if s.cy > t.cy else t.side('t'),
                         s.side('t') if s.cy > t.cy else s.side('b')]
        t.data_out.append((aid, store, pts))

    def reads(self, store, task, points=None):
        t, s = self.nodes[task], self.nodes[store]
        aid = 'DIA_%s__%s' % (store, task)
        pts = points or [s.side('t') if t.cy < s.cy else s.side('b'),
                         t.side('b') if t.cy < s.cy else t.side('t')]
        t.data_in.append((aid, store, pts))

    def annotate(self, task, note, points=None):
        t, n = self.nodes[task], self.nodes[note]
        pts = points or [t.side('t') if n.cy < t.cy else t.side('b'),
                         (t.cx, n.cy + n.h / 2) if n.cy < t.cy else (t.cx, n.cy - n.h / 2)]
        self.assoc.append({'id': 'Assoc_%s__%s' % (task, note), 's': t, 't': n, 'pts': pts})

    # ---------- serialisation ----------
    def _node_xml(self, n, ind):
        if n.kind == 'store':
            return ['%s<dataStoreReference id=%s name=%s/>' % (ind, qa(n.id), qa(n.name))]
        if n.kind == 'note':
            return ['%s<textAnnotation id=%s><text>%s</text></textAnnotation>' % (ind, qa(n.id), escape(n.name))]
        if n.category == 'task':
            tag = TASK_TAG[n.kind]
        elif n.category == 'event':
            tag = EVENT_TAG[n.kind]
        else:
            tag = GW_TAG[n.kind]
        extra = ''
        if n.category == 'gw':
            d = 'Diverging' if len(n.outgoing) > 1 else ('Converging' if len(n.incoming) > 1 else 'Unspecified')
            extra = ' gatewayDirection=%s' % qa(d)
        out = ['%s<%s id=%s name=%s%s>' % (ind, tag, qa(n.id), qa(n.name), extra)]
        for f in n.incoming:
            out.append('%s  <incoming>%s</incoming>' % (ind, f))
        for f in n.outgoing:
            out.append('%s  <outgoing>%s</outgoing>' % (ind, f))
        if n.category == 'task':
            for aid, store, _ in n.data_in:
                out.append('%s  <property id=%s name="__targetRef_placeholder"/>' % (ind, qa('Prop_' + aid)))
            for aid, store, _ in n.data_in:
                out.append('%s  <dataInputAssociation id=%s><sourceRef>%s</sourceRef><targetRef>%s</targetRef></dataInputAssociation>'
                           % (ind, qa(aid), store, 'Prop_' + aid))
            for aid, store, _ in n.data_out:
                out.append('%s  <dataOutputAssociation id=%s><targetRef>%s</targetRef></dataOutputAssociation>'
                           % (ind, qa(aid), store))
            if n.marker == 'mi_seq':
                out.append('%s  <multiInstanceLoopCharacteristics isSequential="true"/>' % ind)
            elif n.marker == 'mi_par':
                out.append('%s  <multiInstanceLoopCharacteristics isSequential="false"/>' % ind)
            elif n.marker == 'loop':
                out.append('%s  <standardLoopCharacteristics/>' % ind)
        if n.category == 'event' and n.event:
            out.append('%s  <%s id=%s/>' % (ind, EVENT_DEF[n.event], qa('Def_' + n.id)))
        out.append('%s</%s>' % (ind, tag))
        return out

    def _process_xml(self, proc_id, name, lanes, ind='  '):
        nodes = [self.nodes[i] for i in self.order if self.nodes[i].proc == proc_id]
        ids = {n.id for n in nodes}
        out = ['%s<process id=%s name=%s isExecutable="false">' % (ind, qa(proc_id), qa(name))]
        if lanes:
            out.append('%s  <laneSet id=%s>' % (ind, qa('LaneSet_' + proc_id)))
            for lid, lname, _, _ in lanes:
                out.append('%s    <lane id=%s name=%s>' % (ind, qa(lid), qa(lname)))
                for n in nodes:
                    if n.lane == lid and n.kind not in ('store', 'note'):
                        out.append('%s      <flowNodeRef>%s</flowNodeRef>' % (ind, n.id))
                out.append('%s    </lane>' % ind)
            out.append('%s  </laneSet>' % ind)
        for n in nodes:
            if n.kind != 'note':
                out += self._node_xml(n, ind + '  ')
        for f in self.seq:
            if f['s'].id in ids:
                nm = ' name=%s' % qa(f['name']) if f['name'] else ''
                out.append('%s  <sequenceFlow id=%s%s sourceRef=%s targetRef=%s/>'
                           % (ind, qa(f['id']), nm, qa(f['s'].id), qa(f['t'].id)))
        for n in nodes:                    # the BPMN schema wants the notes after the sequence flows
            if n.kind == 'note':
                out += self._node_xml(n, ind + '  ')
        for a_ in self.assoc:
            if a_['s'].id in ids:
                out.append('%s  <association id=%s sourceRef=%s targetRef=%s associationDirection="None"/>'
                           % (ind, qa(a_['id']), qa(a_['s'].id), qa(a_['t'].id)))
        out.append('%s</process>' % ind)
        return out

    @staticmethod
    def _wps(pts, ind):
        return ['%s<omgdi:waypoint x="%s" y="%s"/>' % (ind, num(x), num(y)) for x, y in pts]

    @staticmethod
    def _label_bounds(pts, name):
        (x0, y0), (x1, y1) = pts[0], pts[1]
        w = max(24, 7 * len(name))
        if abs(y1 - y0) < 1:   # horizontal first segment
            return (x0 + 6 if x1 > x0 else x0 - 6 - w, y0 - 18, w, 14)
        return (x0 + 6, y0 + (4 if y1 > y0 else -18), w, 14)

    def _msg_label_bounds(self, pts, name):
        """Label beside the longest segment of a message flow, clear of the pool and lane borders it crosses.

        Width is capped at 90 px because bpmn-js wraps external labels at that width.
        """
        best = max(range(len(pts) - 1), key=lambda i: abs(pts[i + 1][0] - pts[i][0]) + abs(pts[i + 1][1] - pts[i][1]))
        (x0, y0), (x1, y1) = pts[best], pts[best + 1]
        w = min(90, max(40, 6.2 * len(name)))
        lines = max(1, -(-int(6.2 * len(name)) // int(w)))
        h = 13 * lines
        if abs(x1 - x0) < 1:   # vertical segment: centre on its longest stretch between borders
            lo, hi = sorted((y0, y1))
            borders = {y for p in self.pools for y in [p.y, p.y + p.h] + [ly + lh for _, _, ly, lh in p.lanes]}
            cuts = sorted({lo, hi} | {y for y in borders if lo < y < hi})
            a, b = max(zip(cuts, cuts[1:]), key=lambda ab: ab[1] - ab[0])
            return (x0 + 7, (a + b) / 2 - h / 2, w, h)
        return ((x0 + x1) / 2 - w / 2, y0 - h - 4, w, h)

    def _occupied_sides(self, n):
        """Sides of node n where a flow, message or association is attached."""
        pts = []
        for f in self.seq:
            if f['s'] is n:
                pts.append(f['pts'][0])
            if f['t'] is n:
                pts.append(f['pts'][-1])
        for m_ in self.msg:
            if m_['s'] == n.id:
                pts.append(m_['pts'][0])
            if m_['t'] == n.id:
                pts.append(m_['pts'][-1])
        for other in self.nodes.values():
            for _, store, p in other.data_out + other.data_in:
                if store == n.id:
                    pts += [p[0], p[-1]]
        for a_ in self.assoc:
            if a_['s'] is n:
                pts.append(a_['pts'][0])
            if a_['t'] is n:
                pts.append(a_['pts'][-1])
        sides = set()
        for x, y in pts:
            if y >= n.cy + n.h / 2 - 1:
                sides.add('bottom')
            elif y <= n.cy - n.h / 2 + 1:
                sides.add('top')
            elif x >= n.cx + n.w / 2 - 1:
                sides.add('right')
            elif x <= n.cx - n.w / 2 + 1:
                sides.add('left')
        return sides

    def _node_label_bounds(self, n):
        if n.category not in ('event', 'gw', 'store') or not n.name:
            return None
        side = n.label
        if side is None:
            busy = self._occupied_sides(n)
            side = next((s for s in ('bottom', 'top', 'right', 'left') if s not in busy), 'bottom')
        lines = wrap(n.name)
        w, h = max(text_width(ln, LABEL_SIZE) for ln in lines), 12.6 * len(lines)
        if side == 'top':
            return (n.cx - w / 2, n.cy - n.h / 2 - 5 - h, w, h)
        if side == 'bottom':
            return (n.cx - w / 2, n.cy + n.h / 2 + 5, w, h)
        if side == 'left':
            return (n.cx - n.w / 2 - 8 - w, n.cy - h / 2, w, h)
        return (n.cx + n.w / 2 + 8, n.cy - h / 2, w, h)

    def xml(self, qbp=None):
        head = ['<?xml version="1.0" encoding="UTF-8"?>',
                '<definitions xmlns="http://www.omg.org/spec/BPMN/20100524/MODEL" '
                'xmlns:bpmndi="http://www.omg.org/spec/BPMN/20100524/DI" '
                'xmlns:omgdc="http://www.omg.org/spec/DD/20100524/DC" '
                'xmlns:omgdi="http://www.omg.org/spec/DD/20100524/DI" '
                'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" '
                'xmlns:bioc="http://bpmn.io/schema/bpmn/biocolor/1.0"'
                + (' xmlns:qbp="http://www.qbp-simulator.com/Schema201212"' if qbp else '') +
                ' id=%s targetNamespace="urn:stockminers" exporter="StockMiners build scripts" exporterVersion="1.0">'
                % qa(self.def_id)]
        body = []
        if self.pools:
            collab = 'Collab_' + self.def_id
            body.append('  <collaboration id=%s>' % qa(collab))
            for p in self.pools:
                pr = ' processRef=%s' % qa(p.proc) if p.proc else ''
                body.append('    <participant id=%s name=%s%s/>' % (qa(p.id), qa(p.name), pr))
            for m in self.msg:
                nm = ' name=%s' % qa(m['name']) if m['name'] else ''
                body.append('    <messageFlow id=%s%s sourceRef=%s targetRef=%s/>' % (qa(m['id']), nm, qa(m['s']), qa(m['t'])))
            body.append('  </collaboration>')
            for p in self.pools:
                if p.proc:
                    body += self._process_xml(p.proc, p.name, p.lanes)
            plane_ref = collab
        else:
            body += self._process_xml(self.single[0], self.single[1], [])
            plane_ref = self.single[0]
        di = ['  <bpmndi:BPMNDiagram id=%s name=%s>' % (qa('Diagram_' + self.def_id), qa(self.name)),
              '    <bpmndi:BPMNPlane id=%s bpmnElement=%s>' % (qa('Plane_' + self.def_id), qa(plane_ref))]
        ind = '      '
        for p in self.pools:
            di.append('%s<bpmndi:BPMNShape id=%s bpmnElement=%s isHorizontal="true"><omgdc:Bounds x="%s" y="%s" width="%s" height="%s"/></bpmndi:BPMNShape>'
                      % (ind, qa('DI_' + p.id), qa(p.id), num(p.x), num(p.y), num(p.w), num(p.h)))
            for lid, _, ly, lh in p.lanes:
                di.append('%s<bpmndi:BPMNShape id=%s bpmnElement=%s isHorizontal="true"><omgdc:Bounds x="%s" y="%s" width="%s" height="%s"/></bpmndi:BPMNShape>'
                          % (ind, qa('DI_' + lid), qa(lid), num(p.x + 30), num(ly), num(p.w - 30), num(lh)))
        for i in self.order:
            n = self.nodes[i]
            mv = ' isMarkerVisible="true"' if n.kind == 'xor' else ''
            if n.fill:
                mv += ' bioc:fill="%s" bioc:stroke="%s"' % (n.fill, n.stroke or '#172033')
            lb = self._node_label_bounds(n)
            lbl = ('<bpmndi:BPMNLabel><omgdc:Bounds x="%s" y="%s" width="%s" height="%s"/></bpmndi:BPMNLabel>'
                   % tuple(num(v) for v in lb)) if lb else ''
            di.append('%s<bpmndi:BPMNShape id=%s bpmnElement=%s%s><omgdc:Bounds x="%s" y="%s" width="%s" height="%s"/>%s</bpmndi:BPMNShape>'
                      % (ind, qa('DI_' + n.id), qa(n.id), mv, num(n.cx - n.w / 2), num(n.cy - n.h / 2), num(n.w), num(n.h), lbl))
        for f in self.seq:
            tint = ' bioc:stroke="%s"' % f['color'] if f['color'] else ''
            di.append('%s<bpmndi:BPMNEdge id=%s bpmnElement=%s%s>' % (ind, qa('DI_' + f['id']), qa(f['id']), tint))
            di += self._wps(f['pts'], ind + '  ')
            if f['name']:
                x, y, w, h = self._label_bounds(f['pts'], f['name'])
                di.append('%s  <bpmndi:BPMNLabel><omgdc:Bounds x="%s" y="%s" width="%s" height="%s"/></bpmndi:BPMNLabel>'
                          % (ind, num(x), num(y), num(w), num(h)))
            di.append('%s</bpmndi:BPMNEdge>' % ind)
        for m in self.msg:
            di.append('%s<bpmndi:BPMNEdge id=%s bpmnElement=%s>' % (ind, qa('DI_' + m['id']), qa(m['id'])))
            di += self._wps(m['pts'], ind + '  ')
            if m['name']:
                x, y, w, h = self._msg_label_bounds(m['pts'], m['name'])
                if m['lab']:
                    x, y = m['lab'][0] - w / 2, m['lab'][1] - h / 2
                di.append('%s  <bpmndi:BPMNLabel><omgdc:Bounds x="%s" y="%s" width="%s" height="%s"/></bpmndi:BPMNLabel>'
                          % (ind, num(x), num(y), num(w), num(h)))
            di.append('%s</bpmndi:BPMNEdge>' % ind)
        for i in self.order:
            n = self.nodes[i]
            for aid, _, pts in n.data_out + n.data_in:
                di.append('%s<bpmndi:BPMNEdge id=%s bpmnElement=%s>' % (ind, qa('DI_' + aid), qa(aid)))
                di += self._wps(pts, ind + '  ')
                di.append('%s</bpmndi:BPMNEdge>' % ind)
        for a_ in self.assoc:
            di.append('%s<bpmndi:BPMNEdge id=%s bpmnElement=%s>' % (ind, qa('DI_' + a_['id']), qa(a_['id'])))
            di += self._wps(a_['pts'], ind + '  ')
            di.append('%s</bpmndi:BPMNEdge>' % ind)
        di += ['    </bpmndi:BPMNPlane>', '  </bpmndi:BPMNDiagram>']
        tail = [qbp] if qbp else []
        return '\n'.join(head + body + di + tail + ['</definitions>']) + '\n'


# ---------------------------------------------------------------------------------------------
# BIMP (QBP) simulation block, in the same layout BIMP itself writes
# ---------------------------------------------------------------------------------------------
def dist_xml(tag, d):
    """d = ('FIXED', mean) | ('UNIFORM', lo, hi) | ('NORMAL', mean, sd) | ('EXPONENTIAL', mean)."""
    kind = d[0]
    if kind == 'FIXED':
        mean, a1, a2 = d[1], 'NaN', 'NaN'
    elif kind == 'UNIFORM':
        mean, a1, a2 = 'NaN', d[1], d[2]
    elif kind == 'NORMAL':
        mean, a1, a2 = d[1], d[2], 'NaN'
    elif kind == 'EXPONENTIAL':
        mean, a1, a2 = 'NaN', d[1], 'NaN'
    else:
        raise ValueError(kind)
    return ('<qbp:%s type="%s" mean="%s" arg1="%s" arg2="%s"><qbp:timeUnit>seconds</qbp:timeUnit></qbp:%s>'
            % (tag, kind, mean, a1, a2, tag))


def qbp_xml(sim_id, instances, start, arrival, resources, elements, flows, currency='EUR'):
    """resources: list of (rid, name, amount, cost_per_hour); elements: list of (element_id, dist, rid, fixed_cost);
    flows: list of (flow_id, probability)."""
    out = ['<qbp:processSimulationInfo id=%s processInstances="%d" startDateTime=%s currency=%s>'
           % (qa(sim_id), instances, qa(start), qa(currency)), dist_xml('arrivalRateDistribution', arrival),
           '<qbp:timetables><qbp:timetable id="QBP_DEFAULT_TIMETABLE" default="true" name="Default"><qbp:rules>'
           '<qbp:rule fromTime="00:00:00.000+00:00" toTime="23:59:59.999+00:00" fromWeekDay="MONDAY" toWeekDay="SUNDAY"/>'
           '</qbp:rules></qbp:timetable><qbp:timetable id="QBP_247_TIMETABLE" default="false" name="24/7"><qbp:rules>'
           '<qbp:rule fromTime="00:00:00.000+00:00" toTime="23:59:59.999+00:00" fromWeekDay="MONDAY" toWeekDay="SUNDAY"/>'
           '</qbp:rules></qbp:timetable></qbp:timetables>', '<qbp:resources>']
    for rid, name, amount, cph in resources:
        out.append('<qbp:resource id=%s name=%s totalAmount="%d" costPerHour="%s" timetableId="QBP_247_TIMETABLE"/>'
                   % (qa(rid), qa(name), amount, cph))
    out.append('</qbp:resources><qbp:elements>')
    for eid, d, rid, fixed in elements:
        fc = ' fixedCost="%s"' % fixed if fixed else ''
        out.append('<qbp:element id=%s elementId=%s%s>%s<qbp:resourceIds><qbp:resourceId>%s</qbp:resourceId></qbp:resourceIds></qbp:element>'
                   % (qa('qbp_' + eid), qa(eid), fc, dist_xml('durationDistribution', d), rid))
    out.append('</qbp:elements><qbp:sequenceFlows>')
    for fid, p in flows:
        out.append('<qbp:sequenceFlow elementId=%s executionProbability="%s"/>' % (qa(fid), p))
    out.append('</qbp:sequenceFlows><qbp:statsOptions/></qbp:processSimulationInfo>')
    return ''.join(out)
