# -*- coding: utf-8 -*-
"""Collapsed workflows: pools and lanes removed, messages turned into sequence flows, only human tasks, agent tasks and
gateways kept (slide 39), one START and one END. The token is a session.

The AS-IS has the 14 decisions of the collapsed factory of the brief (slide 39).
  RECORDS SUFFICIENT?  is always YES in the cost simulation, because only complete sessions are injected (50% in 4.5).
  TEST PASSED?         is not in slide 39: a failed test and a deployed classifier both send a new
                       configuration, so CHECK TEST RESULTS leads there directly.
Simplification: in the evaluation phase the professional decides before the raw session is complete (2.6, 2.2). A token
passes only once, so 4.1 keeps one desk branch after DEVELOPMENT PHASE? = NO. This changes the cost by less than 0.1%.

Variants, in the order of the three improvements:
  AS-IS   19 human tasks
  STEP1   + handoff level: one conversation with an agent instead of seven forms, the Memory Unit completes the learning sets
  STEP2   + service level: the agents and the pipeline do the analyses and the training
  TO-BE   + task level: the professional approves an explained proposal   (= the system of the presentation)

  IMPROVED  result of the process mining: the AS-IS plus three gateways, one for each new case found in the log
"""
from bpmn_lib import Model, qbp_xml
from usecases import CLASSIFIERS, CONFIG_TASKS, PROB_ASIS, PROB_TOBE, RAW, cost, label, task_of

INSTANCES = CLASSIFIERS * RAW          # 5 classifiers x 6,000 raw sessions
ARRIVAL = 1200                         # seconds between two tokens: long enough that no token waits (600 s creates queues)
LOG_TOKENS = 100                       # settings of the brief for the log
START = '2027-01-04T08:00:00.000Z'
NEW, NEW_FILL = '#C46A00', '#FFE9C7'   # colour of what is new in the improved model


def collapsed(variant='AS-IS'):
    m = Model('COLLAPSED_' + variant.replace('-', ''), 'Collapsed workflow ' + variant)
    m.process('Process_collapsed', 'STOCKMINERS - %s (%s)' % ('human tasks' if variant in ('AS-IS', 'IMPROVED') else 'human and agent tasks', variant))
    return (_factory if variant in ('AS-IS', 'STEP1', 'IMPROVED') else _agentic)(m, variant)


def _factory(m, variant):
    full, plus = variant != 'STEP1', variant == 'IMPROVED'
    A, B, C, D = (120, 290, 500, 800) if plus else (120, 290, 470, 745)              # rows
    BUS, BC1, BC2, CD1, CD2, CD3 = 40, 375, 402, C + 75, C + 120, C + 142            # channels
    ARC1, ARC2, ARC3, BACK, LOW = D - 64, D - 88, D - 112, D + 76, D + (165 if plus else 102)
    X = m.x

    def new(items):                                       # nodes that exist only in the improved model
        return items if plus else []
    m.node('start', 'start', 'START', 110, B, label='top')
    m.node('G_first', 'xor', 'FIRST SESSION?', 190, B, label='bottom')
    m.node('J_cfg', 'xor', '', 190, A)
    cfg = CONFIG_TASKS if full else ['SET PREFERENCES']
    steps = [('T_cfg%d' % (i + 1), 'user', label(t)) for i, t in enumerate(cfg)]
    if not full:
        steps.insert(0, ('A_sug', 'service', label('SUGGEST PREFERENCES AND STOCKS'), {'w': 150, 'h': 90}))
    right = m.row(A, 255, steps, gap=40)
    m.node('J_main', 'xor', '', right + 20, B)
    m.node('G_rec', 'xor', 'RECORDS SUFFICIENT?', X('J_main') + 105, B, label='top')
    m.node('G_valid', 'xor', 'RAW SESSION VALID?', X('G_rec') + 120, B, label='top')
    m.node('G_dev', 'xor', 'DEVELOPMENT PHASE?', X('G_valid') + 120, B, label='top')
    # production and evaluation
    m.row(C, 130, new([('G_note', 'xor', 'NOTES READY?', {'label': 'bottom'})]) + [('T_com', 'user', label('ANALYZE COMPANY PERFORMANCE')), ('T_sen', 'user', label('ANALYZE MARKET SENTIMENT')),
                   ('T_tec', 'user', label('ANALYZE TECHNICAL INDICATORS'))] + new([('J_risk', 'xor', '')]) + [('T_risk', 'user', label('CHECK RISK')),
                   ('T_dec', 'user', label('DECIDE INVESTMENT')), ('G_eval', 'xor', 'EVALUATION PHASE?', {'label': 'bottom'}),
                   ('G_lab', 'xor', 'LABELS SUFFICIENT?', {'label': 'bottom', 'dx': 18}), ('T_eva', 'user', label('EVALUATE CLASSIFIER')),
                   ('G_good', 'xor', 'CLASSIFIER GOOD?', {'label': 'top'})], gap=45)
    m.node('J_end', 'xor', '', 1780 if plus else 1590, C)
    m.node('end', 'end', 'END', X('J_end') + 100, C, label='bottom')
    # development
    dev = [('G_suff', 'xor', 'SESSIONS SUFFICIENT?', {'label': 'bottom'})]
    if full:
        dev += [('T_bal', 'user', label('CHECK DATA BALANCING')), ('G_bal', 'xor', 'CLASSES BALANCED?', {'label': 'top'}),
                ('T_cov', 'user', label('CHECK COVERAGE')), ('G_cov', 'xor', 'COVERAGE SATISFIED?', {'label': 'top'})]
    dev += [('J_it', 'xor', '')] + new([('G_pipe', 'xor', 'TRAINED BY THE PIPELINE?', {'label': 'bottom'})]) + [('T_it', 'user', label('SET #ITERATIONS')),
            ('J_train', 'xor', ''), ('G_on1', 'xor', 'ONGOING VALIDATION?', {'label': 'bottom'}), ('T_plot', 'user', label('CHECK LEARNING PLOT')),
            ('G_it', 'xor', '#ITERATIONS FINE?', {'label': 'top'}), ('J_hyp', 'xor', ''), ('G_on2', 'xor', 'ONGOING VALIDATION?', {'label': 'bottom'})] + new([('J_val', 'xor', '')]) + [
            ('T_val', 'user', label('CHECK VALIDATION RESULTS')), ('G_vclf', 'xor', 'VALID CLASSIFIER?', {'label': 'top'}), ('T_test', 'user', label('CHECK TEST RESULTS'))]
    m.row(D, 105, dev, gap=42)

    m.flow('start', 'G_first')
    m.flow('G_first', 'J_cfg', 'YES', mode='v')
    m.flow('G_first', 'J_main', 'NO')
    last = 'J_cfg'
    for nid, *_ in steps:
        m.flow(last, nid)
        last = nid
    m.flow(last, 'J_main', mode='hv')
    m.flow('J_main', 'G_rec')
    m.flow('G_rec', 'G_valid', 'YES')
    m.flow('G_valid', 'G_dev', 'YES')
    jx = X('J_end')

    def to_end(g, via, y0, fid=None):       # NO/YES branch that closes the session
        up = y0 > C
        m.flow(g, 'J_end', fid, points=[(X(g), y0 + (25 if y0 == B else -25)), (X(g), via), (jx, via), (jx, C + (25 if up else -25))])
    to_end('G_rec', BC2, B, 'NO')
    to_end('G_valid', BC2, B, 'NO')
    m.flow('G_dev', 'G_note' if plus else 'T_com', 'NO', points=[(X('G_dev'), B + 25), (X('G_dev'), BC1), (105, BC1), (105, C), (130, C)])
    if plus:
        m.flow('G_note', 'T_com', 'NO')
        m.flow('G_note', 'J_risk', 'YES', mode='loop', via=C - 70, color=NEW)
    for a, b in (('T_com', 'T_sen'), ('T_sen', 'T_tec'), ('T_tec', 'J_risk' if plus else 'T_risk'), ('T_risk', 'T_dec'), ('T_dec', 'G_eval')):
        m.flow(a, b)
    if plus:
        m.flow('J_risk', 'T_risk')
    to_end('G_eval', BC2, C, 'NO')
    m.flow('G_eval', 'G_lab', 'YES')
    to_end('G_lab', BC2, C, 'NO')
    m.flow('G_lab', 'T_eva', 'YES')
    m.flow('T_eva', 'G_good')
    m.flow('G_good', 'J_end', 'YES')
    cfg_in = [(BUS, A), (X('J_cfg') - 25, A)]
    m.flow('G_good', 'J_cfg', 'NO', points=[(X('G_good'), C + 25), (X('G_good'), CD1), (BUS, CD1)] + cfg_in)
    m.flow('J_end', 'end')
    side = max(X('T_test') + 110, X('G_dev') + 60, X('end') + 60)
    m.flow('G_dev', 'G_suff', 'YES', points=[(X('G_dev') + 25, B), (side, B), (side, CD2), (80, CD2), (80, D), (105, D)])
    to_end('G_suff', CD3, D, 'NO')

    def reconfigure(g, name='NO'):
        m.flow(g, 'J_cfg', name, points=[(X(g), D + m.nodes[g].h / 2), (X(g), LOW), (BUS, LOW)] + cfg_in)
    if full:
        m.flow('G_suff', 'T_bal', 'YES')
        m.flow('T_bal', 'G_bal')
        if plus:
            m.node('G_mem', 'xor', 'SESSIONS IN MEMORY?', X('G_bal'), D + 110, label='right')
            m.flow('G_bal', 'G_mem', 'NO', mode='v')
            m.flow('G_mem', 'J_main', 'YES', color=NEW, points=[(X('G_mem') - 25, D + 110), (62, D + 110), (62, 205), (X('J_main'), 205), (X('J_main'), B - 25)])
            m.flow('G_mem', 'J_cfg', 'NO', points=[(X('G_mem'), D + 135), (X('G_mem'), LOW), (BUS, LOW)] + cfg_in)
        else:
            reconfigure('G_bal')
        m.flow('G_bal', 'T_cov', 'YES')
        m.flow('T_cov', 'G_cov')
        reconfigure('G_cov')
        m.flow('G_cov', 'J_it', 'YES')
    else:
        m.flow('G_suff', 'J_it', 'YES')
    m.flow('J_it', 'G_pipe' if plus else 'T_it')
    if plus:
        m.flow('G_pipe', 'T_it', 'NO')
        m.flow('G_pipe', 'J_val', 'YES', mode='loop', via=ARC3, color=NEW)
        m.flow('J_val', 'T_val')
    m.flow('T_it', 'J_train')
    m.flow('J_train', 'G_on1')
    m.flow('G_on1', 'T_plot', 'NO')
    m.flow('G_on1', 'J_hyp', 'YES', mode='loop', via=ARC1)
    m.flow('T_plot', 'G_it')
    m.flow('G_it', 'J_it', 'NO', mode='loop', via=BACK)
    m.flow('G_it', 'J_hyp', 'YES')
    m.flow('J_hyp', 'G_on2')
    m.flow('G_on2', 'J_train', 'YES', mode='loop', via=ARC2)
    m.flow('G_on2', 'J_val' if plus else 'T_val', 'NO')
    m.flow('T_val', 'G_vclf')
    m.flow('G_vclf', 'J_it', 'NO', mode='loop', via=BACK)
    m.flow('G_vclf', 'T_test', 'YES')
    reconfigure('T_test', None)
    for nid in ('G_note', 'J_risk', 'G_mem', 'G_pipe', 'J_val'):
        if nid in m.nodes:
            m.nodes[nid].fill, m.nodes[nid].stroke = NEW_FILL, NEW
    return m


def _agent(m, nid, task, cx, cy, h=90):
    m.node(nid, 'service', label(task), cx, cy, w=150, h=h)


def _agentic(m, variant):
    """The system of slide 5. The three analyses are in parallel, as in 2.8 and 2.10: the cost adds the three tasks, the
    cycle time counts only the longest one."""
    final = variant == 'TO-BE'
    BUS, TOP, A, B, C = 45, 40, 125, 330, 635
    UP, DOWN, D = B - 105, B + 105, C + 135                       # rows of the agents and of the question
    BC1, BC2, LOW = 520, 550, (D + 75 if final else C + 80)       # channels
    X = m.x
    m.node('start', 'start', 'START', 110, B, label='top')
    m.node('G_first', 'xor', 'FIRST SESSION?', 190, B, label='bottom')
    m.node('J_cfg', 'xor', '', 190, A)
    _agent(m, 'A_sug', 'SUGGEST PREFERENCES AND STOCKS', 325, A)
    m.node('T_pref', 'user', label('SET PREFERENCES'), 505, A)
    m.node('J_main', 'xor', '', 625, B)
    _agent(m, 'A_get', 'GET STOCK API DATA', 755, B)
    m.node('G_valid', 'xor', 'RAW SESSION VALID?', 885, B, label='top')
    m.node('S_ana', 'and', '', 985, B)
    for nid, task, y in (('A_com', 'SUMMARIZE COMPANY PERFORMANCE', UP), ('A_sen', 'SUMMARIZE MARKET SENTIMENT', B), ('A_tec', 'SUMMARIZE TECHNICAL SIGNALS', DOWN)):
        _agent(m, nid, task, 1115, y)
    m.node('J_ana', 'and', '', 1245, B)
    m.node('G_dev', 'xor', 'DEVELOPMENT PHASE?', 1345, B, label='top')
    m.node('G_suff', 'xor', 'SESSIONS SUFFICIENT?', 1475, B, label='top')
    m.node('G_model', 'xor', 'MODEL APPROVED?', 1605, B, label='right')
    if final:
        _agent(m, 'A_exp', 'EXPLAIN RESULTS', 215, C)
        m.node('J_app', 'xor', '', 345, C)
        m.node('T_app', 'user', label('APPROVE PROPOSAL'), 470, C)
        _agent(m, 'A_ans', 'ANSWER QUESTION', 470, D)
        m.node('T_ask', 'user', label('ASK QUESTION'), 645, D)
        m.node('G_ask', 'xor', 'QUESTION?', 775, C, label='top')
        x = 905
    else:
        m.node('T_dec', 'user', label('DECIDE INVESTMENT'), 215, C)
        x = 345
    m.node('G_eval', 'xor', 'EVALUATION PHASE?', x, C, label='bottom')
    m.node('G_lab', 'xor', 'LABELS SUFFICIENT?', x + 130, C, label='bottom')
    m.node('G_good', 'xor', 'CLASSIFIER GOOD?', x + 260, C, label='top')
    m.node('J_end', 'xor', '', x + 390 + (20 if final else 0), C)
    m.node('end', 'end', 'END', X('J_end') + 90, C, label='bottom')
    jx = X('J_end')
    m.flow('start', 'G_first')
    m.flow('G_first', 'J_cfg', 'YES', mode='v')
    m.flow('G_first', 'J_main', 'NO')
    m.flow('J_cfg', 'A_sug')
    m.flow('A_sug', 'T_pref')
    m.flow('T_pref', 'J_main', mode='hv')
    m.flow('J_main', 'A_get')
    m.flow('A_get', 'G_valid')
    m.flow('G_valid', 'S_ana', 'YES')
    m.flow('S_ana', 'A_com', mode='vh')
    m.flow('S_ana', 'A_sen')
    m.flow('S_ana', 'A_tec', mode='vh')
    m.flow('A_com', 'J_ana', mode='hv')
    m.flow('A_sen', 'J_ana')
    m.flow('A_tec', 'J_ana', mode='hv')
    m.flow('J_ana', 'G_dev')
    first = 'A_exp' if final else 'T_dec'
    m.flow('G_dev', first, 'NO', points=[(X('G_dev'), B + 25), (X('G_dev'), BC1), (105, BC1), (105, C), (X(first) - m.nodes[first].w / 2, C)])
    if final:
        m.flow('A_exp', 'J_app')
        m.flow('J_app', 'T_app')
        m.flow('T_app', 'G_ask')
        m.flow('G_ask', 'T_ask', 'YES', mode='vh')
        m.flow('T_ask', 'A_ans')
        m.flow('A_ans', 'J_app', mode='hv')
        m.flow('G_ask', 'G_eval', 'NO')
    else:
        m.flow('T_dec', 'G_eval')
    m.flow('G_eval', 'G_lab', 'YES')
    m.flow('G_lab', 'G_good', 'YES')
    m.flow('G_good', 'J_end', 'YES')
    m.flow('J_end', 'end')
    m.flow('G_dev', 'G_suff', 'YES')
    m.flow('G_suff', 'G_model', 'YES')
    for g, name, y in (('G_valid', 'NO', B + 25), ('G_suff', 'NO', B + 25), ('G_model', 'YES', B + 25), ('G_eval', 'NO', C - 25), ('G_lab', 'NO', C - 25)):
        m.flow(g, 'J_end', name, points=[(X(g), y), (X(g), BC2), (jx, BC2), (jx, C - 25)])
    m.flow('G_good', 'J_cfg', 'NO', points=[(X('G_good'), C + 25), (X('G_good'), LOW), (BUS, LOW), (BUS, A), (X('J_cfg') - 25, A)])
    m.flow('G_model', 'J_cfg', 'NO', points=[(X('G_model'), B - 25), (X('G_model'), TOP), (X('J_cfg'), TOP), (X('J_cfg'), A - 25)])
    return m


def branch(m, gid, name):
    """Id of the YES or NO flow of a gateway."""
    return next(f['id'] for f in m.seq if f['s'].id == gid and f['name'] == name)


def probabilities(variant):
    return PROB_ASIS if variant == 'AS-IS' else PROB_TOBE


def simulation_block(m, variant, kind='cost', prob=None, instances=INSTANCES):
    """BIMP data. kind='cost': duration in seconds = cost units +/- 5% (uniform), one pool of resources, 3,600 per
    hour, so that the cost calculated by BIMP is the cost in units. kind='log': settings of the brief for the log
    (100 tokens, 1 s and 1 EUR per task, 10 resources, 50% on every gateway)."""
    prob = prob or probabilities(variant)
    log = kind == 'log'
    if log:
        from usecases import ROLES
        res = [('QBP_' + r.replace(' ', '_'), r.title(), 10, 0) for r in ROLES]
    else:
        res = [('QBP_HUMANS', 'Human resources' if variant == 'AS-IS' else 'Humans and agents', 10, 3600)]
    elements, flows = [], []
    for n in m.nodes.values():
        if n.kind in ('user', 'service'):
            c = cost(task_of(n.name))
            d = ('FIXED', 1) if log else ('UNIFORM', round(c * 0.95, 4), round(c * 1.05, 4))
            rid = 'QBP_' + n.name.split(':')[0].replace(' ', '_') if log else 'QBP_HUMANS'
            elements.append((n.id, d, rid, 1 if log else None))
        elif n.kind == 'xor' and len(n.outgoing) > 1:
            p = 0.5 if log else prob[n.id]
            flows += [(branch(m, n.id, 'YES'), round(p, 8)), (branch(m, n.id, 'NO'), round(1 - p, 8))]
    return qbp_xml('qbp_stockminers_%s_%s' % (variant.replace('-', '').lower(), kind), LOG_TOKENS if log else instances, START,
                   ('FIXED', 60 if log else ARRIVAL), res, elements, flows)


FILES = [('4.1 CollapsedWorkflow_AS-IS.bpmn', 'AS-IS', None), ('4.2 Simulation_AS-IS.bpmn', 'AS-IS', 'cost'),
         ('4.3 CollapsedWorkflow_TO-BE.bpmn', 'TO-BE', None), ('4.4 Simulation_TO-BE.bpmn', 'TO-BE', 'cost'),
         ('4.4a Simulation_TO-BE step 1 (handoff).bpmn', 'STEP1', 'cost'),
         ('4.4b Simulation_TO-BE step 2 (service).bpmn', 'STEP2', 'cost'),
         ('4.5 Simulation_LogGeneration.bpmn', 'AS-IS', 'log'),
         ('5.7 ImprovedModel_NewCases.bpmn', 'IMPROVED', None)]
