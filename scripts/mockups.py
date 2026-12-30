# -*- coding: utf-8 -*-
"""Mockups of the 22 human tasks (19 AS-IS, 3 TO-BE). Each window shows the steps of its use case in usecases.py.
All the data in the windows are invented examples."""
import math
import random

import usecases as u
from sheet import (BLUE, GREEN, GREEN_SOFT, INK, LINE, MUTED, ORANGE, PURPLE, PURPLE_SOFT, RED, Sheet)

W = 565
FEATURES = ['Income Statement', 'Cash Flow', 'Balance Sheet', 'Shares Outstanding', 'News Sentiment', 'Market Trends',
            'Congress Trading', 'Insider Transactions', 'OHLCV Price Data', 'SMA and EMA', 'RSI', 'Bollinger Bands']
PAIRS = 'Professional \u2193  Classifier \u2192'
NUMBER = {t: i + 1 for i, t in enumerate(list(u.USE_CASES) + list(u.USE_CASES_TOBE))}


# ---------------------------------------------------------------------------------------------
# Charts
# ---------------------------------------------------------------------------------------------
def _svg(w, h, parts):
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" width="%d" height="%d" font-family="Arial, Helvetica, sans-serif">'
            '<rect width="%d" height="%d" fill="#FFFFFF"/>%s</svg>' % (w, h, w, h, w, h, ''.join(parts)))


def _t(x, y, s, size=10, color=INK, anchor='start', bold=False):
    return '<text x="%.1f" y="%.1f" font-size="%g" fill="%s" text-anchor="%s"%s>%s</text>' % (
        x, y, size, color, anchor, ' font-weight="bold"' if bold else '', s)


def _line(pts, color, width=2, dash=''):
    return '<polyline points="%s" fill="none" stroke="%s" stroke-width="%g"%s/>' % (
        ' '.join('%.1f,%.1f' % p for p in pts), color, width, ' stroke-dasharray="%s"' % dash if dash else '')


BALANCE = {'BUY': 172, 'HOLD': 163, 'SELL': 165}      # sessions of each class
DOUBTFUL = {'BUY': 2, 'HOLD': 2, 'SELL': 6}           # labels saved twice or changed on the same day
MINIMUM = 150                                         # minimum number of sessions for each class (mockup 3)


def _band(vals, tol=0.05):
    avg = sum(vals) / len(vals)
    return avg, avg * (1 - tol), avg * (1 + tol)


def chart_balance():
    avg, low, high = _band(BALANCE.values())
    k = 0.72
    y = lambda v: 156 - v * k
    o = ['<rect x="72" y="%.1f" width="188" height="%.1f" fill="%s"/>' % (y(high), (high - low) * k, GREEN_SOFT)]
    for i, (n, v) in enumerate(BALANCE.items()):
        x = 84 + i * 60
        o += ['<rect x="%d" y="%.1f" width="44" height="%.1f" fill="%s"/>' % (x, y(v), v * k, PURPLE),
              _t(x + 22, y(v) + 32, v, 11, '#FFFFFF', 'middle', True), _t(x + 22, 170, n, 11, INK, 'middle')]
    o += [_line([(72, y(v)), (260, y(v))], c, w, d) for v, c, w, d in ((high, GREEN, 1.2, '4 3'), (avg, INK, 1.4, ''), (low, GREEN, 1.2, '4 3'), (MINIMUM, ORANGE, 1.4, '2 3'))]
    o += [_t(264, y(high) + 1, '+ 5%%: %.0f' % high, 9.5), _t(264, y(low) + 2, '- 5%%: %.0f' % low, 9.5), _t(264, y(MINIMUM) + 9, 'minimum: %d' % MINIMUM, 9.5),
          _t(69, y(avg) + 3, 'average %.1f' % avg, 9.5, INK, 'end'), _line([(72, 156), (260, 156)], INK, 1), _t(8, 12, 'sessions', 9.5, MUTED)]
    return _svg(326, 176, o)


# (purchases - sales, sessions, sessions among the first 400), from low to high
DISCRETE = {'Congress Trading': ((-2, 34, 28), (-1, 76, 60), (0, 236, 190), (1, 102, 81), (2, 52, 41)),
            'Insider Transactions': ((-5, 1, 0), (-4, 7, 6), (-3, 16, 13), (-2, 56, 45), (-1, 110, 88), (0, 250, 200), (1, 60, 48))}
assert all((sum(c for _, c, _ in v), sum(f for _, _, f in v)) == (500, 400) for v in DISCRETE.values())


def _coverage_values():
    """500 invented values of each continuous feature on its own scale: 0 = lowest expected value, 1 = highest."""
    rng, out = random.Random(11), {}
    centre = {'Income Statement': (0.55, 0.16), 'Cash Flow': (0.5, 0.2), 'Balance Sheet': (0.42, 0.18), 'Shares Outstanding': (0.5, 0.12), 'News Sentiment': (0.6, 0.2),
              'Market Trends': (0.7, 0.13), 'OHLCV Price Data': (0.45, 0.22), 'SMA and EMA': (0.55, 0.18), 'RSI': (0.5, 0.15), 'Bollinger Bands': (0.5, 0.2)}
    for f, (m, sd) in centre.items():
        gap, vals = 0.42 if f == 'Market Trends' else 0.0, []
        while len(vals) < 500:
            v = rng.uniform(gap, 1) if rng.random() < 0.3 else rng.gauss(m, sd)
            if gap <= v <= 1:
                vals.append(v)
        out[f] = vals
    return out


def _density(vals, x, band=0.05):
    return sum(math.exp(-((x - v) / band) ** 2 / 2) for v in vals) / len(vals)


INNER = 0.22      # the axes start at this share of the radius


def chart_coverage():
    """Radar: a violin for each continuous feature, bubbles for each discrete one."""
    cx, cy, R, values = 172, 120, 93, _coverage_values()

    def pt(i, v, side=0.0):
        """Point at the value v of the axis i, moved sideways by some pixels."""
        a, r = 2 * math.pi * i / 12, R * (INNER + (1 - INNER) * v)
        return cx + r * math.sin(a) + side * math.cos(a), cy - r * math.cos(a) + side * math.sin(a)

    o = [_line([pt(i, ring) for i in range(12)] + [pt(0, ring)], LINE, 0.8) for ring in (0, 0.5, 1)]
    for i, f in enumerate(FEATURES):
        bad = f == 'Market Trends'
        o.append(_line([pt(i, 0), pt(i, 1)], LINE, 1))
        if f in DISCRETE:
            counts, size = DISCRETE[f], lambda c: 0.44 * c ** 0.5
            for k, (value, c, first) in enumerate(counts):
                x, y = pt(i, k / (len(counts) - 1))
                o.append('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="%s" fill-opacity="0.65"/>' % (x, y, max(1.1, size(c)), ORANGE if c == 1 else PURPLE))
                if first:
                    o.append('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="none" stroke="%s" stroke-width="0.9" stroke-dasharray="2 2"/>' % (x, y, size(first * 500 / 400), INK))
                else:
                    o.append('<circle cx="%.1f" cy="%.1f" r="4.5" fill="none" stroke="%s" stroke-width="1.4"/>' % (x, y, ORANGE))
                x, y = pt(i, k / (len(counts) - 1), -8 - size(c) / 2) if k else pt(i, -0.14, 9 if f == 'Insider Transactions' else 0)
                o.append(_t(x, y + 3, ('%+d' if value else '%d') % value, 8, INK, 'middle'))
        else:
            grid = [min(values[f]) + (max(values[f]) - min(values[f])) * k / 30 for k in range(31)]
            for vals, last in ((values[f], False), (values[f][:400], True)):
                dens = [_density(vals, v) for v in grid]
                top = max(_density(values[f], v) for v in grid)
                half = [min(8.0 * d / top, 0.2 * R * (INNER + (1 - INNER) * v)) for d, v in zip(dens, grid)]
                shape = [pt(i, v, h) for v, h in zip(grid, half)] + [pt(i, v, -h) for v, h in reversed(list(zip(grid, half)))]
                if last:
                    o.append(_line(shape + shape[:1], INK, 0.9, '2 2'))
                else:
                    o.append('<polygon points="%s" fill="%s" fill-opacity="0.55"/>' % (' '.join('%.1f,%.1f' % q for q in shape), PURPLE))
            x, y = pt(i, sum(values[f]) / 500)
            o.append('<circle cx="%.1f" cy="%.1f" r="2.4" fill="#FFFFFF" stroke="%s" stroke-width="1.2"/>' % (x, y, PURPLE))
        if bad:
            o.append('<polygon points="%s" fill="#FFFFFF" fill-opacity="0" stroke="%s" stroke-width="1.3" stroke-dasharray="3 2"/>' % (
                ' '.join('%.1f,%.1f' % q for q in (pt(i, 0.02, 6), pt(i, 0.4, 6), pt(i, 0.4, -6), pt(i, 0.02, -6))), RED))
        x, y = pt(i, 1.12)
        a = 'middle' if abs(x - cx) < 15 else 'start' if x > cx else 'end'
        o.append(_t(x, y + 3 + (3 if y > cy + 60 else -3 if y < cy - 60 else 0), f, 9.5, RED if bad else INK, a, bad))
    gx, gy = pt(5, 0.2, -6)
    o += [_line([(gx, gy), (256, 187)], RED, 1), _t(258, 191, 'gap: no value here', 9.5, RED, 'start', True)]
    x, y = pt(FEATURES.index('Insider Transactions'), 1.12)
    o.append(_t(x, y + 18, '1 session at -5: 5 sales', 9.5, INK, 'end'))
    o.append(_t(cx, 239, '(both: purchases - sales)', 9, MUTED, 'middle'))
    y = 252
    o += ['<ellipse cx="14" cy="%d" rx="9" ry="4" fill="%s" fill-opacity="0.55"/>' % (y - 3, PURPLE), '<circle cx="14" cy="%d" r="2" fill="#FFFFFF" stroke="%s"/>' % (y - 3, PURPLE),
          _t(27, y, 'continuous feature, mean', 9), '<circle cx="146" cy="%d" r="4.5" fill="%s" fill-opacity="0.75"/>' % (y - 3, PURPLE), _t(154, y, 'discrete feature, size = sessions', 9),
          _line([(294, y - 3), (310, y - 3)], INK, 0.9, '2 2'), _t(313, y, 'first 400', 9)]
    return _svg(362, 260, o)


ITERATIONS = 200


def _mse(i):
    """Invented training error after i iterations (average hyperparameters)."""
    return 0.033 + 0.3 * math.exp(-i / 40.0)


def chart_learning():
    n, x, y = ITERATIONS, lambda i: 42 + i * 280 / ITERATIONS, lambda v: 172 - v * 396
    flat = next(i for i in range(n) if (_mse(i) - _mse(i + n / 10)) / _mse(i) < 0.05)      # less than 5% better in a tenth of the training
    o = ['<rect x="%.1f" y="24" width="%.1f" height="148" fill="%s"/>' % (x(flat), x(n) - x(flat), GREEN_SOFT),
         _line([(42, 12), (42, 172), (322, 172)], INK, 1), _t(46, 16, 'training error (MSE)', 9.5, MUTED), _t(42, 187, 'iterations', 9.5, MUTED)]
    o.append(_line([(x(i), y(_mse(i)) + 1.5 * math.sin(i / 2.0)) for i in range(0, n + 1, 2)], PURPLE))
    o += [_line([(x(n / 2), 24), (x(n / 2), 172)], ORANGE, 1.2, '4 3')]
    for i, dx, dy in ((n / 2, 5, -14), (n, -4, -14)):
        o += ['<circle cx="%.1f" cy="%.1f" r="4" fill="%s" stroke="#FFFFFF" stroke-width="1.5"/>' % (x(i), y(_mse(i)), PURPLE),
              _t(x(i) + dx, y(_mse(i)) + dy, '%.3f' % _mse(i), 10, INK, 'start' if dx > 0 else 'end', True)]
    o += [_t(x(n / 2) + 5, 36, 'half', 9.5), _t((x(flat) + x(n)) / 2, 36, 'flat', 9.5, INK, 'middle')]
    o += [_t(x(k), 187, '%d' % k, 9, MUTED, 'middle') for k in (100, 150, 200)]
    return _svg(332, 194, o)


def _rsi(prices, i):
    gains = [max(0, prices[k] - prices[k - 1]) for k in range(i - 13, i + 1)]
    losses = [max(0, prices[k - 1] - prices[k]) for k in range(i - 13, i + 1)]
    return 100 - 100 / (1 + sum(gains) / max(1e-9, sum(losses)))


def _path(seed):
    rng, p, prices = random.Random(seed), 100.0, []
    for _ in range(70):
        p += rng.gauss(0.16, 1.25)
        prices.append(p)
    return prices


def _up_trend(prices):
    """Price above both averages and inside the bands, averages rising, RSI never outside 30-70 in the last month."""
    w, e = prices[-20:], prices[0]
    for v in prices:
        e += (v - e) * 2 / 13
    m = sum(w) / 20
    sd = (sum((q - m) ** 2 for q in w) / 20) ** 0.5
    return (prices[-1] > e > m > sum(prices[-40:-20]) / 20 + 1 and prices[-1] < m + 1.8 * sd
            and all(32 < _rsi(prices, i) < 68 for i in range(50, 70)))


def chart_price():
    prices = next(p for p in map(_path, range(5000)) if _up_trend(p))
    lo, hi = min(prices) - 4, max(prices) + 5
    x, y = lambda i: 30 + (i - 19) * 5.7, lambda v: 12 + (hi - v) / (hi - lo) * 122
    up, mid, dn, ema, e = [], [], [], [], prices[0]
    for i, v in enumerate(prices):
        e += (v - e) * 2 / 13
        if i >= 19:
            w = prices[i - 19:i + 1]
            m = sum(w) / 20
            sd = (sum((q - m) ** 2 for q in w) / 20) ** 0.5
            up.append((x(i), y(m + 2 * sd)))
            mid.append((x(i), y(m)))
            dn.append((x(i), y(m - 2 * sd)))
            ema.append((x(i), y(e)))
    o = ['<polygon points="%s" fill="%s"/>' % (' '.join('%.1f,%.1f' % q for q in up + dn[::-1]), PURPLE_SOFT),
         _line(mid, ORANGE, 1.6), _line(ema, GREEN, 1.6, '5 3'), _line([(x(i), y(v)) for i, v in enumerate(prices) if i >= 19], INK, 1.8)]
    rsi = [(x(i), 200 - 0.46 * _rsi(prices, i)) for i in range(19, 70)]
    o += ['<rect x="30" y="%.1f" width="290" height="18.4" fill="#EEF0F5"/>' % (200 - 0.46 * 70), _line(rsi, BLUE, 1.6),
          _t(30, 150, 'RSI (grey: 30 to 70)', 9.5, BLUE)]
    for i, (n, c) in enumerate((('Price', INK), ('SMA 20', ORANGE), ('EMA 12', GREEN), ('Bollinger Bands', '#8F7FC7'))):
        o.append(_t(34 + (0, 40, 92, 144)[i], 10, n, 9.5, c, 'start', True))
    return _svg(326, 206, o)


# ---------------------------------------------------------------------------------------------
# Windows
# ---------------------------------------------------------------------------------------------
class Win:
    """A window with a cursor: every call adds one line of the form."""

    def __init__(self, s, x, y, h, task, w=W, sub=None):
        self.s, self.x, self.y, self.w, self.h, self.n, self.k = s, x, y, w, h, 0, 'm%d' % NUMBER[task]
        s.box(self.k, x, y, w, h, '', 'window')
        s.box(self.k + 'bar', x, y, w, 32, '%d   %s' % (NUMBER[task], u.label(task)), 'bar')
        self.c = y + 42
        if sub:
            self.put(12, self.c, w - 24, 20, sub, 'small')
            self.c += 26

    def put(self, dx, y, w, h, text, style, **over):
        self.n += 1
        return self.s.box('%s_%d' % (self.k, self.n), self.x + dx, y, w, h, text, style, **over)

    def field(self, name, value, w=170, dx=0, lw=300, step=31):
        self.put(12 + dx, self.c, lw, 24, name, 'text')
        self.put(12 + dx + lw, self.c, w, 24, value, 'field')
        self.c += step

    def rule(self, text, h=30, dx=12, w=None, y=None):
        self.put(dx, self.c if y is None else y, w or self.w - 24, h, text, 'rule')
        if y is None:
            self.c += h + 10

    def buttons(self, *names):
        """names: (text, main?) from left to right, at the bottom of the window."""
        x = 12
        for text, main in names:
            w = 26 + 8.4 * len(text)
            self.put(x, self.y + self.h - 44, w, 32, text, 'primary' if main else 'secondary')
            x += w + 12

    def choice(self, question, options, chosen, y=None, x=245):
        y = self.y + self.h - 88 if y is None else y
        self.put(12, y, x - 15, 30, question, 'head')
        for o in options:
            w = 22 + 8.2 * len(o)
            self.put(x, y + 2, w, 26, o, 'chip_on' if o == chosen else 'chip')
            x += w + 8

    def judge(self, items, y, dx=12, w=None, qh=28, columns=1, head=True):
        """The questions that only the person can answer, each one with the answer of the person."""
        w = w or self.w - 24
        if head:
            self.put(dx, y, w, 18, 'What I must judge', 'head')
            y += 20
        cw = (w - 10 * (columns - 1)) // columns
        for i, (question, answer) in enumerate(items):
            x, top = dx + (cw + 10) * (i % columns), y + (qh + 28) * (i // columns)
            self.put(x, top, cw, qh, question, 'small', align='left')
            self.put(x, top + qh, cw, 22, answer, 'field', size=11)

    def verdict(self, question, options, chosen, reason, actions=(), action=None, note=None):
        """The bottom of a check: the decision, what to do after a NO, the reason (None = no field, '' = empty field).
        note = what the process does after a NO, when the person has nothing to choose."""
        y = self.y + self.h - 48
        if reason is not None:
            y -= 32
            self.put(12, y, self.w - 24, 28, reason or 'Reason (only after a NO)', 'field', size=11, **({} if reason else dict(color=MUTED)))
        if actions:
            y -= 32
            self.put(12, y, 100, 26, 'After a NO', 'text')
            x = 112
            for a in actions:
                w = 20 + 5.9 * len(a)
                self.put(x, y, w, 24, a, 'chip_on' if a == action else 'chip', **({} if action else dict(color=MUTED)))
                x += w + 8
        if note:
            y -= 22
            self.put(12, y, self.w - 24, 18, note, 'small')
        self.choice(question, options, chosen, y - 36)
        self.buttons(('SUBMIT', True), ('CLOSE', False))

    def table(self, y, widths, rows, h=22, mark=None, heads=(0,), dx=12):
        for r, row in enumerate(rows):
            x = dx
            for c, (w, v) in enumerate(zip(widths, row)):
                over = {}
                if mark and (r, c) in mark:
                    over = dict(color=mark[r, c], bold=True)
                self.put(x, y + r * h, w, h, str(v), 'cell_h' if r in heads else 'cell', **over)
                x += w


def sheet(key, name, h1, h2):
    """A sheet with two rows of two windows. Returns the sheet and (x, y, height) of the four windows."""
    s = Sheet(key, name, 1200, 48 + h1 + 18 + h2 + 20)
    s.box('t', 20, 10, 1160, 26, name, 'title')
    y2, x2 = 48 + h1 + 18, 24 + W + 22
    return s, [(24, 48, h1), (x2, 48, h1), (24, y2, h2), (x2, y2, h2)]


def config_1():
    s, P = sheet('mock_a', 'Mockups 1-4: configuration of the systems (invented data)', 468, 362)
    w = Win(s, *P[0], 'CONFIGURE INGESTION SYSTEM')
    for n, v in (('Company data source', '10.0.0.21/company'), ('Sentiment source', '10.0.0.21/sentiment'), ('Price source', '10.0.0.21/prices'),
                 ('Archive of the decisions', '10.0.0.21/decisions'), ('Preparation System', '10.0.0.31'), ('Evaluation System', '10.0.0.35'),
                 ('Records of a session in production', '3'), ('Records of a session in development and in evaluation', '4'),
                 ('Maximum number of missing samples', '2')):
        w.field(n, v, 200, 0, 320)
    w.choice('Phase', ('DEVELOPMENT', 'PRODUCTION'), 'DEVELOPMENT', w.c, 332)
    w.c += 38
    w.rule('The first four addresses are the only senders that the system accepts. A raw session with more missing samples is not valid and is discarded.', 38)
    w.buttons(('CONFIGURE', True), ('CLOSE', False))

    w = Win(s, *P[1], 'CONFIGURE PREPARATION SYSTEM')
    w.field('Segregation System', '10.0.0.32', 120, 0, 135, 0)
    w.field('Classification System', '10.0.0.34', 120, 278, 140, 34)
    w.put(12, w.c, 300, 20, 'Features to extract', 'head')
    for i, f in enumerate(FEATURES):
        w.put(12 + 182 * (i % 3), w.c + 23 + 25 * (i // 3), 176, 22, '\u2611 ' + f, 'text')
    for i, f in enumerate(('MACD', 'Volume Change', 'Price / Earnings')):
        w.put(12 + 182 * i, w.c + 123, 176, 22, '\u2610 ' + f, 'text', color=MUTED)
    w.c += 152
    for t, a, b in (('Changes (1 = 100 %)', '-3', '3'), ('Sentiment values', '-1', '1'), ('Purchases - sales', '-10', '10'), ('Prices', '0', '10,000'), ('Volume', '0', '1,000,000,000')):
        w.put(12, w.c, 170, 24, t, 'text')
        w.put(182, w.c, 70, 24, 'minimum', 'small')
        w.put(244, w.c, 90, 24, a, 'field')
        w.put(350, w.c, 70, 24, 'maximum', 'small')
        w.put(416, w.c, 90, 24, b, 'field')
        w.c += 29
    w.choice('Phase', ('DEVELOPMENT', 'PRODUCTION'), 'DEVELOPMENT', w.c + 4, 244)
    w.buttons(('CONFIGURE', True), ('CLOSE', False))

    w = Win(s, *P[2], 'CONFIGURE SEGREGATION SYSTEM')
    w.field('Development System', '10.0.0.33', 120, 0, 135, 0)
    w.field('Messaging System', '10.0.0.30', 120, 278, 140, 31)
    for n, v in (('Number of sessions to collect', '500'), ('Minimum number of sessions for each class', '%d' % MINIMUM), ('Tolerance for the balance of the classes', '5 %'),
                 ('Size of the training set', '70 %'), ('Size of the validation set', '15 %'), ('Size of the test set', '15 %')):
        w.field(n, v, 200, 0, 320)
    w.rule('The sets follow the calendar: training first, then validation, then test. In this way the classifier never learns from the future.', 38)
    w.buttons(('CONFIGURE', True), ('CLOSE', False))

    w = Win(s, *P[3], 'CONFIGURE DEVELOPMENT SYSTEM')
    w.field('Classification System', '10.0.0.34', 120, 0, 135, 0)
    w.field('Messaging System', '10.0.0.30', 120, 278, 140, 38)
    many = []
    for n, (low, high, step) in (('Number of layers', u.GRID['layers']), ('Number of neurons', u.GRID['neurons'])):
        w.put(12, w.c, 130, 24, n, 'text')
        for dx, fx, t, v in ((142, 200, 'minimum', low), (270, 354, 'variation step', step), (424, 487, 'maximum', high)):
            w.put(dx, w.c, fx - dx, 24, t, 'small')
            w.put(fx, w.c, 60, 24, str(v), 'field')
        many.append((high - low) // step + 1)
        w.c += 36
    w.field('Overfitting tolerance', '50 %', 200, 0, 320, 34)
    w.field('Generalization tolerance', '50 %', 200, 0, 320, 40)
    w.rule('The first training uses the average values, (maximum + minimum) / 2: %d layers and %d neurons. The validation then tries the whole grid: '
           '%d numbers of layers x %d numbers of neurons = %d classifiers.' % (sum(u.GRID['layers'][:2]) / 2, sum(u.GRID['neurons'][:2]) / 2, many[0], many[1], u.NETWORKS), 52)
    w.buttons(('CONFIGURE', True), ('CLOSE', False))
    return s


def config_2():
    s, P = sheet('mock_b', 'Mockups 5-8: configuration of the systems, balancing of the classes (invented data)', 326, 470)
    w = Win(s, *P[0], 'CONFIGURE CLASSIFICATION SYSTEM')
    for n, v in (('Evaluation System', '10.0.0.35'), ('Client-side systems', '10.0.0.21'), ('Messaging System', '10.0.0.30'), ('Number of production sessions', '5,000'),
                 ('Number of evaluation sessions', '50')):
        w.field(n, v, 200, 0, 320, 36)
    w.rule('After the deployment a new configuration starts the production: 5,000 production sessions. Then the 50 evaluation sessions start without a new form.', 38)
    w.buttons(('CONFIGURE', True), ('CLOSE', False))

    w = Win(s, *P[1], 'CONFIGURE EVALUATION SYSTEM')
    for n, v in (('Messaging System', '10.0.0.30'), ('Number of sufficient labels', '50'), ('Maximum number of errors', '15'), ('Maximum number of consecutive errors', '4')):
        w.field(n, v, 200, 0, 320, 36)
    w.rule('Error: the label of the classifier is not the decision that the professional took without seeing it.', 38)
    w.buttons(('CONFIGURE', True), ('CLOSE', False))

    w = Win(s, *P[2], 'CONFIGURE CLIENT-SIDE SYSTEMS')
    w.put(12, w.c, 300, 20, 'Watchlist (20 stock symbols)', 'head')
    for i in range(20):
        w.put(12 + 108 * (i % 5), w.c + 26 + 40 * (i // 5), 98, 28, 'STOCK %02d' % (i + 1), 'field')
    w.c += 200
    w.field('Ingestion System', '10.0.0.20', 200, 0, 320, 40)
    w.buttons(('CONFIGURE', True), ('CLOSE', False))

    w = Win(s, *P[3], 'CHECK DATA BALANCING', sub='Balancing report   \u00b7   500 prepared sessions, one stock on one trading day each')
    s.image('m8_chart', w.x + 12, w.c, 326, 176, chart_balance())
    clean = {k: BALANCE[k] - DOUBTFUL[k] for k in BALANCE}
    avg, low, high = _band(clean.values())
    assert all(low <= v <= high and v >= MINIMUM for v in clean.values())
    w.table(w.c + 180, (158, 56, 56, 56), [[''] + list(BALANCE), ['Doubtful labels'] + list(DOUBTFUL.values()), ['Bar without them'] + list(clean.values())], 21)
    w.judge((('Is every bar inside the band and above the minimum?', 'yes: from %d to %d' % (min(BALANCE.values()), max(BALANCE.values()))),
             ('Labels saved twice or changed on the same day: noise, or real decisions?', 'noise, but only %d of 500' % sum(DOUBTFUL.values())),
             ('If a class is outside: how much does an error on it cost?', 'no class is outside')), w.c, 350, 203, 42)
    w.verdict('Are the classes balanced?', ('YES', 'NO'), 'YES', '', ('collect more sessions', 'check the labels', 'change the tolerance'))
    return s


def factory_1():
    s, P = sheet('mock_c', 'Mockups 9-12: coverage, training and validation (invented data)', 482, 492)
    w = Win(s, *P[0], 'CHECK COVERAGE', sub='Coverage report   \u00b7   500 sessions, every feature on its own scale: low in the centre, high outside')
    s.image('m9_chart', w.x + 4, w.c - 2, 362, 260, chart_coverage())
    w.judge((('Is the whole range of every feature filled?', 'no: Market Trends'), ('Did the last 100 sessions change the shapes?', 'no, they are stable'),
             ('The strange value: noise, or a real market day?', 'real: 5 managers sold'), ('What does the gap mean? Can it happen again?', 'a falling market: yes')), w.c, 370, 183, 30)
    w.verdict('Is every feature covered?', ('YES', 'NO'), 'NO', 'Reason: all the sessions come from a good month. We also need a month of falling prices.',
              ('collect more sessions', 'correct the values', 'change the range'), 'collect more sessions')

    w = Win(s, *P[1], 'SET #ITERATIONS', sub='Training form   \u00b7   fifth training, average hyperparameters')
    for n, v in (('Number of layers', '2   (between 1 and 3)'), ('Number of neurons', '20   (between 8 and 32)')):
        w.put(12, w.c, 320, 24, n, 'text')
        w.put(332, w.c, 200, 24, v, 'text')
        w.c += 34
    w.put(12, w.c, 400, 20, 'The trainings that were not fine', 'head')
    tries = ((50, 'MORE'), (800, 'FEWER'), (100, 'MORE'), (400, 'FEWER'))
    w.table(w.c + 24, (80, 100, 130, 130, 100), [['Training', 'Iterations', 'Error at the half', 'Error at the end', 'My answer']] + [
        [k + 1, i, '%.3f' % _mse(i / 2), '%.3f' % _mse(i), a] for k, (i, a) in enumerate(tries)], 24)
    w.c += 160
    w.field('Number of iterations', '%d' % ITERATIONS, 200, 0, 320, 44)
    w.rule('The learning report opens at the end of the training. After a NO this form opens again, and it shows whether more or fewer iterations are needed.', 38)
    w.buttons(('SUBMIT', True), ('CLOSE', False))

    w = Win(s, *P[2], 'CHECK LEARNING PLOT', sub='Learning report   \u00b7   2 layers, 20 neurons, 200 iterations')
    s.image('m11_chart', w.x + 14, w.c, 332, 194, chart_learning())
    w.judge((('The end of the plot: still falling, or only small waves (noise)?', 'only small waves'), ('The second half: is it flat from its start?', 'no, it still falls'),
             ('Is more training worth its time and the risk of learning by heart?', 'no')), w.c, 356, 197, 30)
    w.rule('Still falling at the end: too few iterations. Flat in the whole second half: too many.  Flat = less than 5% better in a tenth of the training.', 38, y=w.c + 202)
    w.verdict('Is the number fine?', ('YES', 'NO'), 'YES', None, ('MORE', 'FEWER'))

    w = Win(s, *P[3], 'CHECK VALIDATION RESULTS', sub='Validation report   \u00b7   five best classifiers, overfitting tolerance 50%, complexity = layers x neurons')
    rows = [['', 'Layers', 'Neurons', 'Training error', 'Validation error', 'Difference', 'Complexity'],
            ['A', 3, 32, '0.021', '0.044', '110 %', 96], ['B', 2, 24, '0.034', '0.046', '35 %', 48],
            ['C', 3, 24, '0.027', '0.047', '74 %', 72], ['D', 1, 16, '0.040', '0.048', '20 %', 16], ['E', 3, 16, '0.030', '0.052', '73 %', 48]]
    w.table(w.c, (30, 58, 66, 100, 108, 86, 92), rows, 23, {(1, 5): RED, (3, 5): RED, (5, 5): RED})
    w.c += 142
    w.rule('Similar = the errors differ by less than a tenth. Difference = (validation - training) / training.', 24)
    w.judge((('Which ones are inside the overfitting tolerance?', 'B and D; the best is B'), ('Is the distance from the best one real, or chance?', 'D: 0.002 more, chance on 75 sessions'),
             ('Which one of them has the lowest complexity?', 'D'), ('Is it also the best when the market changes?', 'yes: its two errors are the closest')), w.c - 4, columns=2, qh=17)
    w.verdict('Best classifier', ('A', 'B', 'C', 'D', 'E', 'NONE'), 'D', 'Reason: almost the error of B, one third of its complexity, and less overfitting (20 % against 35 %).',
              note='After NONE the training starts again from the average hyperparameters.')
    return s


def factory_2():
    s, P = sheet('mock_d', 'Mockups 13-16: test, analysis of the stock (invented data)', 458, 410)
    w = Win(s, *P[0], 'CHECK TEST RESULTS', sub='Test report   \u00b7   classifier D on sessions that it has never seen')
    names = ['BUY', 'HOLD', 'SELL']
    wrong = [[22, 2, 1], [2, 21, 2], [1, 3, 21]]                    # rows = professional, columns = classifier
    assert sum(map(sum, wrong)) == 75                               # 15% of the 500 sessions
    w.table(w.c, (160, 90), [['', 'Classifier D'], ['Validation error', '0.048'], ['Test error', '0.055'], ['Difference', '%.0f %%' % (100 * (0.055 - 0.048) / 0.048)], ['Tolerance', '50 %']], 24)
    w.table(w.c, (161, 37, 37, 37), [[PAIRS] + names] + [[n] + r for n, r in zip(names, wrong)], 24,
            {(1 + i, 1 + j): RED for i in range(3) for j in range(3) if i != j}, (0,), 281)
    w.c += 126
    w.put(12, w.c, 541, 32, 'Test set: 75 sessions, from 27 to 30 October. Technology sector: + 3.1 % in the training period, - 0.4 % in the test period, + 0.6 % last week.', 'small', align='left')
    w.judge((('The difference of the two errors: chance, or a real loss?', 'chance: 15 % is inside 50 %'), ('BUY - SELL errors cost the most: are there many?', '%d of 75: few' % (wrong[0][2] + wrong[2][0])),
             ('Is the market of the test period like the market of today?', 'yes: both are calm')), w.c + 36, columns=3, qh=30)
    w.verdict('Is the test passed?', ('YES', 'NO'), 'YES', '', note='After a NO the classifier is not deployed, and all the systems get a new configuration.')

    w = Win(s, *P[1], 'ANALYZE COMPANY PERFORMANCE', sub='STOCK 07   \u00b7   technology')
    w.table(w.c, (170, 110, 130, 130), [['Statement', 'Last release', 'Change', 'New?'], ['Income Statement', '5 November', 'revenue + 6 %', 'YES'],
                                        ['Cash Flow', '5 November', '+ 9 %', 'YES'], ['Balance Sheet', '5 November', 'debt - 2 %', 'YES'],
                                        ['Shares Outstanding', '5 November', '- 1 %', 'YES']], 25, {(i, 3): PURPLE for i in (1, 2, 3, 4)})
    w.c += 140
    w.field('Last judgement of the company (6 August)', 'Stable', 200, 0, 320, 34)
    w.choice('Judgement today', ('Weaker', 'Stable', 'Stronger'), 'Stronger', w.c)
    w.c += 40
    w.put(12, w.c, 541, 44, 'Note: revenue and cash flow grow, debt goes down.', 'field')
    w.buttons(('SAVE', True), ('CLOSE', False))

    w = Win(s, *P[2], 'ANALYZE MARKET SENTIMENT', sub='STOCK 07   \u00b7   news of the day and three market sources')
    w.table(w.c, (420, 120), [['News', 'I read it as'], ['The company opens a new plant', 'positive'], ['A supplier announces delays', 'negative'],
                              ['Analysts expect higher sales', 'positive'], ['The sector index does not move', 'neutral'], ['New contract with a public customer', 'positive']],
            22, {(1, 1): GREEN, (3, 1): GREEN, (5, 1): GREEN, (2, 1): RED})
    w.c += 140
    for n, v in (('Market Trends', 'sector + 0.8 % this week'), ('Congress Trading', '2 purchases, no sales'), ('Insider Transactions', '1 sale, small')):
        w.put(12, w.c, 200, 22, n, 'text')
        w.put(212, w.c, 330, 22, v, 'text')
        w.c += 23
    w.choice('Sentiment', ('Negative', 'Neutral', 'Positive'), 'Positive', w.c + 6)
    w.put(12, w.c + 42, 541, 26, 'Note: more good news than bad, politicians are buying.', 'field')
    w.buttons(('SAVE', True), ('CLOSE', False))

    w = Win(s, *P[3], 'ANALYZE TECHNICAL INDICATORS', sub='STOCK 07   \u00b7   daily prices, last 50 trading days')
    s.image('m16_chart', w.x + 10, w.c - 4, 326, 206, chart_price())
    w.rule('SMA and EMA: price above both averages, up.\n\nRSI: between 30 and 70, no extreme.\n\nBollinger Bands: price inside the bands.', 150, 350, 203, w.c)
    w.c += 212
    w.choice('Trend', ('Down', 'Sideways', 'Up'), 'Up', w.c)
    w.put(12, w.c + 36, 541, 26, 'Note: clear upward trend, not overbought.', 'field')
    w.buttons(('SAVE', True), ('CLOSE', False))
    return s


def desk():
    s, P = sheet('mock_e', 'Mockups 17-19: risk, decision, evaluation of the classifier (invented data)', 382, 500)
    w = Win(s, *P[0], 'CHECK RISK', sub='STOCK 07   \u00b7   calculation sheet of the professional')
    w.table(w.c, (150, 210, 90, 90), [['Indicator', 'How it is calculated', 'Value', 'My limit'], ['Volatility', 'yearly, last 60 days', '28 %', '35 %'],
                                      ['Drawdown', 'largest fall in one year', '14 %', '20 %'], ['ATR', 'average true range, 14 days', '2.1 %', '3 %'],
                                      ['Liquidity', 'average daily volume', '3.2 M', '1 M']], 27, {(i, 2): GREEN for i in (1, 2, 3, 4)})
    w.c += 152
    w.choice('Is the risk acceptable?', ('YES', 'NO'), 'YES', w.c)
    w.put(12, w.c + 40, 541, 44, 'Note: the four indicators are inside my limits.', 'field')
    w.buttons(('SAVE', True), ('CLOSE', False))

    w = Win(s, *P[1], 'DECIDE INVESTMENT', sub='STOCK 07   \u00b7   my four notes and the label of the classifier')
    w.table(w.c, (150, 390), [['Note', ''], ['Company', 'Stronger: revenue and cash flow grow'], ['Sentiment', 'Positive: more good news than bad'],
                              ['Technical', 'Up: clear trend, not overbought'], ['Risk', 'Acceptable']], 24)
    w.c += 130
    w.put(12, w.c, 230, 34, 'Label of the classifier', 'head')
    w.put(245, w.c, 90, 32, 'BUY', 'good')
    w.put(345, w.c, 208, 34, 'without reasons. In the evaluation phase it arrives only after my decision', 'small')
    w.choice('My decision', ('BUY', 'HOLD', 'SELL'), 'BUY', w.c + 42)
    w.put(12, w.c + 82, 541, 46, 'Reasons: growing company, positive news and trend, risk inside my limits.', 'field')
    w.buttons(('SAVE DECISION', True), ('CLOSE', False))

    w = Win(s, *P[2], 'EVALUATE CLASSIFIER', w=W * 2 + 22, sub='Evaluation report   \u00b7   50 sessions of 20 stocks, two and a half trading days: decision of the professional against the label of the classifier')
    rng = random.Random(3)
    names = ['BUY', 'HOLD', 'SELL']
    # session: (professional, classifier)
    errors = {7: ('HOLD', 'BUY'), 8: ('SELL', 'BUY'), 19: ('HOLD', 'BUY'), 27: ('SELL', 'HOLD'), 28: ('SELL', 'HOLD'), 29: ('SELL', 'HOLD'),
              41: ('BUY', 'SELL'), 46: ('BUY', 'HOLD'), 50: ('HOLD', 'SELL')}
    rows = [['Session'] + list(range(1, 26)), ['Professional'], ['Classifier'], ['Session'] + list(range(26, 51)), ['Professional'], ['Classifier']]
    mark, pairs, run, longest = {}, {(a, b): 0 for a in names for b in names}, 0, 0
    for i in range(1, 51):
        d = c = rng.choice(names)
        d, c = errors.get(i, (d, c))
        r, col = (1, i) if i <= 25 else (4, i - 25)
        rows[r].append(d[0])
        rows[r + 1].append(c[0])
        pairs[d, c] += 1
        run = run + 1 if i in errors else 0
        longest = max(longest, run)
        if i in errors:
            mark[r + 1, col] = RED
    w.table(w.c, [98] + [41] * 25, rows, 21, mark, (0, 3))
    w.c += 138
    swaps = pairs['BUY', 'SELL'] + pairs['SELL', 'BUY']
    assert (len(errors), longest, swaps) == (9, 3, 2)
    w.put(12, w.c - 4, 500, 18, 'B = BUY, H = HOLD, S = SELL. Red: the two are different.', 'small')
    w.c += 20
    w.put(12, w.c, 280, 18, 'Which classes are confused', 'head')
    w.table(w.c + 22, (161, 40, 40, 40), [[PAIRS] + names] + [[a] + [pairs[a, b] for b in names] for a in names], 24,
            {(1 + i, 1 + j): RED for i in range(3) for j in range(3) if i != j})
    w.put(312, w.c, 380, 18, 'Is it getting old?', 'head')
    w.table(w.c + 22, (142, 60, 86, 92), [['Evaluation', 'Errors', 'Longest run', 'BUY - SELL'], ['First, one year ago', 6, 2, 1], ['Today', len(errors), longest, swaps], ['Maximum', 15, 4, '']], 24, None, (0,), 312)
    w.put(312, w.c + 121, 390, 32, 'After a YES the next evaluation comes after about one year. After a NO all the systems get a new configuration, for a new classifier.', 'small')
    w.judge((('Are the errors of the bad type (BUY instead of SELL, or SELL instead of BUY)?', 'few: %d of 50 sessions, one more than last time' % swaps),
             ('The longest run: one market event (noise), or a real problem?', 'noise: same day, bad news, the professional sold all three stocks'),
             ('Is the classifier getting worse?', 'a little: from 6 to %d errors, still far from 15' % len(errors))), w.c, 712, 428, 17)
    w.verdict('Is the classifier good?', ('YES', 'NO'), 'YES', '')
    return s


def tobe():
    s, _ = sheet('mock_f', 'Mockups 20-22: the three human tasks of the TO-BE (invented data)', 536, 0)
    h, top = 536, 48
    w = Win(s, 24, top, h, 'SET PREFERENCES', 380)
    w.put(12, w.c, 330, 40, 'Welcome back. Last time you chose technology and healthcare. I start from there, change what you want.', 'bubble_a')
    w.c += 50
    for q, opts, on in (('Sectors', ('technology', 'healthcare', 'energy'), ('technology', 'healthcare')), ('Horizon', ('short', 'medium', 'long'), ('medium',)),
                        ('Risk level', ('low', 'medium', 'high'), ('low',)), ('Approach', ('technical', 'sentiment'), ('technical',))):
        w.put(12, w.c, 80, 26, q, 'head')
        x = 92
        for o in opts:
            cw = 24 + 6.6 * len(o)
            w.put(x, w.c, cw, 25, o, 'chip_on' if o in on else 'chip')
            x += cw + 7
        w.c += 33
    w.field('Largest position', '10 %', 90, 0, 220, 30)
    w.field('Largest accepted drawdown', '15 %', 90, 0, 220, 38)
    w.put(12, w.c, 356, 52, 'I suggest 20 stocks, 12 of technology and 8 of healthcare. They fit a low risk and a medium horizon: stable prices, clear trend. Click one to replace it.', 'bubble_a')
    w.c += 60
    for i in range(8):
        w.put(12 + 88 * (i % 4), w.c + 28 * (i // 4), 82, 23, ('STOCK %02d' % (i + 1), 'New symbol', '+ 13')[(i == 4) + 2 * (i == 7)], 'field' if i == 4 else 'chip')
    w.c += 64
    w.put(12, w.c, 356, 54, 'Summary: technology and healthcare, medium horizon, low risk, technical approach, position up to 10%, drawdown up to 15%.', 'bubble_a')
    w.buttons(('CONFIRM', True), ('CLOSE', False))

    w = Win(s, 416, top, h, 'APPROVE PROPOSAL', 412, sub='STOCK 07   \u00b7   technology   \u00b7   today')
    w.put(12, w.c, 180, 40, 'Proposal: BUY', 'good', size=15)
    x = 206
    for n, p in (('BUY', 62), ('HOLD', 27), ('SELL', 11)):
        w.put(x, w.c, 62, 18, n, 'small', align='center')
        w.put(x, w.c + 18, 62, 22, '%d %%' % p, 'head', align='center')
        x += 64
    w.c += 52
    w.put(12, w.c, 380, 20, 'Risk check', 'head')
    for i, t in enumerate(('Volatility', 'Drawdown', 'ATR', 'Liquidity')):
        w.put(12 + 97 * i, w.c + 24, 91, 24, '\u2713 ' + t, 'chip', color=GREEN, bold=True)
    w.c += 60
    w.put(12, w.c, 380, 20, 'Why', 'head')
    w.c += 22
    for n, t in (('Company', 'Revenue and cash flow are higher than in the last statement, debt is lower.'),
                 ('Sentiment', 'Three good news items of five. Congress: two purchases. Insiders: one small sale.'),
                 ('Technical', 'The price is above SMA and EMA, RSI is not extreme.')):
        w.put(12, w.c, 80, 40, n, 'text', bold=True, color=GREEN)
        w.put(92, w.c, 308, 40, t, 'text')
        w.c += 42
    w.rule('Your preferences: risk low, so the size of the position is 6% instead of 10%.', 36)
    w.put(12, w.c, 388, 20, 'Your decision', 'head')
    for i, (t, st) in enumerate((('APPROVE BUY', 'primary'), ('ASK', 'secondary'), ('HOLD', 'secondary'), ('SELL', 'secondary'))):
        w.put(12 + (0, 130, 218, 306)[i], w.c + 24, (120, 78, 78, 78)[i], 32, t, st)
    w.put(12, w.c + 66, 388, 32, 'Reason (only if you choose another action: HOLD or SELL)', 'field', color=MUTED)
    w.put(12, w.y + h - 38, 290, 22, 'Decision support. The final authority is yours.', 'small')
    w.put(322, w.y + h - 44, 78, 32, 'CLOSE', 'secondary')

    w = Win(s, 840, top, h, 'ASK QUESTION', 336, sub='STOCK 07   \u00b7   proposal BUY, 62 %')
    w.put(40, w.c, 284, 42, 'An insider sold shares. Why is the sentiment still positive?', 'bubble_u')
    w.c += 54
    w.put(12, w.c, 290, 116, 'It was one small sale of one person. The other three sources are positive: three good news items of five, a sector that grows, '
          'two purchases of the congress. Together they weigh more.', 'bubble_a')
    w.c += 128
    w.put(12, w.c, 290, 38, 'Sources: Insider Transactions, News Sentiment, Market Trends, Congress Trading.', 'small')
    w.c += 52
    w.rule('After the answer the same proposal comes back, and the professional decides.', 38)
    w.put(12, w.y + h - 88, 312, 34, 'Type your question', 'field', color=MUTED)
    w.buttons(('SEND', True), ('BACK TO THE PROPOSAL', False))
    return s


SHEETS = [config_1, config_2, factory_1, factory_2, desk, tobe]
