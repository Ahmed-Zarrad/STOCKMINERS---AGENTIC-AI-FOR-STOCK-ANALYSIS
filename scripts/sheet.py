# -*- coding: utf-8 -*-
"""A drawing sheet that is described once and written twice: as an editable draw.io page and as an SVG picture.
Colours of the presentation: Administrator purple, agents green, modules blue, classification red, risk orange, memory yellow."""
import base64
from xml.sax.saxutils import escape, quoteattr

from bpmn_lib import text_width

INK, MUTED, LINE, PAPER = '#14213D', '#5A6478', '#C9CFDB', '#FFFFFF'
PURPLE, PURPLE_SOFT, GREEN, GREEN_SOFT, BLUE, BLUE_SOFT = '#5B43A8', '#F0ECFA', '#2C8754', '#E7F4EC', '#2B58A5', '#EAF0FC'
RED, RED_SOFT, ORANGE, ORANGE_SOFT, YELLOW, YELLOW_SOFT = '#BF4343', '#FCEDED', '#C46A00', '#FFF0DC', '#B08900', '#FFF7D6'

STYLES = {
    'task': dict(fill=PURPLE_SOFT, stroke=INK, rx=8, size=12, bold=False, align='center'),
    'group': dict(fill='none', stroke=PURPLE, rx=12, size=13, bold=True, align='left', dashed=True, valign='top'),
    'title': dict(fill='none', stroke='none', rx=0, size=18, bold=True, align='left'),
    'text': dict(fill='none', stroke='none', rx=0, size=12, bold=False, align='left'),
    'small': dict(fill='none', stroke='none', rx=0, size=11, bold=False, align='left', color=MUTED),
    'head': dict(fill='none', stroke='none', rx=0, size=12, bold=True, align='left'),
    'window': dict(fill=PAPER, stroke=INK, rx=8, size=12, bold=False, align='left'),
    'bar': dict(fill=INK, stroke=INK, rx=8, size=12, bold=True, align='left', color='#FFFFFF'),
    'primary': dict(fill=PURPLE, stroke=PURPLE, rx=8, size=12, bold=True, align='center', color='#FFFFFF'),
    'secondary': dict(fill=PAPER, stroke=PURPLE, rx=8, size=12, bold=True, align='center', color=PURPLE),
    'chip': dict(fill=PAPER, stroke=LINE, rx=12, size=11, bold=False, align='center'),
    'chip_on': dict(fill=PURPLE_SOFT, stroke=PURPLE, rx=12, size=11, bold=True, align='center', color=PURPLE),
    'good': dict(fill=GREEN_SOFT, stroke=GREEN, rx=8, size=12, bold=True, align='center', color=GREEN),
    'bad': dict(fill=RED_SOFT, stroke=RED, rx=8, size=12, bold=True, align='center', color=RED),
    'field': dict(fill=PAPER, stroke=MUTED, rx=3, size=12, bold=False, align='left'),
    'cell': dict(fill=PAPER, stroke=LINE, rx=0, size=11, bold=False, align='center'),
    'cell_h': dict(fill='#EEF0F5', stroke=LINE, rx=0, size=11, bold=True, align='center'),
    'rule': dict(fill=YELLOW_SOFT, stroke=YELLOW, rx=5, size=11, bold=False, align='left'),
    'bubble_a': dict(fill=PURPLE_SOFT, stroke='none', rx=10, size=12, bold=False, align='left'),
    'bubble_u': dict(fill='#EEF0F5', stroke='none', rx=10, size=12, bold=False, align='left'),
    'class': dict(fill=PAPER, stroke=INK, rx=0, size=12, bold=False, align='left', valign='top'),
    'store': dict(fill=YELLOW_SOFT, stroke=INK, rx=0, size=12, bold=False, align='left', valign='top'),
    'actor': dict(fill='none', stroke=INK, rx=0, size=11, bold=True, align='center', shape='actor'),
    'usecase': dict(fill=PURPLE_SOFT, stroke=INK, rx=0, size=11, bold=False, align='center', shape='ellipse'),
}


def wrap(text, width_px, size, bold=False):
    """Word wrap with real text widths."""
    size *= 1.06 if bold else 1
    lines = []
    for para in text.split('\n'):
        cur = ''
        for w in para.split(' '):
            trial = (cur + ' ' + w) if cur else w
            if cur and text_width(trial, size) > width_px:
                lines.append(cur)
                cur = w
            else:
                cur = trial
        lines.append(cur)
    return lines


class Sheet:
    def __init__(self, page_id, name, width, height):
        self.page_id, self.name, self.width, self.height = page_id, name, width, height
        self.cells, self.edges, self.warnings = [], [], []

    def box(self, cid, x, y, w, h, text='', style='task', **over):
        st = dict(STYLES[style], **over)
        self.cells.append(dict(id=cid, x=x, y=y, w=w, h=h, text=text, st=st, kind=style))
        return cid

    def image(self, cid, x, y, w, h, svg):
        self.cells.append(dict(id=cid, x=x, y=y, w=w, h=h, svg=svg, kind='image', st={}))

    def edge(self, eid, points, label=None, dashed=False, arrow='block', src=None, tgt=None, color=INK):
        self.edges.append(dict(id=eid, pts=points, label=label, dashed=dashed, arrow=arrow, src=src, tgt=tgt, color=color))

    def rel(self, eid, points, a='', b='', src=None, tgt=None, **kw):
        """An association with its two cardinalities written next to the two ends."""
        self.edge(eid, points, arrow=kw.pop('arrow', 'none'), src=src, tgt=tgt, **kw)
        for k, (text, p, q) in enumerate(((a, points[0], points[1]), (b, points[-1], points[-2]))):
            if text:
                w = 10 + 6 * len(text)
                if p[1] == q[1]:                                    # horizontal: above the line
                    x, y = (p[0] + 2 if q[0] > p[0] else p[0] - w - 2), p[1] - 17
                else:                                               # vertical: on the right of the line
                    x, y = p[0] + 3, (p[1] + 2 if q[1] > p[1] else p[1] - 18)
                self.box('%s_%s' % (eid, 'ab'[k]), x, y, w, 16, text, 'small', align='center')

    def check_lines(self):
        """No line may run through a box that it does not connect, and no line may run along another line."""
        solid = [c for c in self.cells if c['kind'] in ('task', 'class', 'store', 'usecase', 'rule', 'agent')]
        segs = []
        for e in self.edges:
            for (x0, y0), (x1, y1) in zip(e['pts'], e['pts'][1:]):
                segs.append((e, min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1)))
                for c in solid:
                    if c['id'] in (e['src'], e['tgt']):
                        continue
                    if min(x0, x1) < c['x'] + c['w'] and max(x0, x1) > c['x'] and min(y0, y1) < c['y'] + c['h'] and max(y0, y1) > c['y']:
                        self.warnings.append('line %s runs through %s' % (e['id'], c['id']))
        for i, (e, ax, ay, bx, by) in enumerate(segs):
            for f, cx, cy, dx, dy in segs[i + 1:]:
                if e is f or 'inherit' in (e['arrow'], f['arrow']) or e['src'] == f['src'] or e['tgt'] == f['tgt']:
                    continue
                if ax == bx == cx == dx and min(by, dy) - max(ay, cy) > 0 or ay == by == cy == dy and min(bx, dx) - max(ax, cx) > 0:
                    self.warnings.append('lines %s and %s overlap' % (e['id'], f['id']))

    # ---------- draw.io ----------
    def _cell_style(self, c):
        st = c['st']
        if c['kind'] == 'image':
            b64 = base64.b64encode(c['svg'].encode('utf-8')).decode('ascii')
            return 'shape=image;imageAspect=0;aspect=fixed;image=data:image/svg+xml,%s;' % b64
        if st.get('shape') == 'actor':
            return ('shape=umlActor;verticalLabelPosition=bottom;verticalAlign=top;html=1;outlineConnect=0;strokeColor=%s;fontColor=%s;'
                    'fontSize=%d;fontStyle=1;fontFamily=Helvetica;' % (st['stroke'], INK, st['size']))
        parts = ['whiteSpace=wrap', 'html=1']
        if st.get('shape') == 'ellipse':
            parts.append('ellipse')
        else:
            parts.append('rounded=%d' % (1 if st['rx'] else 0))
            if st['rx']:
                parts.append('arcSize=%d' % min(50, st['rx'] * 3))
        parts.append('fillColor=%s' % ('none' if st['fill'] == 'none' else st['fill']))
        parts.append('strokeColor=%s' % ('none' if st['stroke'] == 'none' else st['stroke']))
        parts.append('fontSize=%d' % st['size'])
        parts.append('fontColor=%s' % st.get('color', INK))
        style_bits = (1 if st.get('bold') else 0) + (2 if st.get('italic') else 0)
        parts.append('fontStyle=%d' % style_bits)
        parts.append('align=%s' % st['align'])
        parts.append('verticalAlign=%s' % st.get('valign', 'middle'))
        if st['align'] == 'left':
            parts.append('spacingLeft=8')
        if st.get('valign') == 'top':
            parts.append('spacingTop=4')
        if st.get('dashed'):
            parts.append('dashed=1')
        if st.get('thick'):
            parts.append('strokeWidth=3')
        parts.append('fontFamily=Helvetica')
        return ';'.join(parts) + ';'

    @staticmethod
    def _html(text):
        return escape(text).replace('\n', '<br>')

    def drawio(self):
        out = ['    <diagram id=%s name=%s>' % (quoteattr(self.page_id), quoteattr(self.name)),
               '      <mxGraphModel dx="1400" dy="900" grid="1" gridSize="10" guides="1" tooltips="1" connect="1" arrows="1" '
               'fold="1" page="1" pageScale="1" pageWidth="%d" pageHeight="%d" math="0" shadow="0">' % (self.width, self.height),
               '        <root>', '          <mxCell id="0"/>', '          <mxCell id="1" parent="0"/>']
        for c in self.cells:
            value = '' if c['kind'] == 'image' else c['text']
            if c['kind'] == 'group':
                value = ''
            elif c['kind'] in ('class', 'store'):
                head, _, body = value.partition('\n')
                value = '<b>%s</b><hr>%s' % (escape(head), escape(body).replace('\n', '<br>'))
            else:
                value = self._html(value)
            out.append('          <mxCell id=%s value=%s style=%s vertex="1" parent="1">'
                       % (quoteattr(c['id']), quoteattr(value), quoteattr(self._cell_style(c))))
            out.append('            <mxGeometry x="%d" y="%d" width="%d" height="%d" as="geometry"/>' % (c['x'], c['y'], c['w'], c['h']))
            out.append('          </mxCell>')
        for e in self.edges:
            style = ['edgeStyle=none', 'rounded=0', 'html=1', 'fontSize=11', 'strokeColor=%s' % e['color'], 'fontColor=%s' % INK,
                     'endArrow=%s' % {'block': 'block', 'open': 'open', 'none': 'none', 'inherit': 'block'}[e['arrow']],
                     'endFill=%d' % (0 if e['arrow'] == 'inherit' else 1), 'labelBackgroundColor=#FFFFFF']
            if e['dashed']:
                style.append('dashed=1')
            attrs = ''
            if e['src']:
                attrs += ' source=%s' % quoteattr(e['src'])
            if e['tgt']:
                attrs += ' target=%s' % quoteattr(e['tgt'])
            out.append('          <mxCell id=%s value=%s style=%s edge="1" parent="1"%s>'
                       % (quoteattr(e['id']), quoteattr(e['label'] or ''), quoteattr(';'.join(style) + ';'), attrs))
            (sx, sy), (tx, ty) = e['pts'][0], e['pts'][-1]
            out.append('            <mxGeometry relative="1" as="geometry">')
            out.append('              <mxPoint x="%d" y="%d" as="sourcePoint"/>' % (sx, sy))
            out.append('              <mxPoint x="%d" y="%d" as="targetPoint"/>' % (tx, ty))
            if len(e['pts']) > 2:
                out.append('              <Array as="points">' + ''.join('<mxPoint x="%d" y="%d"/>' % p for p in e['pts'][1:-1]) + '</Array>')
            out.append('            </mxGeometry>')
            out.append('          </mxCell>')
        for c in self.cells:
            if c['kind'] == 'group' and c['text']:
                out.append('          <mxCell id=%s value=%s style="text;html=1;align=center;verticalAlign=middle;fillColor=#FFFFFF;strokeColor=none;'
                           'fontSize=%d;fontStyle=1;fontColor=%s;fontFamily=Helvetica;" vertex="1" parent="1">'
                           % (quoteattr(c['id'] + '_title'), quoteattr(self._html(c['text'])), c['st']['size'], INK))
                out.append('            <mxGeometry x="%d" y="%d" width="%d" height="20" as="geometry"/>' % (c['x'] + 6, c['y'] + 4, self._title_width(c)))
                out.append('          </mxCell>')
        out += ['        </root>', '      </mxGraphModel>', '    </diagram>']
        return '\n'.join(out)

    @staticmethod
    def _title_width(c):
        return text_width(c['text'], c['st']['size'] * 1.06) + 8

    # ---------- SVG preview ----------
    def svg(self):
        o = ['<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 %d %d" width="%d" height="%d" '
             'font-family="Arial, Helvetica, sans-serif">' % (self.width, self.height, self.width, self.height),
             '<defs><marker id="blk" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="10" markerHeight="10" markerUnits="userSpaceOnUse" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="%s"/></marker>' % INK,
             '<marker id="inh" viewBox="0 0 12 12" refX="11" refY="6" markerWidth="13" markerHeight="13" markerUnits="userSpaceOnUse" orient="auto"><path d="M1,1 L11,6 L1,11 z" fill="#FFFFFF" stroke="%s"/></marker>' % INK,
             '<marker id="opn" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="10" markerHeight="10" markerUnits="userSpaceOnUse" orient="auto"><path d="M1,1 L9,5 L1,9" fill="none" stroke="%s"/></marker></defs>' % INK,
             '<rect x="0" y="0" width="%d" height="%d" fill="#FFFFFF"/>' % (self.width, self.height)]
        for c in self.cells:
            x, y, w, h, st = c['x'], c['y'], c['w'], c['h'], c['st']
            if c['kind'] == 'image':
                b64 = base64.b64encode(c['svg'].encode('utf-8')).decode('ascii')
                o.append('<image x="%d" y="%d" width="%d" height="%d" href="data:image/svg+xml;base64,%s"/>' % (x, y, w, h, b64))
                continue
            dash = ' stroke-dasharray="6 4"' if st.get('dashed') else ''
            if st.get('shape') == 'actor':
                cx = x + w / 2
                o.append('<g fill="none" stroke="%s" stroke-width="1.6"><circle cx="%.1f" cy="%.1f" r="8"/><path d="M%.1f,%.1f V%.1f M%.1f,%.1f H%.1f M%.1f,%.1f L%.1f,%.1f L%.1f,%.1f"/></g>'
                         % (st['stroke'], cx, y + 8, cx, y + 16, y + 38, x, y + 24, x + w, x, y + h, cx, y + 38, x + w, y + h))
                for i, line in enumerate(c['text'].split('\n')):
                    o.append('<text x="%.1f" y="%.1f" font-size="%d" font-weight="bold" fill="%s" text-anchor="middle">%s</text>'
                             % (cx, y + h + 14 + i * 14, st['size'], INK, escape(line)))
                continue
            if st.get('shape') == 'ellipse':
                o.append('<ellipse cx="%d" cy="%d" rx="%d" ry="%d" fill="%s" stroke="%s" stroke-width="1.4"/>'
                         % (x + w / 2, y + h / 2, w / 2, h / 2, st['fill'], st['stroke']))
            elif st['stroke'] != 'none' or st['fill'] != 'none':
                o.append('<rect x="%d" y="%d" width="%d" height="%d" rx="%d" fill="%s" stroke="%s" stroke-width="%s"%s/>'
                         % (x, y, w, h, st['rx'], st['fill'], st['stroke'], 3 if st.get('thick') else 1.4, dash))
            if c['kind'] == 'group':
                continue
            color = st.get('color', INK)
            weight = ' font-weight="bold"' if st.get('bold') else ''
            italic = ' font-style="italic"' if st.get('italic') else ''
            size = st['size']
            lh = size * 1.3
            if c['kind'] in ('class', 'store'):
                head, _, body = c['text'].partition('\n')
                rows = body.split('\n')
                for line in rows:
                    if text_width(line, size - 1) > w - 12:
                        self.warnings.append('%s: "%s" is %d px too wide' % (c['id'], line, text_width(line, size - 1) - w + 12))
                if text_width(head, size * 1.06) > w - 10:
                    self.warnings.append('%s: the name is too wide' % c['id'])
                if 44 + (len(rows) - 1) * lh > h - 5:
                    self.warnings.append('%s: needs a height of %d' % (c['id'], 49 + (len(rows) - 1) * lh))
                o.append('<text x="%d" y="%d" font-size="%d" font-weight="bold" fill="%s" text-anchor="middle">%s</text>'
                         % (x + w / 2, y + 18, size, INK, escape(head)))
                o.append('<line x1="%d" y1="%d" x2="%d" y2="%d" stroke="%s"/>' % (x, y + 26, x + w, y + 26, INK))
                for i, line in enumerate(body.split('\n')):
                    o.append('<text x="%d" y="%d" font-size="%d" fill="%s">%s</text>' % (x + 8, y + 44 + i * lh, size - 1, INK, escape(line)))
                continue
            lines = wrap(c['text'], w - (16 if st['align'] == 'left' else 8), size, st.get('bold')) if c['text'] else []
            if len(lines) * lh > h + 4 and c['kind'] != 'group':
                self.warnings.append('%s: %d lines in %d px' % (c['id'], len(lines), h))
            if st.get('valign') == 'top':
                y0 = y + 6 + size
            else:
                y0 = y + h / 2 - (len(lines) - 1) * lh / 2 + size * 0.35
            anchor, tx = ('middle', x + w / 2) if st['align'] == 'center' else ('start', x + 8)
            for i, line in enumerate(lines):
                o.append('<text x="%d" y="%.1f" font-size="%d" fill="%s" text-anchor="%s"%s%s>%s</text>'
                         % (tx, y0 + i * lh, size, color, anchor, weight, italic, escape(line)))
        for e in self.edges:
            pts = ' '.join('%d,%d' % p for p in e['pts'])
            marker = {'block': 'url(#blk)', 'inherit': 'url(#inh)', 'open': 'url(#opn)', 'none': ''}[e['arrow']]
            dash = ' stroke-dasharray="6 4"' if e['dashed'] else ''
            o.append('<polyline points="%s" fill="none" stroke="%s" stroke-width="1.5"%s%s/>'
                     % (pts, e['color'], dash, ' marker-end="%s"' % marker if marker else ''))
            if e['label']:
                seg = max(range(len(e['pts']) - 1), key=lambda i: abs(e['pts'][i + 1][0] - e['pts'][i][0]) + abs(e['pts'][i + 1][1] - e['pts'][i][1]))
                (x0, y0), (x1, y1) = e['pts'][seg], e['pts'][seg + 1]
                mx, my = (x0 + x1) / 2, (y0 + y1) / 2
                tw = text_width(e['label'], 11.6) + 8
                o.append('<rect x="%d" y="%d" width="%d" height="16" fill="#FFFFFF"/>' % (mx - tw / 2, my - 9, tw))
                o.append('<text x="%d" y="%d" font-size="11" font-weight="bold" fill="%s" text-anchor="middle">%s</text>'
                         % (mx, my + 4, PURPLE, escape(e['label'])))
        for c in self.cells:
            if c['kind'] == 'group' and c['text']:
                o.append('<rect x="%d" y="%d" width="%d" height="20" fill="#FFFFFF"/>' % (c['x'] + 6, c['y'] + 4, self._title_width(c)))
                o.append('<text x="%d" y="%d" font-size="%d" font-weight="bold" fill="%s">%s</text>'
                         % (c['x'] + 9, c['y'] + 19, c['st']['size'], INK, escape(c['text'])))
        o.append('</svg>')
        return '\n'.join(o)


def write_drawio(path, sheets):
    out = ['<mxfile host="app.diagrams.net" agent="StockMiners build scripts" version="24.7.17" type="device">']
    out += [s.drawio() for s in sheets]
    out.append('</mxfile>')
    with open(path, 'w', encoding='utf-8', newline='\n') as fh:
        fh.write('\n'.join(out) + '\n')
