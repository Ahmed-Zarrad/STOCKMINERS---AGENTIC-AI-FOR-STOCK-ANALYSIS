# -*- coding: utf-8 -*-
"""AS-IS models: seven processes, each at handoff level (level 1) and at service level (level 2).

They follow the reference factory of the course. The process DECIDE INVESTMENT is added, because the
presentation starts from the work of the investment professional.
"""
from bpmn_lib import Model
from usecases import AN, DA, IP, SC, label

FEATURES = {
    'COMPANY PERFORMANCE': ['Income Statement', 'Cash Flow', 'Balance Sheet', 'Shares Outstanding'],
    'MARKET SENTIMENT': ['News Sentiment', 'Market Trends', 'Congress Trading', 'Insider Transactions'],
    'TECHNICAL ANALYSIS': ['OHLCV Price Data', 'SMA and EMA', 'RSI', 'Bollinger Bands'],
}


# ==============================================================================================
# 2.1  CONFIGURE SYSTEMS
# ==============================================================================================
def configure_handoff():
    m = Model('CONFIGURE_H', '2.1 CONFIGURE SYSTEMS (handoff)')
    p = m.pool('P_CONFIGURE', 'CONFIGURE SYSTEMS', 60, 40, 800, 610)
    lanes = [('L_MSG', 'MESSAGING SYSTEM', 90), ('L_DA', DA, 130), ('L_AN', AN, 130), ('L_SC', SC, 130), ('L_IP', IP, 130)]
    y, mid = 40, {}
    for lid, name, h in lanes:
        p.lane(lid, name, y, h)
        mid[lid] = y + h / 2
        y += h
    m.node('start', 'start', 'CONFIGURATION RECEIVED', 170, 75, p, 'L_MSG', event='message')
    m.node('split', 'and', '', 290, 75, p, 'L_MSG')
    m.node('join', 'and', '', 650, 75, p, 'L_MSG')
    m.node('end', 'end', 'CONFIGURATION COMPLETED', 770, 75, p, 'L_MSG', event='message')
    m.flow('start', 'split')
    for tid, lid, name in (
            ('t_da', 'L_DA', DA + ': CONFIGURE INGESTION, PREPARATION AND CLASSIFICATION SYSTEMS'),
            ('t_an', 'L_AN', AN + ': CONFIGURE SEGREGATION AND EVALUATION SYSTEMS'),
            ('t_sc', 'L_SC', SC + ': CONFIGURE DEVELOPMENT SYSTEM'),
            ('t_ip', 'L_IP', IP + ': CONFIGURE CLIENT-SIDE SYSTEMS')):
        m.node(tid, 'user', name, 470, mid[lid], p, lid, w=204, h=104)
        m.flow('split', tid, mode='vh')
        m.flow(tid, 'join', mode='hv')
    m.flow('join', 'end')
    return m


def configure_service():
    m = Model('CONFIGURE_S', '2.1 CONFIGURE SYSTEMS (service)')
    p = m.pool('P_CONFIGURE', 'CONFIGURE SYSTEMS', 60, 40, 800, 860)
    p.lane('L_MSG', 'MESSAGING SYSTEM', 40, 90)
    systems = [('INGESTION SYSTEM', 'CONFIGURE INGESTION SYSTEM'), ('PREPARATION SYSTEM', 'CONFIGURE PREPARATION SYSTEM'),
               ('SEGREGATION SYSTEM', 'CONFIGURE SEGREGATION SYSTEM'), ('DEVELOPMENT SYSTEM', 'CONFIGURE DEVELOPMENT SYSTEM'),
               ('CLASSIFICATION SYSTEM', 'CONFIGURE CLASSIFICATION SYSTEM'), ('EVALUATION SYSTEM', 'CONFIGURE EVALUATION SYSTEM'),
               ('CLIENT-SIDE SYSTEMS', 'CONFIGURE CLIENT-SIDE SYSTEMS')]
    for i, (sysname, task) in enumerate(systems):
        p.lane('L%d' % i, sysname, 130 + 110 * i, 110)
    m.node('start', 'start', 'CONFIGURATION RECEIVED', 170, 75, p, 'L_MSG', event='message')
    m.node('split', 'and', '', 290, 75, p, 'L_MSG')
    m.node('join', 'and', '', 650, 75, p, 'L_MSG')
    m.node('end', 'end', 'CONFIGURATION COMPLETED', 770, 75, p, 'L_MSG', event='message')
    m.flow('start', 'split')
    for i, (sysname, task) in enumerate(systems):
        tid = 't%d' % i
        m.node(tid, 'user', label(task), 470, 130 + 110 * i + 55, p, 'L%d' % i, w=200, h=90)
        m.flow('split', tid, mode='vh')
        m.flow(tid, 'join', mode='hv')
    m.flow('join', 'end')
    return m


# ==============================================================================================
# 2.2  PREPARE SESSION
# ==============================================================================================
def prepare_handoff():
    m = Model('PREPARE_H', '2.2 PREPARE SESSION (handoff)')
    m.pool('P_CLIENT', 'CLIENT-SIDE SYSTEMS', 60, 40, 190, 50, blackbox=True)
    m.pool('P_EVAL', 'EVALUATION SYSTEM', 540, 40, 200, 50, blackbox=True)
    p = m.pool('P_PREPARE', 'PREPARE SESSION', 60, 130, 960, 400)
    p.lane('L_ING', 'INGESTION SYSTEM', 130, 210).lane('L_PRE', 'PREPARATION SYSTEM', 340, 190)
    m.pool('P_SEG', 'SEGREGATION SYSTEM', 680, 570, 160, 50, blackbox=True)
    m.pool('P_CLASS', 'CLASSIFICATION SYSTEM', 860, 570, 170, 50, blackbox=True)
    m.node('start', 'start', 'RECORD RECEIVED', 170, 200, p, 'L_ING', event='message')
    m.node('build', 'script', 'STORE RECORD AND BUILD RAW SESSION', 310, 200, p, 'L_ING', w=140, h=90)
    m.node('g_ready', 'xor', 'VALID RAW SESSION READY?', 460, 200, p, 'L_ING', label='top')
    m.node('e_no', 'end', 'NO VALID SESSION YET', 460, 295, p, 'L_ING', label='right')
    m.node('send', 'send', 'SEND RAW SESSION (IN EVALUATION ALSO THE EXPERT LABEL)', 640, 200, p, 'L_ING', w=160, h=90)
    m.node('prepare', 'script', 'CLEAN RAW SESSION AND EXTRACT FEATURES', 640, 410, p, 'L_PRE', w=140, h=90)
    m.node('g_dev', 'xor', 'DEVELOPMENT PHASE?', 780, 410, p, 'L_PRE', label='top')
    m.node('e_dev', 'end', 'PREPARED SESSION SENT', 780, 495, p, 'L_PRE', event='message', label='left')
    m.node('e_prod', 'end', 'PREPARED SESSION SENT', 945, 410, p, 'L_PRE', event='message', label='top')
    m.flow('start', 'build')
    m.flow('build', 'g_ready')
    m.flow('g_ready', 'e_no', 'NO', mode='v')
    m.flow('g_ready', 'send', 'YES')
    m.flow('send', 'prepare', mode='v')
    m.flow('prepare', 'g_dev')
    m.flow('g_dev', 'e_dev', 'YES', mode='v')
    m.flow('g_dev', 'e_prod', 'NO')
    m.message('P_CLIENT', 'start', 'record', x=170)
    m.message('send', 'P_EVAL', 'expert label, only in evaluation', x=640)
    m.message('e_dev', 'P_SEG', None, x=780)
    m.message('e_prod', 'P_CLASS', None, x=945)
    return m


def prepare_service():
    m = Model('PREPARE_S', '2.2 PREPARE SESSION (service)')
    m.pool('P_CLIENT', 'CLIENT-SIDE SYSTEMS', 60, 40, 700, 50, blackbox=True)
    m.pool('P_EVAL', 'EVALUATION SYSTEM', 1170, 40, 480, 50, blackbox=True)
    a = m.pool('P_ING', 'INGESTION SYSTEM', 60, 130, 1590, 320)
    b = m.pool('P_PRE', 'PREPARATION SYSTEM', 60, 490, 1590, 230)
    m.pool('P_SEG', 'SEGREGATION SYSTEM', 840, 760, 200, 50, blackbox=True)
    m.pool('P_CLASS', 'CLASSIFICATION SYSTEM', 1100, 760, 220, 50, blackbox=True)
    U, A, L = 175, 275, 385
    m.row(A, 115, [('start', 'start', 'RECORD RECEIVED', {'event': 'message'}),
                   ('store', 'script', 'STORE RECORD'), ('g_suff', 'xor', 'RECORDS SUFFICIENT?'),
                   ('create', 'script', 'CREATE RAW SESSION'), ('remove', 'script', 'REMOVE RECORDS'),
                   ('mark', 'script', 'MARK MISSING SAMPLES'), ('g_valid', 'xor', 'RAW SESSION VALID?', {'label': 'top'}),
                   ('g_eval', 'xor', 'EVALUATION PHASE?', {'label': 'bottom'}),
                   ('send', 'send', 'SEND LABEL TO EVALUATION SYSTEM', {'y': U + 6, 'dx': -20}), ('join', 'xor', '', {'dx': -20}),
                   ('e_sent', 'end', 'RAW SESSION SENT', {'event': 'message', 'label': 'top'})], gap=65, pool=a)
    m.node('e_stored', 'end', 'RECORD STORED', m.x('g_suff'), U, a, label='right')
    m.node('discard', 'script', 'DISCARD RAW SESSION', m.x('g_valid') + 5, L, a)
    m.node('e_inv', 'end', 'INVALID RAW SESSION', m.x('g_valid') + 170, L, a, label='right')
    m.store('buffer', 'RECORDS BUFFER', m.x('create'), L, a, label='bottom')
    m.note('n_rec', 'Records of a raw session: 3 in production; 4 in development (+ past decision) and in evaluation (+ new decision)',
           m.x('create') + 120, 173, a, w=330, h=58)
    m.annotate('create', 'n_rec', [(m.x('create'), A - 40), (m.x('create'), 202)])
    m.flow('start', 'store')
    m.flow('store', 'g_suff')
    m.flow('g_suff', 'e_stored', 'NO', mode='v')
    m.flow('g_suff', 'create', 'YES')
    m.flow('create', 'remove')
    m.flow('remove', 'mark')
    m.flow('mark', 'g_valid')
    m.flow('g_valid', 'g_eval', 'YES')
    m.flow('g_eval', 'send', 'YES', mode='vh')
    m.flow('g_eval', 'join', 'NO')
    m.flow('send', 'join', mode='hv')
    m.flow('join', 'e_sent')
    m.flow('g_valid', 'discard', 'NO', points=[(m.x('g_valid'), A + 25), (m.x('g_valid'), L - 40)])
    m.flow('discard', 'e_inv')
    bx = m.x('buffer')
    m.writes('store', 'buffer', [(m.x('store'), A + 40), (m.x('store'), L), (bx - 25, L)])
    m.reads('buffer', 'create', [(bx, L - 25), (bx, A + 40)])
    m.writes('remove', 'buffer', [(m.x('remove'), A + 40), (m.x('remove'), L), (bx + 25, L)])
    B1, B2 = 570, 670
    m.row(B1, 115, [('p_start', 'start', 'RAW SESSION RECEIVED', {'event': 'message'}),
                    ('fill', 'script', 'CORRECT MISSING SAMPLES'), ('outliers', 'script', 'CORRECT ABSOLUTE OUTLIERS'),
                    ('features', 'script', 'EXTRACT FEATURES'), ('g_dev', 'xor', 'DEVELOPMENT PHASE?', {'dx': 240, 'label': 'top'}),
                    ], gap=65, pool=b)
    m.node('e_dev', 'end', 'PREPARED SESSION SENT', m.x('g_dev'), B2, b, event='message', label='left')
    m.node('e_prod', 'end', 'PREPARED SESSION SENT', 1210, B1, b, event='message', label='top')
    txt = 'The 12 features of the presentation: ' + ' / '.join(', '.join(v) for v in FEATURES.values())
    m.note('n_feat', txt, m.x('features') + 60, 682, b, w=430, h=72)
    m.annotate('features', 'n_feat', [(m.x('features'), B1 + 40), (m.x('features'), 646)])
    m.flow('p_start', 'fill')
    m.flow('fill', 'outliers')
    m.flow('outliers', 'features')
    m.flow('features', 'g_dev')
    m.flow('g_dev', 'e_dev', 'YES', mode='v')
    m.flow('g_dev', 'e_prod', 'NO')
    m.message('P_CLIENT', 'start', 'company, sentiment and price record (+ decision in development and evaluation)', x=m.x('start'))
    m.message('send', 'P_EVAL', None, x=m.x('send'))
    m.message('e_sent', 'p_start', 'raw session', points=[(m.x('e_sent') + 18, A), (1625, A), (1625, 470), (m.x('p_start'), 470),
                                                 (m.x('p_start'), B1 - 18)])
    m.message('e_dev', 'P_SEG', None, x=m.x('e_dev'))
    m.message('e_prod', 'P_CLASS', None, x=m.x('e_prod'))
    return m


# ==============================================================================================
# 2.3  GENERATE LEARNING SETS
# ==============================================================================================
def sets_handoff():
    m = Model('SETS_H', '2.3 GENERATE LEARNING SETS (handoff)')
    p = m.pool('P_SETS', 'GENERATE LEARNING SETS', 60, 40, 1360, 350)
    p.lane('L_AN', AN, 40, 130).lane('L_SEG', 'SEGREGATION SYSTEM', 170, 220)
    H, A, B = 105, 240, 345
    m.pool('P_PRE', 'PREPARATION SYSTEM', 60, 430, 260, 50, blackbox=True)
    m.pool('P_MSG', 'MESSAGING SYSTEM', 600, 430, 560, 50, blackbox=True)
    m.pool('P_DEV', 'DEVELOPMENT SYSTEM', 1220, 430, 200, 50, blackbox=True)
    m.node('start', 'start', 'PREPARED SESSION RECEIVED', 170, A, p, 'L_SEG', event='message', label='top')
    m.node('store', 'script', 'STORE PREPARED SESSION', 300, A, p, 'L_SEG', w=140, h=90)
    m.node('g_suff', 'xor', 'SESSIONS SUFFICIENT?', 430, A, p, 'L_SEG', label='top')
    m.node('e_stored', 'end', 'SESSION STORED', 430, B, p, 'L_SEG', label='left')
    m.node('rep_bal', 'script', 'REPORT BALANCING', 560, A, p, 'L_SEG')
    m.node('check_bal', 'user', label('CHECK DATA BALANCING'), 560, H, p, 'L_AN')
    m.node('g_bal', 'xor', 'CLASSES BALANCED?', 700, H, p, 'L_AN', label='top')
    m.node('e_conf1', 'end', 'CONFIGURATION SENT', 700, B, p, 'L_SEG', event='message', label='left')
    m.node('coverage', 'script', 'REPORT COVERAGE', 820, A, p, 'L_SEG')
    m.node('check_cov', 'user', label('CHECK COVERAGE'), 960, H, p, 'L_AN')
    m.node('g_cov', 'xor', 'COVERAGE SATISFIED?', 1100, H, p, 'L_AN', label='top')
    m.node('e_conf2', 'end', 'CONFIGURATION SENT', 1100, B, p, 'L_SEG', event='message', label='left')
    m.node('generate', 'script', 'GENERATE LEARNING SETS', 1220, A, p, 'L_SEG')
    m.node('e_sent', 'end', 'SETS SENT', 1350, A, p, 'L_SEG', event='message', label='top')
    m.flow('start', 'store')
    m.flow('store', 'g_suff')
    m.flow('g_suff', 'e_stored', 'NO', mode='v')
    m.flow('g_suff', 'rep_bal', 'YES')
    m.flow('rep_bal', 'check_bal', mode='v')
    m.flow('check_bal', 'g_bal')
    m.flow('g_bal', 'e_conf1', 'NO', mode='v')
    m.flow('g_bal', 'coverage', 'YES', mode='hv')
    m.flow('coverage', 'check_cov', mode='hv')
    m.flow('check_cov', 'g_cov')
    m.flow('g_cov', 'e_conf2', 'NO', mode='v')
    m.flow('g_cov', 'generate', 'YES', mode='hv')
    m.flow('generate', 'e_sent')
    m.message('P_PRE', 'start', None, x=170)
    m.message('e_conf1', 'P_MSG', None, x=700)
    m.message('e_conf2', 'P_MSG', None, x=1100)
    m.message('e_sent', 'P_DEV', None, x=1350)
    return m


def sets_service():
    m = Model('SETS_S', '2.3 GENERATE LEARNING SETS (service)')
    p = m.pool('P_SEGREGATION', 'SEGREGATION SYSTEM', 60, 40, 1640, 270)
    A, B = 125, 245
    m.row(A, 110, [('start', 'start', 'PREPARED SESSION RECEIVED', {'event': 'message', 'label': 'top'}),
                   ('store', 'script', 'STORE PREPARED SESSION'), ('g_suff', 'xor', 'SESSIONS SUFFICIENT?', {'label': 'top'}),
                   ('rep_bal', 'script', 'GENERATE BALANCING REPORT'), ('check_bal', 'user', label('CHECK DATA BALANCING')),
                   ('g_bal', 'xor', 'CLASSES BALANCED?', {'label': 'top'}), ('rep_cov', 'script', 'GENERATE COVERAGE REPORT'),
                   ('check_cov', 'user', label('CHECK COVERAGE')), ('g_cov', 'xor', 'COVERAGE SATISFIED?', {'label': 'top'}),
                   ('generate', 'script', 'GENERATE LEARNING SETS'), ('e_sent', 'end', 'SETS SENT', {'event': 'message', 'label': 'top'})],
          gap=52, pool=p)
    m.store('sessions', 'PREPARED SESSIONS', m.x('store'), B, p, label='left')
    m.node('e_stored', 'end', 'SESSION STORED', m.x('g_suff'), B, p, label='right')
    m.node('e_conf1', 'end', 'CONFIGURATION SENT', m.x('g_bal'), B, p, event='message', label='right')
    m.node('e_conf2', 'end', 'CONFIGURATION SENT', m.x('g_cov'), B, p, event='message', label='right')
    for s, t, n, mode in (('start', 'store', None, 'h'), ('store', 'g_suff', None, 'h'), ('g_suff', 'e_stored', 'NO', 'v'),
                          ('g_suff', 'rep_bal', 'YES', 'h'), ('rep_bal', 'check_bal', None, 'h'), ('check_bal', 'g_bal', None, 'h'),
                          ('g_bal', 'e_conf1', 'NO', 'v'), ('g_bal', 'rep_cov', 'YES', 'h'), ('rep_cov', 'check_cov', None, 'h'),
                          ('check_cov', 'g_cov', None, 'h'), ('g_cov', 'e_conf2', 'NO', 'v'), ('g_cov', 'generate', 'YES', 'h'),
                          ('generate', 'e_sent', None, 'h')):
        m.flow(s, t, n, mode=mode)
    m.writes('store', 'sessions')
    m.reads('sessions', 'rep_bal', [(m.x('sessions'), B + 25), (m.x('sessions'), 292), (m.x('rep_bal'), 292), (m.x('rep_bal'), A + 40)])
    m.pool('P_PRE', 'PREPARATION SYSTEM', 60, 350, 220, 50, blackbox=True)
    m.pool('P_MSG', 'MESSAGING SYSTEM', m.x('g_bal') - 150, 350, m.x('g_cov') - m.x('g_bal') + 300, 50, blackbox=True)
    m.pool('P_DEV', 'DEVELOPMENT SYSTEM', 1520, 350, 180, 50, blackbox=True)
    m.message('P_PRE', 'start', None, x=m.x('start'))
    m.message('e_conf1', 'P_MSG', None, x=m.x('e_conf1'))
    m.message('e_conf2', 'P_MSG', None, x=m.x('e_conf2'))
    m.message('e_sent', 'P_DEV', None, x=m.x('e_sent'))
    return m


# ==============================================================================================
# 2.4  DEVELOP CLASSIFIER
# ==============================================================================================
def develop_handoff():
    m = Model('DEVELOP_H', '2.4 DEVELOP CLASSIFIER (handoff)')
    p = m.pool('P_DEVELOP', 'DEVELOP CLASSIFIER', 60, 40, 1910, 460)
    p.lane('L_SC', SC, 40, 135).lane('L_DEV', 'DEVELOPMENT SYSTEM', 175, 185).lane('L_CLASS', 'CLASSIFICATION SYSTEM', 360, 140)
    H, A, C = 110, 245, 430
    m.node('start', 'start', 'SETS RECEIVED', 165, A, p, 'L_DEV', event='message', label='top')
    m.node('j_avg', 'xor', '', 240, A, p, 'L_DEV')
    m.node('avg', 'script', 'SET AVERAGE HYPERPARAMETERS', 355, A, p, 'L_DEV', w=146)
    m.node('set_it', 'user', label('SET #ITERATIONS'), 490, H, p, 'L_SC')
    m.node('j_it', 'xor', '', 490, A, p, 'L_DEV')
    m.node('train', 'script', 'TRAIN CLASSIFIER AND PLOT ERROR', 720, A, p, 'L_DEV')
    m.node('plot', 'user', label('CHECK LEARNING PLOT'), 855, H, p, 'L_SC')
    m.node('g_it', 'xor', '#ITERATIONS FINE?', 990, H, p, 'L_SC', label='top')
    m.node('search', 'script', 'SEARCH HYPERPARAMETERS', 1100, A, p, 'L_DEV', w=146)
    m.node('val', 'user', label('CHECK VALIDATION RESULTS'), 1240, H, p, 'L_SC')
    m.node('g_val', 'xor', 'VALID CLASSIFIER?', 1375, H, p, 'L_SC', label='top')
    m.node('test', 'script', 'TEST CLASSIFIER', 1490, A, p, 'L_DEV')
    m.node('check', 'user', label('CHECK TEST RESULTS'), 1625, H, p, 'L_SC')
    m.node('g_test', 'xor', 'TEST PASSED?', 1760, H, p, 'L_SC', label='top')
    m.node('e_fail', 'end', 'CONFIGURATION SENT', 1880, A, p, 'L_DEV', event='message')
    m.node('deploy', 'script', 'DEPLOY CLASSIFIER', 1760, C, p, 'L_CLASS')
    m.node('e_ok', 'end', 'CONFIGURATION SENT', 1880, C, p, 'L_CLASS', event='message')
    m.flow('start', 'j_avg')
    m.flow('j_avg', 'avg')
    m.flow('avg', 'j_it')
    m.flow('j_it', 'set_it', mode='v')
    m.flow('set_it', 'train', mode='hv')
    m.flow('train', 'plot', mode='hv')
    m.flow('plot', 'g_it')
    m.flow('g_it', 'j_it', 'NO', mode='loop', via=315)
    m.flow('g_it', 'search', 'YES', mode='hv')
    m.flow('search', 'val', mode='hv')
    m.flow('val', 'g_val')
    m.flow('g_val', 'j_avg', 'NO', mode='loop', via=340)
    m.flow('g_val', 'test', 'YES', mode='hv')
    m.flow('test', 'check', mode='hv')
    m.flow('check', 'g_test')
    m.flow('g_test', 'e_fail', 'NO', mode='hv')
    m.flow('g_test', 'deploy', 'YES', mode='v')
    m.flow('deploy', 'e_ok')
    m.pool('P_SEG', 'SEGREGATION SYSTEM', 60, 540, 220, 50, blackbox=True)
    m.pool('P_MSG', 'MESSAGING SYSTEM', 1720, 540, 250, 50, blackbox=True)
    m.message('P_SEG', 'start', None, x=165)
    m.message('e_ok', 'P_MSG', None, x=1880)
    m.message('e_fail', 'P_MSG', None, points=[(1898, A), (1945, A), (1945, 540)])
    return m


def develop_service():
    m = Model('DEVELOP_S', '2.4 DEVELOP CLASSIFIER (service)')
    d = m.pool('P_DEV', 'DEVELOPMENT SYSTEM', 60, 40, 1930, 510)
    A, B, T2, T1, B1, B2, B3 = 185, 400, 62, 90, 270, 300, 515
    m.row(A, 122, [('start', 'start', 'SETS RECEIVED', {'event': 'message', 'label': 'top'}), ('j1', 'xor', ''),
                   ('avg', 'script', 'SET AVERAGE HYPERPARAMETERS', {'w': 146}), ('j2', 'xor', ''),
                   ('set_it', 'user', label('SET #ITERATIONS')), ('j3', 'xor', ''),
                   ('train', 'script', 'TRAIN'), ('g_on1', 'xor', 'ONGOING VALIDATION?', {'dx': 14}),
                   ('rep_learn', 'script', 'GENERATE LEARNING REPORT', {'dx': 14}),
                   ('plot', 'user', label('CHECK LEARNING PLOT')), ('g_it', 'xor', '#ITERATIONS FINE?', {'dx': 6}), ('j4', 'xor', '', {'dx': 12}),
                   ('hyper', 'script', 'SET HYPERPARAMETERS', {'w': 146}), ('g_on2', 'xor', 'ONGOING VALIDATION?', {'dx': 14, 'label': 'right'})],
          gap=36, pool=d)
    x5 = m.x('set_it') - 30
    m.row(B, x5, [('rep_val', 'script', 'GENERATE VALIDATION REPORT'), ('val', 'user', label('CHECK VALIDATION RESULTS')),
                  ('g_val', 'xor', 'VALID CLASSIFIER?', {'label': 'top'}), ('rep_test', 'script', 'GENERATE TEST REPORT'),
                  ('check', 'user', label('CHECK TEST RESULTS')), ('g_test', 'xor', 'TEST PASSED?', {'label': 'top'}),
                  ('e_sent', 'end', 'CLASSIFIER SENT', {'event': 'message', 'dx': 40})], gap=55, pool=d)
    m.node('e_fail', 'end', 'CONFIGURATION SENT', m.x('g_test'), 490, d, event='message', label='right')
    X = m.x
    m.flow('start', 'j1')
    m.flow('j1', 'avg')
    m.flow('avg', 'j2')
    m.flow('j2', 'set_it')
    m.flow('set_it', 'j3')
    m.flow('j3', 'train')
    m.flow('train', 'g_on1')
    m.flow('g_on1', 'rep_learn', 'NO')
    m.flow('g_on1', 'j4', 'YES', mode='loop', via=T1)
    m.flow('rep_learn', 'plot')
    m.flow('plot', 'g_it')
    m.flow('g_it', 'j4', 'YES')
    m.flow('g_it', 'j2', 'NO', mode='loop', via=B1)
    m.flow('j4', 'hyper')
    m.flow('hyper', 'g_on2')
    m.flow('g_on2', 'j3', 'YES', mode='loop', via=T2)
    m.flow('g_on2', 'rep_val', 'NO', mode='loop', via=B2)
    m.flow('rep_val', 'val')
    m.flow('val', 'g_val')
    m.flow('g_val', 'rep_test', 'YES')
    m.flow('g_val', 'j1', 'NO', mode='loop', via=B3)
    m.flow('rep_test', 'check')
    m.flow('check', 'g_test')
    m.flow('g_test', 'e_sent', 'YES')
    m.flow('g_test', 'e_fail', 'NO', mode='v')
    c = m.pool('P_CLASS', 'CLASSIFICATION SYSTEM', X('e_sent') - 110, 590, 1990 - X('e_sent') + 110, 140)
    m.row(655, X('e_sent') - 18, [('c_start', 'start', 'CLASSIFIER RECEIVED', {'event': 'message'}),
                                  ('deploy', 'script', 'DEPLOY CLASSIFIER'),
                                  ('c_end', 'end', 'CONFIGURATION SENT', {'event': 'message'})], gap=60, pool=c)
    m.flow('c_start', 'deploy')
    m.flow('deploy', 'c_end')
    m.pool('P_SEG', 'SEGREGATION SYSTEM', 60, 590, 240, 50, blackbox=True)
    m.pool('P_MSG', 'MESSAGING SYSTEM', X('e_fail') - 100, 770, 1990 - X('e_fail') + 100, 50, blackbox=True)
    m.message('P_SEG', 'start', None, x=X('start'))
    m.message('e_sent', 'c_start', None, x=X('e_sent'))
    m.message('c_end', 'P_MSG', None, x=X('c_end'))
    m.message('e_fail', 'P_MSG', None, x=X('e_fail'))
    return m


# ==============================================================================================
# 2.5  CLASSIFY SESSION
# ==============================================================================================
def classify_handoff():
    m = Model('CLASSIFY_H', '2.5 CLASSIFY SESSION (handoff)')
    m.pool('P_PRE', 'PREPARATION SYSTEM', 60, 40, 220, 50, blackbox=True)
    p = m.pool('P_CLASSIFY', 'CLASSIFY SESSION', 60, 130, 640, 140)
    p.lane('L_CLASS', 'CLASSIFICATION SYSTEM', 130, 140)
    m.node('start', 'start', 'PREPARED SESSION RECEIVED', 180, 195, p, 'L_CLASS', event='message')
    m.node('classify', 'script', 'CLASSIFY SESSION', 370, 195, p, 'L_CLASS')
    m.node('end', 'end', 'LABEL SENT', 570, 195, p, 'L_CLASS', event='message', label='top')
    m.flow('start', 'classify')
    m.flow('classify', 'end')
    m.pool('P_EVAL', 'EVALUATION SYSTEM', 270, 320, 200, 50, blackbox=True)
    m.pool('P_CLIENT', 'CLIENT-SIDE SYSTEMS', 490, 320, 210, 50, blackbox=True)
    m.message('P_PRE', 'start', None, x=180)
    m.message('classify', 'P_EVAL', 'only in evaluation', x=370)
    m.message('end', 'P_CLIENT', None, x=570)
    return m


def classify_service():
    m = Model('CLASSIFY_S', '2.5 CLASSIFY SESSION (service)')
    m.pool('P_PRE', 'PREPARATION SYSTEM', 60, 40, 220, 50, blackbox=True)
    p = m.pool('P_CLASS', 'CLASSIFICATION SYSTEM', 60, 130, 800, 230)
    A, L = 200, 305
    m.row(A, 130, [('start', 'start', 'PREPARED SESSION RECEIVED', {'event': 'message'}), ('classify', 'script', 'CLASSIFY'),
                   ('g_eval', 'xor', 'EVALUATION PHASE?', {'label': 'top'}), ('send', 'send', 'SEND LABEL', {'y': L}),
                   ('join', 'xor', ''), ('end', 'end', 'LABEL SENT', {'event': 'message', 'label': 'top'})], gap=60, pool=p)
    m.flow('start', 'classify')
    m.flow('classify', 'g_eval')
    m.flow('g_eval', 'send', 'YES', mode='vh')
    m.flow('g_eval', 'join', 'NO')
    m.flow('send', 'join', mode='hv')
    m.flow('join', 'end')
    m.pool('P_EVAL', 'EVALUATION SYSTEM', m.x('send') - 120, 400, 180, 50, blackbox=True)
    m.pool('P_CLIENT', 'CLIENT-SIDE SYSTEMS', 670, 400, 190, 50, blackbox=True)
    m.message('P_PRE', 'start', None, x=m.x('start'))
    m.message('send', 'P_EVAL', None, x=m.x('send'))
    m.message('end', 'P_CLIENT', None, x=m.x('end'))
    return m


# ==============================================================================================
# 2.6  DECIDE INVESTMENT   (added to the reference factory)
# ==============================================================================================
def decide_handoff():
    m = Model('DECIDE_H', '2.6 DECIDE INVESTMENT (handoff)')
    p = m.pool('P_DECIDE', 'DECIDE INVESTMENT', 60, 40, 1100, 365)
    p.lane('L_IP', IP, 40, 135).lane('L_CLIENT', 'CLIENT-SIDE SYSTEMS', 175, 230)
    H, A, B = 108, 248, 335
    m.node('start', 'start', 'LABEL RECEIVED', 180, A, p, 'L_CLIENT', event='message', label='top')
    m.node('g_label', 'xor', 'EVALUATION PHASE?', 285, A, p, 'L_CLIENT', label='top')
    m.node('e_label', 'end', 'LABEL SHOWN AFTER THE DECISION', 285, B, p, 'L_CLIENT', label='bottom')
    m.node('start_e', 'start', 'NEW EVALUATION SESSION', 410, B, p, 'L_CLIENT', event='timer', label='bottom')
    m.node('j_start', 'xor', '', 410, A, p, 'L_CLIENT')
    m.node('show', 'script', 'SHOW STOCK DATA (IN PRODUCTION ALSO THE LABEL)', 545, A, p, 'L_CLIENT', w=140, h=90)
    m.node('decide', 'user', IP + ': ANALYZE STOCK, CHECK RISK AND DECIDE', 720, H, p, 'L_IP', w=170)
    m.node('record', 'script', 'RECORD DECISION', 895, A, p, 'L_CLIENT')
    m.node('end', 'end', 'DECISION RECORDED', 1070, A, p, 'L_CLIENT', label='top')
    m.flow('start', 'g_label')
    m.flow('g_label', 'e_label', 'YES', mode='v')
    m.flow('g_label', 'j_start', 'NO')
    m.flow('start_e', 'j_start', mode='v')
    m.flow('j_start', 'show')
    m.flow('show', 'decide', mode='hv')
    m.flow('decide', 'record', mode='hv')
    m.flow('record', 'end')
    m.pool('P_CLASS', 'CLASSIFICATION SYSTEM', 60, 455, 240, 50, blackbox=True)
    m.pool('P_ING', 'INGESTION SYSTEM', 795, 455, 200, 50, blackbox=True)
    m.message('P_CLASS', 'start', None, x=180)
    m.message('record', 'P_ING', 'only in evaluation', x=895)
    return m


def decide_service():
    m = Model('DECIDE_S', '2.6 DECIDE INVESTMENT (service)')
    p = m.pool('P_CLIENT', 'CLIENT-SIDE SYSTEMS', 60, 40, 1940, 300)
    A, L = 120, 270
    m.row(A, 122, [('start', 'start', 'LABEL RECEIVED', {'event': 'message', 'label': 'top'}), ('g_label', 'xor', 'EVALUATION PHASE?', {'label': 'top', 'dx': 10}),
                   ('j_start', 'xor', '', {'dx': 20}), ('collect', 'script', 'COLLECT STOCK DATA (IN PRODUCTION ALSO THE LABEL)', {'w': 150, 'h': 90}),
                   ('company', 'user', label('ANALYZE COMPANY PERFORMANCE')), ('sentiment', 'user', label('ANALYZE MARKET SENTIMENT')),
                   ('technical', 'user', label('ANALYZE TECHNICAL INDICATORS')), ('risk', 'user', label('CHECK RISK')),
                   ('decide', 'user', label('DECIDE INVESTMENT')), ('g_eval', 'xor', 'EVALUATION PHASE?', {'dx': 8, 'label': 'top'}),
                   ('send', 'send', 'SEND EXPERT LABEL', {'y': L}), ('join', 'xor', ''),
                   ('end', 'end', 'DECISION RECORDED', {'dx': 10})], gap=45, pool=p)
    m.node('start_e', 'start', 'NEW EVALUATION SESSION', m.x('j_start'), 235, p, event='timer', label='bottom')
    m.flow('start_e', 'j_start', mode='v')
    m.node('e_label', 'end', 'LABEL SHOWN AFTER THE DECISION', m.x('g_label'), 235, p, label='bottom')
    m.flow('start', 'g_label')
    m.flow('g_label', 'e_label', 'YES', mode='v')
    m.flow('g_label', 'j_start', 'NO')
    for a, b in zip(['j_start', 'collect', 'company', 'sentiment', 'technical', 'risk', 'decide'],
                    ['collect', 'company', 'sentiment', 'technical', 'risk', 'decide', 'g_eval']):
        m.flow(a, b)
    m.flow('g_eval', 'send', 'YES', mode='vh')
    m.flow('g_eval', 'join', 'NO')
    m.flow('send', 'join', mode='hv')
    m.flow('join', 'end')
    notes = [('company', ', '.join(FEATURES['COMPANY PERFORMANCE'])), ('sentiment', ', '.join(FEATURES['MARKET SENTIMENT'])),
             ('technical', ', '.join(FEATURES['TECHNICAL ANALYSIS'])), ('risk', 'Volatility, drawdown, ATR, liquidity'),
             ('decide', 'In the evaluation phase the professional decides without the label: it arrives after the decision')]
    for t, txt in notes:
        m.note('n_' + t, txt, m.x(t), 262, p, w=160, h=84)
        m.annotate(t, 'n_' + t, [(m.x(t), A + 45), (m.x(t), 220)])
    m.pool('P_CLASS', 'CLASSIFICATION SYSTEM', 60, 380, 240, 50, blackbox=True)
    m.pool('P_ING', 'INGESTION SYSTEM', m.x('send') - 100, 380, 200, 50, blackbox=True)
    m.message('P_CLASS', 'start', None, x=m.x('start'))
    m.message('send', 'P_ING', None, x=m.x('send'))
    return m


# ==============================================================================================
# 2.7  EVALUATE CLASSIFIER PERFORMANCE
# ==============================================================================================
def evaluate_handoff():
    m = Model('EVALUATE_H', '2.7 EVALUATE CLASSIFIER PERFORMANCE (handoff)')
    p = m.pool('P_EVALUATE', 'EVALUATE CLASSIFIER PERFORMANCE', 60, 40, 860, 340)
    p.lane('L_AN', AN, 40, 130).lane('L_EVAL', 'EVALUATION SYSTEM', 170, 210)
    H, A, B = 105, 235, 335
    m.node('start', 'start', 'LABEL RECEIVED', 180, A, p, 'L_EVAL', event='message', label='top')
    m.node('store', 'script', 'STORE LABEL', 320, A, p, 'L_EVAL', w=140, h=90)
    m.node('g_suff', 'xor', 'LABELS SUFFICIENT?', 460, A, p, 'L_EVAL', label='top')
    m.node('e_stored', 'end', 'LABEL STORED', 460, B, p, 'L_EVAL', label='left')
    m.node('report', 'script', 'REPORT ERRORS AND REMOVE LABELS', 600, A, p, 'L_EVAL', w=140, h=90)
    m.node('evaluate', 'user', label('EVALUATE CLASSIFIER'), 600, H, p, 'L_AN')
    m.node('g_good', 'xor', 'CLASSIFIER GOOD?', 740, H, p, 'L_AN', label='top')
    m.node('e_good', 'end', 'CLASSIFIER EVALUATED AS GOOD', 860, H, p, 'L_AN')
    m.node('e_conf', 'end', 'CONFIGURATION SENT', 740, B, p, 'L_EVAL', event='message', label='left')
    m.flow('start', 'store')
    m.flow('store', 'g_suff')
    m.flow('g_suff', 'e_stored', 'NO', mode='v')
    m.flow('g_suff', 'report', 'YES')
    m.flow('report', 'evaluate', mode='v')
    m.flow('evaluate', 'g_good')
    m.flow('g_good', 'e_good', 'YES')
    m.flow('g_good', 'e_conf', 'NO', mode='v')
    m.pool('P_CLASS', 'CLASSIFICATION SYSTEM', 60, 420, 200, 50, blackbox=True)
    m.pool('P_ING', 'INGESTION SYSTEM', 280, 420, 200, 50, blackbox=True)
    m.pool('P_MSG', 'MESSAGING SYSTEM', 640, 420, 200, 50, blackbox=True)
    m.message('P_CLASS', 'start', None, x=175)
    m.message('P_ING', 'start', None, points=[(380, 420), (380, 400), (187, 400), (187, 252)])
    m.message('e_conf', 'P_MSG', None, x=740)
    return m


def evaluate_service():
    m = Model('EVALUATE_S', '2.7 EVALUATE CLASSIFIER PERFORMANCE (service)')
    p = m.pool('P_EVAL', 'EVALUATION SYSTEM', 60, 40, 1240, 280)
    A, B = 125, 250
    m.row(A, 120, [('start', 'start', 'LABEL RECEIVED', {'event': 'message', 'label': 'top'}), ('store', 'script', 'STORE LABEL'),
                   ('g_suff', 'xor', 'LABELS SUFFICIENT?', {'label': 'top'}), ('report', 'script', 'GENERATE EVALUATION REPORT'),
                   ('remove', 'script', 'REMOVE LABELS'), ('evaluate', 'user', label('EVALUATE CLASSIFIER')),
                   ('g_good', 'xor', 'CLASSIFIER GOOD?', {'label': 'top'}),
                   ('e_good', 'end', 'CLASSIFIER EVALUATED AS GOOD', {'dx': 20})], gap=65, pool=p)
    m.store('buffer', 'LABELS BUFFER', m.x('store'), B, p, label='left')
    m.node('e_stored', 'end', 'LABELS STORED', m.x('g_suff'), B, p, label='right')
    m.node('e_conf', 'end', 'CONFIGURATION SENT', m.x('g_good'), B, p, event='message', label='right')
    m.flow('start', 'store')
    m.flow('store', 'g_suff')
    m.flow('g_suff', 'e_stored', 'NO', mode='v')
    m.flow('g_suff', 'report', 'YES')
    m.flow('report', 'remove')
    m.flow('remove', 'evaluate')
    m.flow('evaluate', 'g_good')
    m.flow('g_good', 'e_good', 'YES')
    m.flow('g_good', 'e_conf', 'NO', mode='v')
    m.writes('store', 'buffer')
    m.reads('buffer', 'report', [(m.x('buffer') + 12, B + 25), (m.x('buffer') + 12, 288), (m.x('report'), 288), (m.x('report'), A + 40)])
    m.writes('remove', 'buffer', [(m.x('remove'), A + 40), (m.x('remove'), 302), (m.x('buffer'), 302), (m.x('buffer'), B + 25)])
    m.pool('P_CLASS', 'CLASSIFICATION SYSTEM', 60, 360, 200, 50, blackbox=True)
    m.pool('P_ING', 'INGESTION SYSTEM', 300, 360, 200, 50, blackbox=True)
    m.pool('P_MSG', 'MESSAGING SYSTEM', m.x('e_conf') - 100, 360, 200, 50, blackbox=True)
    sx = m.x('start')
    m.message('P_CLASS', 'start', None, x=sx - 7)
    m.message('P_ING', 'start', None, points=[(400, 360), (400, 342), (sx + 7, 342), (sx + 7, A + 17)])
    m.message('e_conf', 'P_MSG', None, x=m.x('e_conf'))
    return m


ASIS_MODELS = [   # process number and name, handoff model, service model
    ('2.1 CONFIGURE SYSTEMS', configure_handoff, configure_service),
    ('2.2 PREPARE SESSION', prepare_handoff, prepare_service),
    ('2.3 GENERATE LEARNING SETS', sets_handoff, sets_service),
    ('2.4 DEVELOP CLASSIFIER', develop_handoff, develop_service),
    ('2.5 CLASSIFY SESSION', classify_handoff, classify_service),
    ('2.6 DECIDE INVESTMENT', decide_handoff, decide_service),
    ('2.7 EVALUATE CLASSIFIER PERFORMANCE', evaluate_handoff, evaluate_service),
]
