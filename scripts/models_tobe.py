# -*- coding: utf-8 -*-
"""TO-BE models: the agentic system of the presentation "Agentic AI for stock analysis".

2.8 is slide 5 of the presentation as a BPMN model at handoff level, with the same names.
2.9 - 2.12 are its four processes at service level.  service task = done by an AI agent (LLM or API call),
script task = calculation, business rule task = fixed thresholds, user task = the investment professional.
"""
from bpmn_lib import Model
from usecases import ADM, COM, IP, SEN, TEC, label

FEA, CLA, RIS, PIP = 'FEATURE INTEGRATION MODULE', 'CLASSIFICATION MODULE', 'RISK & DECISION MODULE', 'MODEL TRAINING PIPELINE'


def system_handoff():
    m = Model('SYSTEM_TOBE', '2.8 STOCKMINERS, slide 5 in BPMN (handoff)')
    p = m.pool('P_SM', 'STOCKMINERS', 60, 40, 1930, 1100)
    y = 40
    for lid, name, h in (('L_IP', IP, 130), ('L_ADM', ADM, 200), ('L_COM', COM, 145), ('L_SEN', SEN, 130),
                         ('L_TEC', TEC, 115), ('L_FEA', FEA, 160), ('L_CLA', CLA, 110), ('L_RIS', RIS, 110)):
        p.lane(lid, name, y, h)
        y += h
    IPY, UP, A, C1, C2, C3, F, FL, CL, R = 105, 215, 310, 442, 580, 702, 820, 892, 975, 1085
    m.node('start', 'start', 'NEW SESSION', 158, A, p, 'L_ADM', event='timer')
    m.node('g_first', 'xor', 'FIRST SESSION?', 243, A, p, 'L_ADM', label='bottom')
    m.node('start2', 'start', 'NEW PREFERENCES REQUESTED', 310, UP, p, 'L_ADM', event='message', label='right')
    m.node('j_pref', 'xor', '', 310, IPY, p, 'L_IP')
    m.node('pref', 'user', label('SET PREFERENCES'), 430, IPY, p, 'L_IP')
    m.node('j_go', 'xor', '', 560, A, p, 'L_ADM')
    m.node('coord', 'service', 'GET STOCK API DATA AND COORDINATE AGENTS', 670, A, p, 'L_ADM', w=140, h=90)
    m.node('split', 'and', '', 785, A, p, 'L_ADM')
    m.node('a_com', 'service', 'ANALYZE COMPANY PERFORMANCE', 910, C1, p, 'L_COM', w=146)
    m.node('a_sen', 'service', 'ANALYZE MARKET SENTIMENT', 910, C2, p, 'L_SEN', w=146)
    m.node('a_tec', 'service', 'ANALYZE TECHNICAL INDICATORS', 910, C3, p, 'L_TEC', w=146)
    m.node('join', 'and', '', 1045, F, p, 'L_FEA')
    m.node('combine', 'script', 'VALIDATE AND COMBINE THE THREE ANALYSES', 1155, F, p, 'L_FEA', w=140, h=90)
    m.node('g_dev', 'xor', 'DEVELOPMENT PHASE?', 1285, F, p, 'L_FEA', label='top')
    m.node('e_dev', 'end', 'SESSION SENT', 1285, FL, p, 'L_FEA', event='message', label='left')
    m.node('predict', 'script', 'PREDICT BUY, HOLD AND SELL PROBABILITIES', 1400, CL, p, 'L_CLA', w=140, h=90)
    m.node('propose', 'script', 'CHECK RISK AND GENERATE FINAL PROPOSAL', 1560, R, p, 'L_RIS', w=140, h=90)
    m.node('explain', 'service', 'EXPLAIN RESULTS', 1560, A, p, 'L_ADM')
    m.node('j_app', 'xor', '', 1680, A, p, 'L_ADM')
    m.node('approve', 'user', IP + ': APPROVE PROPOSAL OR ASK QUESTION', 1680, IPY, p, 'L_IP', w=150)
    m.node('g_ask', 'xor', 'QUESTION?', 1820, IPY, p, 'L_IP', label='top')
    m.node('answer', 'service', 'ANSWER QUESTION', 1820, A, p, 'L_ADM')
    m.node('end', 'end', 'DECISION RECORDED', 1930, IPY, p, 'L_IP')
    m.flow('start', 'g_first')
    m.flow('g_first', 'j_pref', 'YES', mode='vh')
    m.flow('start2', 'j_pref', mode='v')
    m.flow('j_pref', 'pref')
    m.flow('pref', 'j_go', mode='hv')
    m.flow('g_first', 'j_go', 'NO')
    m.flow('j_go', 'coord')
    m.flow('coord', 'split')
    for a in ('a_com', 'a_sen', 'a_tec'):
        m.flow('split', a, mode='vh')
        m.flow(a, 'join', mode='hv')
    m.flow('join', 'combine')
    m.flow('combine', 'g_dev')
    m.flow('g_dev', 'e_dev', 'YES', mode='v')
    m.flow('g_dev', 'predict', 'NO', mode='hv')
    m.flow('predict', 'propose', mode='vh')
    m.flow('propose', 'explain', mode='v')
    m.flow('explain', 'j_app')
    m.flow('j_app', 'approve', mode='v')
    m.flow('approve', 'g_ask')
    m.flow('g_ask', 'answer', 'YES', mode='v')
    m.flow('answer', 'j_app')
    m.flow('g_ask', 'end', 'NO')
    q = m.pool('P_PIP', PIP, 60, 1200, 1930, 190)
    U, B, LOW = 1237, 1305, 1365
    m.node('p_start', 'start', 'SESSION RECEIVED', 700, B, q, event='message')
    m.node('p_train', 'script', 'STORE SESSION, TRAIN AND EVALUATE MODEL', 830, B, q, w=140, h=90)
    m.node('p_suff', 'xor', 'SESSIONS SUFFICIENT?', 960, B, q, label='bottom')
    m.node('p_stored', 'end', 'SESSION STORED', 960, U, q, label='right')
    m.node('p_model', 'xor', 'MODEL APPROVED?', 1130, B, q, label='top')
    m.node('p_ok', 'end', 'APPROVED MODEL SENT', 1370, B, q, event='message', label='right')
    m.node('p_no', 'end', 'NEW PREFERENCES REQUESTED', 310, B, q, event='message', label='left')
    m.flow('p_start', 'p_train')
    m.flow('p_train', 'p_suff')
    m.flow('p_suff', 'p_stored', 'NO', mode='v')
    m.flow('p_suff', 'p_model', 'YES')
    m.flow('p_model', 'p_ok', 'YES')
    m.flow('p_model', 'p_no', 'NO', mode='loop', via=LOW)
    m.message('e_dev', 'p_start', 'development session', points=[(1285, FL + 18), (1285, 1172), (700, 1172), (700, B - 18)],
              lab=(1000, 1160))
    m.message('p_ok', 'predict', 'approved model', x=1370, lab=(1328, 1112))
    m.message('p_no', 'start2', 'update preferences / request new analysis', x=310)
    return m


def preferences_service():
    m = Model('PREFERENCES_TOBE', '2.9 SET PREFERENCES (service)')
    p = m.pool('P_SETP', 'SET PREFERENCES', 60, 40, 1100, 360)
    p.lane('L_IP', IP, 40, 130).lane('L_ADM', ADM, 170, 230)
    H, A, L = 105, 250, 350
    m.row(A, 150, [('start', 'start', 'PREFERENCES NEEDED', {'event': 'message'}),
                   ('read', 'script', 'READ PAST PREFERENCES'),
                   ('suggest', 'service', 'SUGGEST PREFERENCES AND STOCKS', {'w': 130}),
                   ('pref', 'user', label('SET PREFERENCES'), {'y': H, 'lane': 'L_IP', 'dx': -30}),
                   ('save', 'script', 'SAVE PREFERENCES', {'dx': -30}), ('conf', 'script', 'CONFIGURE SYSTEM'),
                   ('end', 'end', 'SYSTEM CONFIGURED')], gap=55, pool=p, lane='L_ADM')
    m.store('memory', 'MEMORY UNIT', m.x('pref'), L, p, label='bottom')
    m.note('n_conf', 'Rate limits, error handling, weights, thresholds', m.x('conf') + 25, L + 8, p, w=170, h=44)
    m.annotate('conf', 'n_conf', [(m.x('conf'), A + 40), (m.x('conf'), L - 14)])
    m.flow('start', 'read')
    m.flow('read', 'suggest')
    m.flow('suggest', 'pref', mode='hv')
    m.flow('pref', 'save', mode='hv')
    m.flow('save', 'conf')
    m.flow('conf', 'end')
    mx = m.x('memory')
    m.reads('memory', 'read', [(mx - 25, L), (m.x('read'), L), (m.x('read'), A + 40)])
    m.writes('save', 'memory', [(m.x('save'), A + 40), (m.x('save'), L), (mx + 25, L)])
    m.pool('P_PIP', PIP, 60, 440, 340, 50, blackbox=True)
    m.message('P_PIP', 'start', 'only if a model is not approved', x=m.x('start'))
    return m


def analyze_service():
    m = Model('ANALYZE_TOBE', '2.10 ANALYZE STOCK (service)')
    p = m.pool('P_ANA', 'ANALYZE STOCK', 60, 40, 1600, 810)
    p.lane('L_ADM', ADM, 40, 230).lane('L_COM', COM, 270, 145).lane('L_SEN', SEN, 415, 130)
    p.lane('L_TEC', TEC, 545, 115).lane('L_FEA', FEA, 660, 190)
    A, B, C1, C2, C3, F, FL = 135, 225, 342, 480, 602, 730, 815
    m.row(A, 148, [('start', 'start', 'NEW SESSION', {'event': 'timer'}), ('get', 'service', 'GET STOCK API DATA'),
                   ('g_ok', 'xor', 'RAW SESSION VALID?', {'label': 'top'}), ('split', 'and', '')], gap=60, pool=p, lane='L_ADM')
    m.store('memory', 'MEMORY UNIT', m.x('get'), B, p, label='left')
    m.node('e_bad', 'end', 'SESSION DISCARDED', m.x('g_ok'), B, p, 'L_ADM', label='right')
    m.note('n_err', 'Rate limits and errors of the API are handled with the system configuration (wait, try again, discard)',
           m.x('split') + 260, 125, p, w=330, h=44)
    m.annotate('get', 'n_err', [(m.x('get'), A - 40), (m.x('get'), 60), (m.x('split') + 260, 60), (m.x('split') + 260, 103)])
    m.flow('start', 'get')
    m.flow('get', 'g_ok')
    m.flow('g_ok', 'e_bad', 'NO', mode='v')
    m.flow('g_ok', 'split', 'YES')
    m.reads('memory', 'get')
    x1, x2 = m.x('split') + 160, m.x('split') + 360
    for k, y, lane, t1, t2 in (
            ('com', C1, 'L_COM', 'READ INCOME STATEMENT, CASH FLOW, BALANCE SHEET, SHARES OUTSTANDING', 'SUMMARIZE COMPANY PERFORMANCE'),
            ('sen', C2, 'L_SEN', 'READ NEWS SENTIMENT, MARKET TRENDS, CONGRESS TRADING, INSIDER TRANSACTIONS', 'SUMMARIZE MARKET SENTIMENT'),
            ('tec', C3, 'L_TEC', 'READ OHLCV PRICE DATA, CALCULATE SMA AND EMA, RSI, BOLLINGER BANDS', 'SUMMARIZE TECHNICAL SIGNALS')):
        m.node(k + '1', 'script', t1, x1, y, p, lane, w=210)
        m.node(k + '2', 'service', t2, x2, y, p, lane, w=130)
        m.flow('split', k + '1', mode='vh')
        m.flow(k + '1', k + '2')
    m.row(F, x2 + 100, [('join', 'and', ''), ('valid', 'script', 'VALIDATE THE THREE ANALYSES'), ('combine', 'script', 'COMBINE THE 12 FEATURES'),
                        ('g_dev', 'xor', 'DEVELOPMENT PHASE?', {'label': 'top'}),
                        ('e_prod', 'end', 'SESSION SENT', {'event': 'message', 'label': 'top', 'dx': 20})], gap=50, pool=p, lane='L_FEA')
    m.node('e_dev', 'end', 'SESSION SENT', m.x('g_dev'), FL, p, 'L_FEA', event='message', label='left')
    for k in ('com', 'sen', 'tec'):
        m.flow(k + '2', 'join', mode='hv')
    m.flow('join', 'valid')
    m.flow('valid', 'combine')
    m.flow('combine', 'g_dev')
    m.flow('g_dev', 'e_dev', 'YES', mode='v')
    m.flow('g_dev', 'e_prod', 'NO')
    m.pool('P_PIP', PIP, m.x('g_dev') - 200, 890, 230, 50, blackbox=True)
    m.pool('P_CLA', CLA, m.x('g_dev') + 45, 890, 1660 - m.x('g_dev') - 45, 50, blackbox=True)
    m.message('e_dev', 'P_PIP', None, x=m.x('e_dev'))
    m.message('e_prod', 'P_CLA', None, x=m.x('e_prod'))
    return m


def decide_service():
    m = Model('DECIDE_TOBE', '2.11 DECIDE INVESTMENT (service)')
    p = m.pool('P_DEC', 'DECIDE INVESTMENT', 60, 40, 1800, 680)
    p.lane('L_IP', IP, 40, 150).lane('L_ADM', ADM, 190, 200).lane('L_CLA', CLA, 390, 150).lane('L_RIS', RIS, 540, 180)
    H, A, B, C, R, N = 125, 255, 350, 470, 600, 685
    m.node('start', 'start', 'PREPARED SESSION RECEIVED', 170, C, p, 'L_CLA', event='message')
    m.node('predict', 'script', 'PREDICT BUY, HOLD AND SELL PROBABILITIES', 310, C, p, 'L_CLA', w=140, h=90)
    m.row(R, 395, [('calc', 'script', 'CALCULATE RISK INDICATORS'), ('limits', 'rule', 'CHECK RISK CONSTRAINTS'),
                   ('apply', 'rule', 'APPLY INVESTMENT PREFERENCES'), ('propose', 'script', 'GENERATE FINAL PROPOSAL')],
          gap=34, pool=p, lane='L_RIS')
    m.note('n_calc', 'Volatility, drawdown, ATR, liquidity', m.x('calc') + 20, N, p, w=160, h=40)
    m.annotate('calc', 'n_calc', [(m.x('calc'), R + 40), (m.x('calc'), N - 20)])
    m.note('n_apply', 'Weights and thresholds of the professional', m.x('apply') + 20, N, p, w=160, h=40)
    m.annotate('apply', 'n_apply', [(m.x('apply'), R + 40), (m.x('apply'), N - 20)])
    m.node('explain', 'service', 'EXPLAIN RESULTS', 1040, A, p, 'L_ADM')
    m.node('j_app', 'xor', '', 1160, A, p, 'L_ADM')
    m.node('approve', 'user', label('APPROVE PROPOSAL'), 1160, H, p, 'L_IP')
    m.node('g_ask', 'xor', 'QUESTION?', 1295, H, p, 'L_IP', label='bottom')
    m.node('ask', 'user', label('ASK QUESTION'), 1420, H, p, 'L_IP')
    m.node('answer', 'service', 'ANSWER QUESTION', 1420, A, p, 'L_ADM')
    m.node('save', 'script', 'SAVE DECISION', 1570, A, p, 'L_ADM')
    m.store('memory', 'MEMORY UNIT', 1570, B, p, label='left')
    m.node('g_eval', 'xor', 'EVALUATION PHASE?', 1680, A, p, 'L_ADM', label='top')
    m.node('e_eval', 'end', 'EXPERT LABEL SENT', 1680, B, p, 'L_ADM', event='message', label='right')
    m.node('end', 'end', 'DECISION RECORDED', 1790, A, p, 'L_ADM')
    m.flow('start', 'predict')
    m.flow('predict', 'calc', mode='hv')
    m.flow('calc', 'limits')
    m.flow('limits', 'apply')
    m.flow('apply', 'propose')
    m.flow('propose', 'explain', mode='hv')
    m.flow('explain', 'j_app')
    m.flow('j_app', 'approve', mode='v')
    m.flow('approve', 'g_ask')
    m.flow('g_ask', 'ask', 'YES')
    m.flow('ask', 'answer', mode='v')
    m.flow('answer', 'j_app')
    m.flow('g_ask', 'save', 'NO', mode='loop', via=62)
    m.flow('save', 'g_eval')
    m.flow('g_eval', 'e_eval', 'YES', mode='v')
    m.flow('g_eval', 'end', 'NO')
    m.writes('save', 'memory')
    m.pool('P_FEA', FEA, 60, 760, 210, 50, blackbox=True)
    m.pool('P_PIP', PIP, 285, 760, 1575, 50, blackbox=True)
    m.message('P_FEA', 'start', None, x=170)
    m.message('P_PIP', 'predict', 'approved model', x=310, lab=(262, 630))
    m.message('e_eval', 'P_PIP', None, x=1680)
    return m


def train_service():
    m = Model('TRAIN_TOBE', '2.12 TRAIN MODEL (service)')
    m.pool('P_FEA', FEA, 60, 40, 230, 50, blackbox=True)
    p = m.pool('P_PIP', PIP, 60, 130, 1870, 490)
    p.lane('L_TRA', 'TRAINING MODULE', 130, 270).lane('L_EVA', 'MODEL EVALUATION', 400, 220)
    A, B, E, EL = 205, 310, 470, 570
    m.row(A, 150, [('start', 'start', 'SESSION RECEIVED', {'event': 'message'}), ('store', 'script', 'STORE SESSION'),
                   ('g_suff', 'xor', 'SESSIONS SUFFICIENT?', {'label': 'top'}), ('check', 'rule', 'CHECK BALANCE AND COVERAGE'),
                   ('g_bal', 'xor', 'BALANCED AND COVERED?', {'label': 'top'}), ('add', 'script', 'ADD SESSIONS OF SIMILAR STOCKS', {'y': B, 'w': 140, 'h': 86}),
                   ('join', 'xor', ''), ('sets', 'script', 'GENERATE LEARNING SETS'),
                   ('hyper', 'script', 'LOAD BEST HYPERPARAMETERS', {'w': 146}), ('train', 'script', 'TRAIN WITH EARLY STOPPING'),
                   ('test', 'rule', 'VALIDATE AND TEST MODEL', {'y': E, 'lane': 'L_EVA', 'dx': -20}),
                   ('g_model', 'xor', 'MODEL APPROVED?', {'y': E, 'lane': 'L_EVA', 'label': 'top'}),
                   ('e_ok', 'end', 'APPROVED MODEL SENT', {'y': E, 'lane': 'L_EVA', 'event': 'message', 'label': 'top', 'dx': 25})],
          gap=48, pool=p, lane='L_TRA')
    m.store('memory', 'MEMORY UNIT', m.x('store'), B, p, label='left')
    m.node('e_stored', 'end', 'SESSION STORED', m.x('g_suff'), B, p, 'L_TRA', label='right')
    m.node('e_no', 'end', 'NEW PREFERENCES REQUESTED', m.x('g_model'), EL, p, 'L_EVA', event='message', label='right')
    m.flow('start', 'store')
    m.flow('store', 'g_suff')
    m.flow('g_suff', 'e_stored', 'NO', mode='v')
    m.flow('g_suff', 'check', 'YES')
    m.flow('check', 'g_bal')
    m.flow('g_bal', 'join', 'YES')
    m.flow('g_bal', 'add', 'NO', mode='vh')
    m.flow('add', 'join', mode='hv')
    m.flow('join', 'sets')
    m.flow('sets', 'hyper')
    m.flow('hyper', 'train')
    m.flow('train', 'test', mode='hv')
    m.flow('test', 'g_model')
    m.flow('g_model', 'e_ok', 'YES')
    m.flow('g_model', 'e_no', 'NO', mode='v')
    m.writes('store', 'memory')
    m.reads('memory', 'add', [(m.x('memory'), B + 25), (m.x('memory'), 382), (m.x('add'), 382), (m.x('add'), B + 43)])
    # second start: the model in use is checked with the decisions of the professional
    m.row(E, 150, [('start2', 'start', 'EXPERT LABEL RECEIVED', {'event': 'message', 'label': 'top'}), ('label', 'script', 'STORE LABEL'),
                   ('g_lab', 'xor', 'LABELS SUFFICIENT?', {'label': 'top'}),
                   ('compare', 'rule', 'COMPARE DECISIONS AND PREDICTIONS'), ('g_good', 'xor', 'MODEL STILL GOOD?', {'label': 'top'}),
                   ('e_good', 'end', 'MODEL KEPT', {'dx': 20})], gap=48, pool=p, lane='L_EVA')
    m.node('e_lab', 'end', 'LABEL STORED', m.x('g_lab'), EL, p, 'L_EVA', label='right')
    m.node('e_bad', 'end', 'NEW PREFERENCES REQUESTED', m.x('g_good'), EL, p, 'L_EVA', event='message', label='right')
    m.flow('start2', 'label')
    m.flow('label', 'g_lab')
    m.flow('g_lab', 'e_lab', 'NO', mode='v')
    m.flow('g_lab', 'compare', 'YES')
    m.flow('compare', 'g_good')
    m.flow('g_good', 'e_good', 'YES')
    m.flow('g_good', 'e_bad', 'NO', mode='v')
    x_ok = m.x('e_ok')
    m.pool('P_ADM', ADM, 60, 660, x_ok - 170, 50, blackbox=True)
    m.pool('P_CLA', CLA, x_ok - 95, 660, 1930 - x_ok + 95, 50, blackbox=True)
    m.message('P_FEA', 'start', None, x=m.x('start'))
    m.message('P_ADM', 'start2', None, x=m.x('start2'))
    m.message('e_bad', 'P_ADM', None, x=m.x('e_bad'))
    m.message('e_no', 'P_ADM', None, x=m.x('e_no'))
    m.message('e_ok', 'P_CLA', None, x=x_ok)
    return m


TOBE_MODELS = [
    ('2.8 STOCKMINERS (slide 5 in BPMN)', system_handoff, None),
    ('2.9 SET PREFERENCES', None, preferences_service),
    ('2.10 ANALYZE STOCK', None, analyze_service),
    ('2.11 DECIDE INVESTMENT', None, decide_service),
    ('2.12 TRAIN MODEL', None, train_service),
]
