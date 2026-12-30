# -*- coding: utf-8 -*-
"""Writes '1. Landscape.drawio' and '3. Use cases, mockups and data model.drawio', plus the SVG pictures in figures/."""
import os

import mockups
import usecases as u
from sheet import (BLUE, BLUE_SOFT, GREEN, GREEN_SOFT, INK, ORANGE, ORANGE_SOFT, PAPER, PURPLE, PURPLE_SOFT, RED, RED_SOFT, Sheet,
                   wrap, write_drawio)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HUMAN, AUTO = dict(fill=PURPLE_SOFT), dict(fill=PAPER)
BW, BH, GAP, PAD, HEAD = 130, 58, 62, 14, 36


# ==============================================================================================
# 1. Landscape
# ==============================================================================================
def _group(s, gid, x, y, name, acts, cards=(), h=BH, again=False, **over):
    """A process: dashed box with its activities in a row. acts = (text, colours). Returns the centre of every activity."""
    w = 2 * PAD + len(acts) * BW + (len(acts) - 1) * GAP
    s.box(gid, x, y, w, HEAD + h + PAD, name, 'group', **over)
    if again:
        s.box(gid + '_again', x + w - 34, y + 4, 30, 24, '\u21ba', 'head', align='center', size=18, color=ORANGE)
    c = []
    for i, (text, col) in enumerate(acts):
        bx, by = x + PAD + i * (BW + GAP), y + HEAD + (h - BH) // 2
        s.box('%s_%d' % (gid, i), bx, by, BW, BH, text, 'task', size=11, **col)
        c.append((bx + BW // 2, by + BH // 2))
        if i and cards:
            s.edge('%s_e%d' % (gid, i), [(c[i - 1][0] + BW // 2, c[i][1]), (bx, c[i][1])], cards[i - 1], src='%s_%d' % (gid, i - 1), tgt='%s_%d' % (gid, i))
    return c


def landscape_asis():
    s = Sheet('landscape_asis', 'Landscape AS-IS', 1260, 652)
    s.box('t', 36, 10, 1100, 26, 'Process landscape, AS-IS: seven processes', 'title')
    s.box('t2', 36, 36, 1200, 20, 'Numbers on the arrows are cardinalities: 500:1 means that 500 sessions go with one group of learning sets. '
          'A session is one stock on one trading day.', 'small')
    y1, y2, y3, x0 = 72, 258, 444, 44
    cfg = _group(s, 'CFG', x0, y1, 'CONFIGURE SYSTEMS', [('CONFIGURE THE SEVEN SYSTEMS', HUMAN)], size=12)
    pre = _group(s, 'PRE', x0 + 230, y1, 'PREPARE SESSION', [('RECEIVE RECORD', AUTO), ('CREATE RAW SESSION', AUTO), ('PREPARE SESSION', AUTO)], ('3:1', '1:1'))
    gen = _group(s, 'GEN', x0 + 844, y1, 'GENERATE LEARNING SETS', [('CHECK BALANCING AND COVERAGE', HUMAN), ('GENERATE LEARNING SETS', AUTO)], ('1:1',), again=True)
    dev = _group(s, 'DEV', x0, y2, 'DEVELOP CLASSIFIER', [('TRAIN CLASSIFIER', HUMAN), ('VALIDATE CLASSIFIER', HUMAN), ('TEST CLASSIFIER', HUMAN)], ('N:1', '1:1'), again=True)
    cla = _group(s, 'CLA', x0 + 614, y2, 'CLASSIFY SESSION', [('CLASSIFY SESSION', AUTO)])
    eva = _group(s, 'EVA', x0 + 844, y2, 'EVALUATE CLASSIFIER PERFORMANCE', [('COMPARE LABELS AND DECISIONS', AUTO), ('EVALUATE CLASSIFIER', HUMAN)], ('1:1',), again=True)
    dec = _group(s, 'DEC', x0 + 268, y3, 'DECIDE INVESTMENT', [(t, HUMAN) for t in u.DESK_TASKS], ('1:1',) * 4)
    R, T = BW // 2, BH // 2
    s.edge('x1', [(cfg[0][0] + R, cfg[0][1]), (pre[0][0] - R, pre[0][1])], '1:N', src='CFG_0', tgt='PRE_0')
    s.edge('x2', [(pre[2][0] + R, pre[2][1]), (gen[0][0] - R, gen[0][1])], '500:1', src='PRE_2', tgt='GEN_0')
    s.edge('x3', [(gen[1][0], gen[1][1] + T), (gen[1][0], 218), (dev[0][0], 218), (dev[0][0], dev[0][1] - T)], '1:N', src='GEN_1', tgt='DEV_0')
    s.edge('x4', [(pre[2][0], pre[2][1] + T), (cla[0][0], cla[0][1] - T)], None, src='PRE_2', tgt='CLA_0')
    s.box('x4l', pre[2][0] + 4, 224, 250, 18, '1:1  production and evaluation', 'small', color=PURPLE, bold=True)
    s.edge('x5', [(dev[2][0] + R, dev[2][1]), (cla[0][0] - R, cla[0][1])], '1:5,050', src='DEV_2', tgt='CLA_0')
    s.edge('x6', [(cla[0][0], cla[0][1] + T), (cla[0][0], 404), (dec[0][0], 404), (dec[0][0], dec[0][1] - T)], '1:1', src='CLA_0', tgt='DEC_0')
    s.edge('x7', [(cla[0][0] + R, cla[0][1]), (eva[0][0] - R, eva[0][1])], '50:1', src='CLA_0', tgt='EVA_0')
    s.edge('x8', [(dec[4][0], dec[4][1] - T), (dec[4][0], 404), (eva[0][0], 404), (eva[0][0], eva[0][1] + T)], '50:1  evaluation', src='DEC_4', tgt='EVA_0')
    s.box('dv', 838 - 26, y1 + 14, 80, 16, 'development', 'small', align='center')
    s.box('l1', 44, y3 + 14, 22, 16, '', 'task', rx=3, **HUMAN)
    s.box('l1t', 68, y3 + 10, 230, 24, 'contains human tasks', 'small')
    s.box('l2', 44, y3 + 40, 22, 16, '', 'task', rx=3, **AUTO)
    s.box('l2t', 68, y3 + 36, 230, 24, 'automatic', 'small')
    s.box('l3', 44, y3 + 61, 22, 24, '\u21ba', 'head', align='center', size=18, color=ORANGE)
    s.box('l3t', 68, y3 + 58, 230, 32, 'can ask for a new configuration', 'small')
    s.box('note', 44, y3 + 128, 1194, 64,
          'A new configuration is needed when the classes are not balanced (4 checks out of 5), the coverage is not satisfied (2 out of 3), the test is not passed (1 out of 100) '
          'or the classifier in use is no longer good (1 evaluation out of 7). In the development phase a session has a fourth record, the past decision of the professional. '
          'Phase changes after a deployment happen by themselves.', 'rule')
    return s


def landscape_tobe():
    s = Sheet('landscape_tobe', 'Landscape TO-BE', 1260, 594)
    s.box('t', 36, 10, 1100, 26, 'Process landscape, TO-BE: the four processes of the agentic system', 'title')
    s.box('t2', 36, 36, 1200, 20, 'Same names and colours as in the presentation. The two activities of the Investment Professional have a thick border.', 'small')
    adm, age, mod = dict(fill=PURPLE_SOFT, stroke=PURPLE), dict(fill=GREEN_SOFT, stroke=GREEN), dict(fill=BLUE_SOFT, stroke=BLUE)
    red, risk, human = dict(fill=RED_SOFT, stroke=RED), dict(fill=ORANGE_SOFT, stroke=ORANGE), dict(fill=PAPER, stroke=INK, bold=True, thick=True)
    x0, y1, y2 = 44, 72, 372
    pre = _group(s, 'SET', x0, y1, 'SET PREFERENCES', [('SUGGEST PREFERENCES AND STOCKS', adm), ('SET PREFERENCES', human)], ('1:1',), h=150)
    ana = _group(s, 'ANA', x0 + 422, y1, 'ANALYZE STOCK', [('GET STOCK API DATA', adm), ('', adm), ('VALIDATE AND COMBINE 12 FEATURES', mod)], h=150)
    s.cells = [c for c in s.cells if c['id'] != 'ANA_1']
    for k, name in enumerate(('COMPANY PERFORMANCE AGENT', 'MARKET SENTIMENT AGENT', 'TECHNICAL ANALYSIS AGENT')):
        cy = ana[1][1] - 53 + 53 * k
        s.box('AG%d' % k, ana[1][0] - 76, cy - 21, 152, 42, name, 'task', size=11, **age)
        x_a, x_b = ana[0][0] + 65, ana[1][0] - 76
        s.edge('ag_a%d' % k, [(x_a, ana[0][1]), (x_a + 24, ana[0][1]), (x_a + 24, cy), (x_b, cy)] if k != 1 else [(x_a, cy), (x_b, cy)], src='ANA_0', tgt='AG%d' % k)
        x_a, x_b = ana[1][0] + 76, ana[2][0] - 65
        s.edge('ag_b%d' % k, [(x_a, cy), (x_b - 24, cy), (x_b - 24, ana[2][1]), (x_b, ana[2][1])] if k != 1 else [(x_a, cy), (x_b, cy)], src='AG%d' % k, tgt='ANA_2')
    tra = _group(s, 'TRA', x0, y2, 'TRAIN MODEL', [('TRAINING MODULE', mod), ('MODEL EVALUATION', mod)], ('N:1',))
    dec = _group(s, 'DEC', x0 + 422, y2, 'DECIDE INVESTMENT', [('PREDICT BUY, HOLD, SELL PROBABILITIES', red), ('CHECK RISK AND PROPOSE', risk), ('EXPLAIN RESULTS', adm),
                                                              ('APPROVE PROPOSAL OR ASK QUESTION', human)], ('1:1', '1:1', '1:1'))
    R, T, xc = BW // 2, BH // 2, ana[2][0]
    s.edge('x1', [(pre[1][0] + R, pre[1][1]), (ana[0][0] - R, ana[0][1])], '1:N', src='SET_1', tgt='ANA_0')
    s.edge('x2', [(xc - 30, ana[2][1] + T), (xc - 30, 304), (tra[0][0], 304), (tra[0][0], tra[0][1] - T)], '500:1  development', src='ANA_2', tgt='TRA_0')
    s.edge('x3', [(xc + 30, ana[2][1] + T), (xc + 30, 338), (dec[0][0], 338), (dec[0][0], dec[0][1] - T)], '1:1  production and evaluation', src='ANA_2', tgt='DEC_0')
    s.edge('x4', [(tra[1][0] + R, tra[1][1]), (dec[0][0] - R, dec[0][1])], '1:5,050', src='TRA_1', tgt='DEC_0')
    b = y2 + HEAD + BH + PAD + 24
    s.edge('x5', [(dec[3][0], dec[3][1] + T), (dec[3][0], b), (tra[1][0], b), (tra[1][0], tra[1][1] + T)], '50:1  evaluation (expert labels)', src='DEC_3', tgt='TRA_1')
    s.edge('x6', [(x0, tra[0][1]), (22, tra[0][1]), (22, pre[0][1]), (x0, pre[0][1])], None, dashed=True, src='TRA', tgt='SET')
    s.box('note', 44, b + 24, 1194, 52,
          'Dashed arrow: the pipeline asks for new preferences only when no model is approved, or when the model in use is no longer good. '
          'The data come from the Stock API, and the Memory Unit keeps preferences, sessions and decisions. An approved model serves 5,000 production and 50 evaluation sessions.', 'rule')
    return s


# ==============================================================================================
# 3. Use cases
# ==============================================================================================
def use_cases():
    s = Sheet('usecases', 'Use cases', 1260, 636)
    s.box('t', 20, 10, 1200, 26, 'Use-case diagram: 19 human tasks of four roles (AS-IS), 3 human tasks of one role (TO-BE)', 'title')
    s.box('sysA', 150, 54, 590, 566, 'AS-IS', 'group')
    s.box('sysB', 988, 54, 250, 206, 'TO-BE', 'group')
    order = {r: [t for t in u.USE_CASES if u.USE_CASES[t]['role'] == r] for r in u.ROLES}
    n = {t: i + 1 for i, t in enumerate(list(u.USE_CASES) + list(u.USE_CASES_TOBE))}
    EW, EH, STEP = 262, 34, 45

    def column(role, x, y, side, ax, ay, tasks, pre):
        s.box(pre + 'actor', ax - 15, ay - 28, 30, 56, role.replace(' ', '\n'), 'actor')
        for i, t in enumerate(tasks):
            cy = y + STEP * i
            s.box(pre + str(i), x, cy - EH // 2, EW, EH, '%d  %s' % (n[t], t), 'usecase', size=10)
            tip = (x, cy) if side == 'left' else (x + EW, cy)
            s.edge('%sl%d' % (pre, i), [(ax + (22 if side == 'left' else -22), ay), tip], arrow='none', src=pre + 'actor', tgt=pre + str(i))

    column(u.DA, 164, 106, 'left', 70, 150, order[u.DA], 'da')
    column(u.AN, 164, 106 + STEP * 4, 'left', 70, 106 + STEP * 6, order[u.AN], 'an')
    column(u.SC, 464, 106, 'right', 832, 180, order[u.SC], 'sc')
    column(u.IP, 464, 106 + STEP * 5 + 22, 'right', 832, 470, order[u.IP], 'ip')
    y = 110
    s.box('tactor', 921, 130, 30, 56, 'INVESTMENT\nPROFESSIONAL', 'actor')
    for i, t in enumerate(u.USE_CASES_TOBE):
        s.box('t%d' % i, 1006, y - 17 + 52 * i, 214, EH, '%d  %s' % (n[t], t), 'usecase', size=10, fill=GREEN_SOFT)
        s.edge('tl%d' % i, [(958, 158), (1006, y + 52 * i)], arrow='none', src='tactor', tgt='t%d' % i)
    s.box('n', 988, 282, 250, 130, 'The number is the number of the mockup. Every use case has a table with its steps, and the table gives its cost:\n\n'
          'occurrence x cognitive level x salary', 'rule')
    return s


def detailed(first, last, left):
    """The step tables of the use cases first..last. The first `left` tables are in the left column."""
    human = list(u.USE_CASES) + list(u.USE_CASES_TOBE)
    agents = first > len(human)
    names = (human + list(u.AGENT_TASKS))[first - 1:last]
    shown = lambda i: 'A%d' % (i - len(human)) if agents else str(i)          # the agent tasks are A1, A2 ...
    widths, size = (36, 392, 46, 62, 58), 10
    tables = []
    for t in names:
        case, rows = u.case_of(t), []
        salary = u.SALARY[case['role']]
        for no, text, occ, lev in u.numbered(case['steps']):
            pad = 12 * no.count('.')
            rows.append((max(18, 6 + 13 * len(wrap(text, widths[1] - 16 - pad, size))), pad,
                         (no, text, ('%.3f' % occ).rstrip('0').rstrip('.'), lev.how if lev else '-', '{:,.2f}'.format(occ * lev * salary) if lev else '-')))
        if agents:
            rows.append((18, 0, ('', 'Repeated steps (retry %.0f %%)' % (100 * u.RETRY), '', '', '%.2f' % (u.cost(t) * u.RETRY / (1 + u.RETRY)))))
        tables.append((t, case, salary, rows, 30 + 32 + 20 + sum(r[0] for r in rows) + 22 + 20))
    heights = [sum(t[4] for t in part) for part in (tables[:left], tables[left:])]
    title = 'Agent tasks %s-%s' % (shown(first), shown(last)) if agents else 'Detailed use cases %d-%d' % (first, last)
    s = Sheet('steps%d' % first, title, 1260, 48 + max(heights))
    s.box('t', 20, 10, 1200, 26, title + (': the work of the AI agents, with the agent levels of slides 33-36' if agents else
                                          ': ACTOR is the role in the title, cost = occurrence x level x salary'), 'title', size=16)
    for part, x in ((tables[:left], 20), (tables[left:], 646)):
        y, W = 48, sum(widths)
        for t, case, salary, rows, height in part:
            k = 'u%d' % (first + names.index(t))
            s.box(k + 'bar', x, y, W, 28, '%s   %s' % (shown(int(k[1:])), u.label(t)), 'bar', rx=0)
            s.box(k + 'goal', x, y + 28, W, 32, case['goal'], 'small')
            y += 62

            def line(tag, h, values, style, pad=0):
                cx = x
                for c, (w, v) in enumerate(zip(widths, values)):
                    s.box('%s_%s_%d' % (k, tag, c), cx, y, w, h, '', style)
                    s.box('%s_%s_%dt' % (k, tag, c), cx + (pad if c == 1 else 0), y, w - (pad if c == 1 else 0), h, str(v), 'text', size=size,
                          align='left' if c == 1 else 'center', bold=style == 'cell_h')
                    cx += w
            line('h', 20, ('', 'Step', 'Occ.', 'Level', 'Cost'), 'cell_h')
            y += 20
            for i, (h, pad, values) in enumerate(rows):
                line(str(i), h, values, 'cell', pad)
                y += h
            line('sum', 22, ('', 'Total (salary %.2f)' % salary, '', '', '{:,.2f}'.format(u.cost(t))), 'cell_h')
            y += 22 + 18
    return s


def cost_rules():
    """The two scales of the brief and the salaries."""
    s = Sheet('costs', 'Cost rules', 1260, 640)
    s.box('t', 20, 10, 1200, 26, 'Cost rules: cost of a step = occurrence x level x salary (brief, slides 29-37)', 'title', size=16)

    def table(tag, x, y, widths, heading, rows, h=34):
        s.box(tag + 'h', x, y, sum(widths), 22, heading, 'head')
        y += 24
        for r, values in enumerate(rows):
            cx = x
            for c, (w, v) in enumerate(zip(widths, values)):
                s.box('%s_%d_%d' % (tag, r, c), cx, y, w, h if r else 24, v, 'cell' if r else 'cell_h', size=10.5)
                cx += w
            y += h if r else 24
        return y
    human = [('Human level', 'Level', 'Used for'),
             ('by memory', '1', 'the same action every time: open, press a button, save, close'),
             ('by category', '2 x categories', 'choose one of n answers: yes or no = 2 x 2, BUY, HOLD or SELL = 2 x 3'),
             ('by rule', '3 x basic rules', 'read or write one value, compare one value with its limit'),
             ('by experience', '4 x criteria', 'judge a plot, a radar, four notes. The step names its criteria')]
    agent = [('Agent level', 'Level', 'Used for'),
             ('by tool', '1', 'one call without reasoning: read, save, send'),
             ('by classification', '2 x categories', 'choose a label: positive, neutral or negative = 2 x 3'),
             ('by rule', '3 x rules, script 1 x rules', 'a note of one line = 3 x 1. The rules of the indicators and the missing samples run as a script'),
             ('by interpretation', '4 x criteria x modality', 'judge, or write a text with criteria (explanation, answer). Modality: text or numbers 1, table %g, chart %g' % (u.TABLE, u.CHART)),
             ('repeated steps', 'sum x %.2f' % (1 + u.RETRY), 'retry %.0f %%: the example of slide 36, not measured yet' % (100 * u.RETRY))]
    y = max(table('hu', 20, 48, (100, 120, 380), 'Human scale', human), table('ag', 640, 48, (110, 160, 330), 'Agent scale', agent))
    rows = [('Role', 'European ICT profile', 'Why this profile', 'Job in the salary source', 'Euro a year', 'Salary')]
    rows += [(r, u.PROFILE[r][0], u.PROFILE[r][1], u.SALARY_JOB[r], '{:,}'.format(u.SALARY_EUR[r]), '%.2f' % u.SALARY[r]) for r in u.ROLES]
    rows += [('AI AGENTS (four)', 'none: not a person', 'one subscription of 200 dollars a month, the example of slide 29', 'subscription x 12 months', '{:,}'.format(u.AGENT_YEAR), '1.00')]
    y = table('sa', 20, y + 22, (190, 200, 440, 190, 110, 90), 'Salaries, divided by the lowest one', rows, 30)
    s.box('n', 20, y + 14, 1220, 90, 'Profiles: CWA 16458-1:2018, pages 13, 35 and 36. Salaries: average in Italy, one source for the four roles, read on 28 December 2026: ERI, erieri.com/salary/job/ ... /italy. '
          'One dollar is counted as one euro. The euro is worth more, so the agents are really a little cheaper.\n'
          'Assumption: the human scale counts mental effort and the agent scale counts computation. Only the salary makes them comparable (slide 37). '
          'The levels of the agents must be checked with 5-10 real runs (slide 35).\n'
          'The same action has the same level in every task. Every new configuration is typed in full, also after a NO. This is a small part of the AS-IS, less than 1 % of its cost.', 'rule')
    s.height = y + 120
    return s


# ==============================================================================================
# 3. Data model
# ==============================================================================================
def data_asis_1():
    s = Sheet('data1', 'Data model AS-IS 1', 1260, 770)
    s.box('t', 20, 10, 1200, 26, 'Data model AS-IS (1): prepare the session, generate the learning sets, configure the systems', 'title')
    s.box('g1', 20, 48, 782, 412, 'PREPARE SESSION', 'group')
    s.box('g2', 822, 48, 418, 412, 'GENERATE LEARNING SETS', 'group')
    s.box('g3', 20, 476, 1220, 278, 'CONFIGURE SYSTEMS', 'group')
    s.box('buf', 36, 96, 160, 60, 'Records buffer\nrecords: Record[*]', 'store')
    s.box('rec', 270, 84, 180, 84, 'Record {abstract}\nsessionId: String\nstock: String\ntradingDay: Date', 'class')
    subs = [('com', 36, 'CompanyRecord\nincomeStatement: Real\ncashFlow: Real\nbalanceSheet: Real\nsharesOutstanding: Real\n(changes, 1 = 100 %)'),
            ('sen', 200, 'SentimentRecord\nnewsSentiment: Real\nmarketTrends: Real\ncongressTrading: Integer\ninsiderTransactions: Integer'),
            ('pri', 364, 'PriceRecord\nopen, high: Real[50]\nlow, close: Real[50]\nvolume: Integer[50]')]
    s.edge('i0', [(360, 226), (360, 168)], arrow='inherit', src='com', tgt='rec')
    for cid, x, text in subs + [('past', 528, 'DecisionRecord\ndecision:\n  BUY | HOLD | SELL\n(in development\nand evaluation)')]:
        s.box(cid, x, 262, 154, 112, text, 'class')
        s.edge('i_' + cid, [(x + 77, 262), (x + 77, 226), (360, 226)], arrow='none', src=cid, tgt='rec')
    s.rel('r1', [(196, 126), (270, 126)], '1', '*', 'buf', 'rec')
    s.box('raw', 560, 84, 180, 98, 'RawSession\nsessionId: String\nstock: String\ntradingDay: Date\nmissingSamples: Integer', 'class')
    s.rel('r2', [(450, 126), (560, 126)], '3..4', '1', 'rec', 'raw')
    s.box('prep', 864, 84, 180, 98, 'PreparedSession\nsessionId: String\nfeatures: Real[12]\nlabel [0..1]:\n  BUY | HOLD | SELL', 'class')
    s.rel('r3', [(740, 126), (864, 126)], '1', '0..1', 'raw', 'prep')
    s.box('store', 1080, 84, 148, 60, 'Prepared sessions\nsessions [*]', 'store')
    s.rel('r4', [(1044, 114), (1080, 114)], '*', '1', 'prep', 'store')
    s.box('bal', 864, 194, 160, 144, 'BalancingReport\nsessionsPerClass: Integer[3]\nminimumPerClass: Integer\ndoubtfulLabels: Integer[3]\ntolerance: Real\njudgements: String[3]\nbalanced: Boolean\naction, reason [0..1]: String', 'class')
    s.box('cov', 864, 350, 160, 98, 'CoverageReport\nvaluesPerFeature: Real[12][*]\njudgements: String[4]\ncovered: Boolean\naction, reason [0..1]: String', 'class')
    s.box('sets', 1080, 236, 148, 98, 'LearningSets\ntrainingSet [*]\nvalidationSet [*]\ntestSet [*]\n(in calendar order)', 'class')
    s.rel('r5', [(1154, 144), (1154, 236)], '500..*', '1', 'store', 'sets')
    s.rel('r6', [(1024, 278), (1080, 278)], '1', '0..1', 'bal', 'sets')
    s.rel('r7', [(1024, 400), (1154, 400), (1154, 334)], '1', '0..1', 'cov', 'sets')
    s.box('cfg', 540, 504, 180, 60, 'Configuration {abstract}\ncreatedAt: DateTime', 'class')
    s.edge('i1', [(630, 598), (630, 564)], arrow='inherit', src='c3', tgt='cfg')
    conf = ['Ingestion\nsources: Address[3]\ndecisionArchive: Address\nnextSystems: Address[2]\nrecordsPerSession: Integer[2]\nmaxMissingSamples: Integer\nphase: Phase',
            'Preparation\nnextSystems: Address[2]\nfeatures: String[12]\nminimum: Real[5]\nmaximum: Real[5]\nphase: Phase',
            'Segregation\nnextSystems: Address[2]\nsessionsToCollect: Integer\nminimumPerClass: Integer\nbalancingTolerance: Real\nsetSizes: Real[3]',
            'Development\nnextSystems: Address[2]\nlayers: Integer[3]\nneurons: Integer[3]\n(minimum, step, maximum)\noverfittingTol.: Real\ngeneralizationTol.: Real',
            'Classification\nnextSystems: Address[3]\nproductionSessions: Integer\nevaluationSessions: Integer',
            'Evaluation\nmessagingSystem: Address\nsufficientLabels: Integer\nmaxErrors: Integer\nmaxConsecutive: Integer',
            'ClientSide\nwatchlist: String[20]\ningestionSystem: Address']
    for i, text in enumerate(conf):
        x = 34 + 172 * i
        s.box('c%d' % i, x, 618, 160, 128, text, 'class')
        s.edge('ic%d' % i, [(x + 80, 618), (x + 80, 598), (630, 598)], arrow='none', src='c%d' % i, tgt='cfg')
    return s


def data_asis_2():
    s = Sheet('data2', 'Data model AS-IS 2', 1260, 620)
    s.box('t', 20, 10, 1200, 26, 'Data model AS-IS (2): develop the classifier, classify, decide, evaluate the classifier', 'title')
    s.box('g1', 20, 48, 520, 554, 'DEVELOP CLASSIFIER', 'group')
    s.box('g2', 560, 48, 236, 236, 'CLASSIFY SESSION', 'group')
    s.box('g3', 560, 304, 680, 298, 'DECIDE INVESTMENT', 'group')
    s.box('g4', 816, 48, 424, 236, 'EVALUATE CLASSIFIER PERFORMANCE', 'group')
    s.box('sets', 36, 92, 180, 60, 'LearningSets\n(see part 1)', 'class', fill='#EEF0F5')
    s.box('lrn', 36, 182, 180, 98, 'LearningReport\nerrors: Real[*]\njudgements: String[3]\niterationsFine: Boolean\nchange [0..1]: MORE | FEWER', 'class')
    s.box('val', 36, 304, 180, 112, 'ValidationReport\nbest: Classifier[5]\noverfittingTolerance: Real\nchosen [0..1]: Classifier\njudgements: String[4]\nreason: String', 'class')
    s.box('tst', 36, 440, 180, 144, 'TestReport\ngeneralizationTol.: Real\nlabelCounts: Integer[3][3]\ntestPeriod: Date[2]\nmarketTrend: Real[3]\njudgements: String[3]\npassed: Boolean\nreason [0..1]: String', 'class')
    s.box('clf', 330, 92, 186, 162, 'Classifier\nid: String\nlayers: Integer\nneurons: Integer\niterations: Integer\ntrainingError: Real\nvalidationError: Real\ntestError [0..1]: Real\ndeployed: Boolean', 'class')
    s.rel('a1', [(216, 122), (330, 122)], '1', '1..*', 'sets', 'clf')
    s.rel('a2', [(216, 232), (330, 232)], '1..*', '1', 'lrn', 'clf')
    s.rel('a3', [(216, 356), (400, 356), (400, 254)], '1', '5', 'val', 'clf')
    s.rel('a4', [(216, 481), (460, 481), (460, 254)], '0..1', '1', 'tst', 'clf')
    s.box('lab', 586, 92, 186, 98, 'Label\nsessionId: String\nclassifierId: String\nlabel:\n  BUY | HOLD | SELL', 'class')
    s.rel('a5', [(516, 140), (586, 140)], '1', '*', 'clf', 'lab')
    s.box('dec', 586, 348, 186, 112, 'Decision\nsessionId: String\naction:\n  BUY | HOLD | SELL\nreasons: String\ndecidedAt: DateTime', 'class')
    s.rel('a6', [(722, 190), (722, 348)], '1', '1', 'lab', 'dec')
    s.box('note', 880, 348, 160, 84, 'Note {abstract}\nsessionId: String\njudgement: String\ntext: String', 'class')
    s.rel('a7', [(772, 390), (880, 390)], '1', '4', 'dec', 'note')
    s.box('nk1', 1074, 332, 154, 66, 'AnalysisNote\ntopic: COMPANY |\nSENTIMENT | TECHNICAL', 'class')
    s.box('nk2', 1074, 416, 154, 114, 'RiskNote\nvolatility: Real\ndrawdown: Real\natr: Real\nliquidity: Real\nlimits: Real[4]', 'class')
    s.edge('k0', [(1058, 390), (1040, 390)], arrow='inherit', src='nk1', tgt='note')
    s.edge('k1', [(1074, 365), (1058, 365), (1058, 390)], arrow='none', src='nk1', tgt='note')
    s.edge('k2', [(1074, 473), (1058, 473), (1058, 390)], arrow='none', src='nk2', tgt='note')
    s.box('lbuf', 840, 92, 170, 96, 'Labels buffer\nclassifierLabels: Label[*]\nexpertLabels:\n  DecisionRecord[*]\n(from the Ingestion System)', 'store')
    s.box('rep', 1060, 92, 166, 174, 'EvaluationReport\nlabelPairs: String[50][2]\nerrors: Integer\nconsecutiveErrors: Integer\nmaxErrors, maxRun: Integer\nevaluatedAt: Date\nprevious: EvaluationReport[*]\njudgements: String[3]\ngood: Boolean\nreason [0..1]: String', 'class')
    s.rel('a8', [(772, 130), (840, 130)], '50', '1', 'lab', 'lbuf')
    s.rel('a9', [(758, 348), (758, 262), (925, 262), (925, 188)], '50', '1', 'dec', 'lbuf')
    s.rel('b1', [(1010, 130), (1060, 130)], '1', '1', 'lbuf', 'rep')
    return s


def data_tobe():
    s = Sheet('data3', 'Data model TO-BE', 1260, 700)
    s.box('t', 20, 10, 1200, 26, 'Data model TO-BE: the four processes of the agentic system', 'title')
    s.box('g1', 20, 48, 440, 268, 'SET PREFERENCES', 'group')
    s.box('g2', 480, 48, 760, 268, 'ANALYZE STOCK', 'group')
    s.box('g3', 480, 336, 760, 346, 'DECIDE INVESTMENT', 'group')
    s.box('g4', 20, 336, 440, 346, 'TRAIN MODEL', 'group')
    s.box('pref', 36, 84, 176, 144, 'Preferences\nsectors: String[*]\nhorizon: SHORT|MEDIUM|LONG\nrisk: LOW|MEDIUM|HIGH\napproach: String\nlargestPosition: Real\nacceptedDrawdown: Real\nstocks: String[20]', 'class')
    s.box('mem', 272, 84, 172, 118, 'Memory Unit\npreferences [1..*]\nsessions [*]\ndecisions [*]\nquestions [*]\nlast statements [*]', 'store')
    s.box('scfg', 272, 228, 172, 76, 'SystemConfiguration\nrateLimit, retries: Integer\nweights, thresholds: Real[*]', 'class')
    s.rel('p1', [(212, 126), (272, 126)], '1..*', '1', 'pref', 'mem')
    s.rel('p2', [(128, 228), (128, 266), (272, 266)], '1', '1', 'pref', 'scfg')
    s.box('data', 500, 84, 176, 112, 'StockData\nsessionId: String\nstock: String\ntradingDay: Date\ninputs: Map[12]\nvalid: Boolean', 'class')
    s.rel('p3', [(444, 140), (500, 140)], '1', '*', 'mem', 'data')
    s.box('ana', 750, 84, 170, 84, 'Analysis {abstract}\nsessionId: String\nfeatures: Real[4]\nsummary: String', 'class')
    s.rel('p4', [(676, 126), (750, 126)], '1', '3', 'data', 'ana')
    s.box('prep', 1040, 84, 184, 98, 'PreparedSession\nsessionId: String\nfeatures: Real[12]\nsummaries: String[3]\nlabel [0..1]: Action', 'class')
    s.rel('p5', [(920, 126), (1040, 126)], '3', '1', 'ana', 'prep')
    s.edge('j0', [(835, 212), (835, 168)], arrow='inherit', src='a1', tgt='ana')
    for k, name in enumerate(('CompanyAnalysis\nfour inputs of the\ncompany', 'SentimentAnalysis\nfour inputs of the\nmarket', 'TechnicalAnalysis\nprices and three\nindicators')):
        x = 604 + 164 * k
        s.box('a%d' % k, x, 236, 150, 66, name, 'class')
        s.edge('j%d' % (k + 1), [(x + 75, 236), (x + 75, 212), (835, 212)], arrow='none', src='a%d' % k, tgt='ana')
    s.box('pred', 1040, 384, 184, 98, 'Prediction\nsessionId, modelId: String\npBuy: Real\npHold: Real\npSell: Real', 'class')
    s.rel('p6', [(1132, 182), (1132, 384)], '1', '0..1', 'prep', 'pred')
    s.box('risk', 1040, 556, 184, 112, 'RiskCheck\nvolatility: Real\ndrawdown: Real\natr: Real\nliquidity: Real\ninsideLimits: Boolean', 'class')
    s.box('prop', 770, 384, 184, 98, 'Proposal\naction: Action\npositionSize: Real\nprobability: Real\ncreatedAt: DateTime', 'class')
    s.rel('p7', [(1040, 432), (954, 432)], '1', '1', 'pred', 'prop')
    s.rel('p8', [(1040, 600), (900, 600), (900, 482)], '1', '1', 'risk', 'prop')
    s.box('expl', 646, 556, 184, 98, 'Explanation\ncompany: String\nsentiment: String\ntechnical: String\nsources: String[*]', 'class')
    s.rel('p9', [(800, 556), (800, 482)], '1', '1', 'expl', 'prop')
    s.box('dec', 500, 384, 184, 98, 'Decision\naction: Action\nfollowed: Boolean\nreason [0..1]: String\ndecidedAt: DateTime', 'class')
    s.rel('q1', [(770, 432), (684, 432)], '1', '1', 'prop', 'dec')
    s.box('ques', 500, 556, 124, 66, 'Question\ntext: String\nanswer: String', 'class')
    s.rel('q2', [(770, 462), (730, 462), (730, 520), (562, 520), (562, 556)], '1', '*', 'prop', 'ques')
    s.box('sets', 36, 384, 176, 98, 'LearningSets\ntrainingSet [*]\nvalidationSet [*]\ntestSet [*]\n(in calendar order)', 'class')
    s.box('model', 262, 384, 182, 144, 'Model\nid: String\nlayers, neurons: Integer\niterations: Integer\nvalidationError: Real\ntestError: Real\napproved: Boolean\ninUse: Boolean', 'class')
    s.rel('q3', [(212, 432), (262, 432)], '1', '1..*', 'sets', 'model')
    s.box('eval', 262, 584, 182, 84, 'ModelEvaluation\nerrors: Integer\nconsecutiveErrors: Integer\nstillGood: Boolean', 'class')
    s.rel('q4', [(353, 528), (353, 584)], '1', '0..1', 'model', 'eval')
    s.box('note', 36, 512, 196, 156, 'Action = BUY | HOLD | SELL.\n\nThe learning sets are built from the sessions and the decisions of the Memory Unit.\n\nThe decisions of the evaluation phase are the expert labels of ModelEvaluation.', 'rule')
    return s


def main():
    pages = {'1. Landscape.drawio': [landscape_asis(), landscape_tobe()],
             '3. Use cases, mockups and data model.drawio': [use_cases(), cost_rules()] + [detailed(*p) for p in ((1, 7, 4), (8, 13, 3), (14, 19, 3), (20, 22, 2), (23, 29, 4))] + [f() for f in mockups.SHEETS] + [data_asis_1(), data_asis_2(), data_tobe()]}
    for name, sheets in pages.items():
        for s in sheets:
            with open(os.path.join(ROOT, 'figures', '%s. %s.svg' % (name[0], s.name.split(':')[0])), 'w', encoding='utf-8') as fh:
                fh.write(s.svg())
            if not s.page_id.startswith('mock'):
                s.check_lines()
            print('%-70s %s' % (s.name, 'OK' if not s.warnings else '\n    ' + '\n    '.join(s.warnings)))
        write_drawio(os.path.join(ROOT, name), sheets)


if __name__ == '__main__':
    main()
