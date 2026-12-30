# -*- coding: utf-8 -*-
"""Builds '6. STOCKMINERS - Report.html' from report_template.html, usecases.py and the files in results/.

No number of the results is typed here or in the template: they are all read from the files.
Run it after build_models, run_simulations, make_logs, mine, heatmaps, diagrams and render_bpmn (build_all.py does it).
"""
import csv
import json
import os
import re
from string import Template
from urllib.parse import quote
from xml.sax.saxutils import escape

import usecases as u

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = '6. STOCKMINERS - Report.html'
SIM = json.load(open(os.path.join(ROOT, 'results', 'simulation.json'), encoding='utf-8'))
MIN = json.load(open(os.path.join(ROOT, 'results', 'mining.json'), encoding='utf-8'))
SC, WHAT = SIM['scenarios'], SIM['what_if']
ALL = {**u.USE_CASES, **u.USE_CASES_TOBE}
NO = {t: i + 1 for i, t in enumerate(ALL)}
STEPS = ('AS-IS', 'STEP1', 'STEP2', 'TO-BE')


def n(x, d=0):
    s = '{:,.{d}f}'.format(x, d=d)
    return s[1:] if s.startswith('-') and not s.strip('-0.,') else s


def pct(x, d=0):
    return n(100 * x, d) + '%'


def table(head, rows, cls='', total=False):
    body = ''
    for i, r in enumerate(rows):
        body += '<tr%s>%s</tr>' % (' class="total"' if total and i == len(rows) - 1 else '', ''.join('<td>%s</td>' % c for c in r))
    return '<div class="table-wrap"><table class="%s"><thead><tr>%s</tr></thead><tbody>%s</tbody></table></div>' % (
        cls, ''.join('<th>%s</th>' % c for c in head), body)


# ==============================================================================================
# Figures: the number is the position in the report
# ==============================================================================================
F = 'figures/'
FIGURES = [
    ('land_asis', F + '1. Landscape AS-IS.svg', 'Process landscape of the AS-IS (file 1)'),
    ('21h', F + '2.1 CONFIGURE SYSTEMS (handoff).svg', '2.1 CONFIGURE SYSTEMS, handoff level'),
    ('21s', F + '2.1 CONFIGURE SYSTEMS (service).svg', '2.1 CONFIGURE SYSTEMS, service level'),
    ('22h', F + '2.2 PREPARE SESSION (handoff).svg', '2.2 PREPARE SESSION, handoff level'),
    ('22s', F + '2.2 PREPARE SESSION (service).svg', '2.2 PREPARE SESSION, service level'),
    ('23h', F + '2.3 GENERATE LEARNING SETS (handoff).svg', '2.3 GENERATE LEARNING SETS, handoff level'),
    ('23s', F + '2.3 GENERATE LEARNING SETS (service).svg', '2.3 GENERATE LEARNING SETS, service level'),
    ('24h', F + '2.4 DEVELOP CLASSIFIER (handoff).svg', '2.4 DEVELOP CLASSIFIER, handoff level'),
    ('24s', F + '2.4 DEVELOP CLASSIFIER (service).svg', '2.4 DEVELOP CLASSIFIER, service level'),
    ('25h', F + '2.5 CLASSIFY SESSION (handoff).svg', '2.5 CLASSIFY SESSION, handoff level'),
    ('25s', F + '2.5 CLASSIFY SESSION (service).svg', '2.5 CLASSIFY SESSION, service level'),
    ('26h', F + '2.6 DECIDE INVESTMENT (handoff).svg', '2.6 DECIDE INVESTMENT, handoff level'),
    ('26s', F + '2.6 DECIDE INVESTMENT (service).svg', '2.6 DECIDE INVESTMENT, service level'),
    ('27h', F + '2.7 EVALUATE CLASSIFIER PERFORMANCE (handoff).svg', '2.7 EVALUATE CLASSIFIER PERFORMANCE, handoff level'),
    ('27s', F + '2.7 EVALUATE CLASSIFIER PERFORMANCE (service).svg', '2.7 EVALUATE CLASSIFIER PERFORMANCE, service level'),
    ('uc', F + '3. Use cases.svg', 'Use-case diagram (file 3)'),
    ('m1', F + '3. Mockups 1-4.svg', 'Mockups 1 to 4'), ('m2', F + '3. Mockups 5-8.svg', 'Mockups 5 to 8'),
    ('m3', F + '3. Mockups 9-12.svg', 'Mockups 9 to 12'), ('m4', F + '3. Mockups 13-16.svg', 'Mockups 13 to 16'),
    ('m5', F + '3. Mockups 17-19.svg', 'Mockups 17 to 19'), ('m6', F + '3. Mockups 20-22.svg', 'Mockups 20 to 22, the three human tasks of the TO-BE'),
    ('d1', F + '3. Data model AS-IS 1.svg', 'Data model of the AS-IS, part 1'), ('d2', F + '3. Data model AS-IS 2.svg', 'Data model of the AS-IS, part 2'),
    ('d3', F + '3. Data model TO-BE.svg', 'Data model of the TO-BE'),
    ('land_tobe', F + '1. Landscape TO-BE.svg', 'Process landscape of the TO-BE (file 1)'),
    ('28', F + '2.8 STOCKMINERS (slide 5 in BPMN) (handoff).svg', '2.8 Slide 5 of the presentation in BPMN, handoff level'),
    ('29', F + '2.9 SET PREFERENCES (service).svg', '2.9 SET PREFERENCES, service level'),
    ('210', F + '2.10 ANALYZE STOCK (service).svg', '2.10 ANALYZE STOCK, service level'),
    ('211', F + '2.11 DECIDE INVESTMENT (service).svg', '2.11 DECIDE INVESTMENT, service level'),
    ('212', F + '2.12 TRAIN MODEL (service).svg', '2.12 TRAIN MODEL, service level'),
    ('41', F + '4.1 CollapsedWorkflow_AS-IS.svg', '4.1 Collapsed workflow of the AS-IS, the normative model'),
    ('h1', F + '4.2 Heatmap_AS-IS_count.svg', 'AS-IS, executions of each task for one classifier (logarithmic colour scale)'),
    ('h2', F + '4.2 Heatmap_AS-IS_duration.svg', 'AS-IS, total duration of each task for one classifier in seconds (= cost units)'),
    ('44a', F + '4.4a Simulation_TO-BE step 1 (handoff).svg', '4.4a After the first improvement, handoff level'),
    ('44b', F + '4.4b Simulation_TO-BE step 2 (service).svg', '4.4b After the second improvement, service level'),
    ('43', F + '4.3 CollapsedWorkflow_TO-BE.svg', '4.3 Collapsed workflow of the TO-BE, after the third improvement'),
    ('h3', F + '4.4 Heatmap_TO-BE_count.svg', 'TO-BE, executions of each task for one classifier (same colour scale as the AS-IS)'),
    ('h4', F + '4.4 Heatmap_TO-BE_duration.svg', 'TO-BE, total duration of each task for one classifier in seconds (= cost units)'),
    ('52', '5.2 TransitionMap_LOG_PM.svg', '5.2 Transition map of the normative log'),
    ('53m', F + '5.3 BPMN_MapBased_LOG_PM.svg', '5.3 Normative log, map-based model'),
    ('53i', F + '5.3 BPMN_InductiveMiner_LOG_PM.svg', '5.3 Normative log, Inductive Miner'),
    ('55', '5.5 TransitionMap_LOG_Violated.svg', '5.5 Transition map of the log with the new cases'),
    ('56m', F + '5.6 BPMN_MapBased_LOG_Violated.svg', '5.6 Log with the new cases, map-based model. What is new is orange'),
    ('56i', F + '5.6 BPMN_InductiveMiner_noise0.2_LOG_Violated.svg', '5.6 Log with the new cases, Inductive Miner with noise filter 0.2. The model without the filter is in the files'),
    ('57', F + '5.7 ImprovedModel_NewCases.svg', '5.7 The improved model with its three new gateways'),
]


def figures():
    out = {}
    for i, (key, src, caption) in enumerate(FIGURES):
        assert os.path.exists(os.path.join(ROOT, src)), src
        out['fig_' + key] = '<figure><img src="%s" alt="%s"><figcaption>Figure %d. %s.</figcaption></figure>' % (quote(src), escape(caption), i + 1, escape(caption))
    return out


# ==============================================================================================
# Section 1 and 2
# ==============================================================================================
def blocks_table():
    rows = [
        ('Investment Professional', 'lane in 2.8, 2.9, 2.11', 'stays, with three tasks: SET PREFERENCES, APPROVE PROPOSAL, ASK QUESTION'),
        ('Administrator Agent (Get Stock API Data, Explain Results, System configuration)', 'lane in 2.8, 2.9, 2.10, 2.11', 'the seven configuration forms'),
        ('Memory Unit', 'data store in 2.9 to 2.12', 'typing the same configuration again, looking for missing sessions'),
        ('Company Performance Agent, Market Sentiment Agent, Technical Analysis Agent', 'three parallel lanes in 2.8, 2.10', 'the three ANALYZE tasks of the professional'),
        ('Feature Integration Module', 'lane in 2.8, 2.10', 'nothing, it was already automatic (Preparation System)'),
        ('Model Training Pipeline (Training Module, Model Evaluation, Approved Model)', 'pool in 2.8, 2.12', 'balancing, coverage, iterations, learning plot, validation, test, evaluation'),
        ('Classification Module', 'lane in 2.8, 2.11', 'nothing, it was already automatic, but now it gives probabilities'),
        ('Risk &amp; Decision Module', 'lane in 2.8, 2.11', 'CHECK RISK'),
    ]
    return table(['Block of slide 5', 'Where it is', 'Human work that it replaces'], rows, 'small')


def claims_table(v):
    cfg = sum(u.cost(t) for t in u.CONFIG_TASKS)
    f = WHAT['fourth_agent']
    rows = [
        ('Stock analysis is time-consuming', 'Confirmed by the model: the desk of the professional is %s of the human cost of the AS-IS.' % v['desk_share']),
        ('More efficient', 'The human cost of a classifier falls by %s (section 6).' % v['saving']),
        ('Highly customizable', 'One conversation with four preferences and two limits (%s units) replaces seven forms (%s units).' % (n(u.cost('SET PREFERENCES'), 1), n(cfg, 1))),
        ('Highly modular', 'A fourth agent would add %s units of reading for each session, one more analysis by hand %s. The other agents do not change, but the model must be trained again.' % (n(f['tobe_per_session'], 1), n(f['asis_per_session'], 1))),
        ('The professional retains final authority', 'True in the models: no decision is recorded without APPROVE PROPOSAL.'),
        ('Only an approved model is used', 'True in the models: the only path to the Classification Module is MODEL APPROVED? = YES.'),
        ('Interpretable, explainable and justifiable', 'Designed, not tested: EXPLAIN RESULTS, ANSWER QUESTION and mockups 21 and 22.'),
        ('Smarter analysis', 'Not measured. The simulation says nothing about the quality of the predictions.'),
    ]
    return table(['Promise of the presentation', 'What the project says'], rows, 'small first')


def process_table():
    rows = [
        ('CONFIGURE SYSTEMS', 'configuration', 'systems configured', 'one configuration serves many sessions'),
        ('PREPARE SESSION', 'records, then session', 'session prepared', 'three records make one session'),
        ('GENERATE LEARNING SETS', 'learning sets', 'learning sets generated', 'one group of sets serves many trainings'),
        ('DEVELOP CLASSIFIER', 'classifier', 'classifier deployed', 'one classifier labels 5,050 sessions'),
        ('CLASSIFY SESSION', 'label', 'label sent', 'the label leaves the systems and goes to a person'),
        ('DECIDE INVESTMENT', 'decision', 'decision recorded', '50 decisions make one evaluation'),
        ('EVALUATE CLASSIFIER PERFORMANCE', 'evaluation report', 'classifier evaluated', 'the classifier stays in use or not'),
    ]
    return table(['Process', 'Token', 'Milestone', 'Why it ends here'], rows, 'small first')


# ==============================================================================================
# Section 4 and 5
# ==============================================================================================
def nice(role):
    return role.title()


def salary_table():
    rows = [(nice(r), u.SALARY_JOB[r], n(u.SALARY_EUR[r]), n(u.SALARY[r], 2)) for r in u.ROLES]
    return table(['Role', 'Job in the source', 'Yearly average in Italy (EUR)', 'Normalised salary'], rows, 'small')


def cost_table():
    ex = {'AS-IS': SC['AS-IS']['exact']['visits'], 'TO-BE': SC['TO-BE']['exact']['visits']}
    rows = []
    for t in ALL:
        visits = ex['AS-IS' if t in u.USE_CASES else 'TO-BE'][t]
        rows.append((NO[t], escape(t), nice(u.case_of(t)['role']), n(u.effort(t), 2), '<strong>%s</strong>' % n(u.cost(t), 2), n(visits, 0 if visits >= 100 else 1)))
    a, b = rows[:19], rows[19:]
    sep = [('', '<strong>TO-BE</strong>', '', '', '', '')]
    return table(['No.', 'Task', 'Role', 'Effort', 'Cost', 'Executions for one classifier'], a + sep + b, 'small')


def patterns_table():
    rows = [
        ('Multi-agent collaboration with a supervisor', '46', 'The Administrator Agent coordinates three specialised agents', '2.8'),
        ('Parallelization', '34', 'The three analyses run at the same time', '2.10'),
        ('Tool use', '40', 'GET STOCK API DATA and the calculation of the indicators', '2.10'),
        ('Memory management', '50', 'The Memory Unit keeps preferences, sessions, questions and decisions', '2.9 to 2.12'),
        ('Exception handling and recovery', '60', 'System configuration: rate limits, try again, discard the session', '2.9, 2.10'),
        ('Human in the loop', '63', 'APPROVE PROPOSAL and ASK QUESTION', '2.11'),
        ('Guardrails', '75', 'CHECK RISK CONSTRAINTS before every proposal', '2.11'),
        ('Evaluation and monitoring', '78', 'Model Evaluation, before the approval and during the use', '2.12'),
    ]
    return table(['Pattern', 'Slide of the lecture', 'In StockMiners', 'Model'], rows, 'small')


def rules_table():
    rows = [
        ('CHECK BALANCE AND COVERAGE (2.12)', 'each class is within 5% of the average AND all the 12 features are covered', 'generate the learning sets', 'add sessions of similar stocks from the Memory Unit'),
        ('VALIDATE AND TEST MODEL (2.12)', 'the validation error is within 50% of the training error AND the test error is within 50% of the validation error', 'approve the simplest of the best models', 'ask the Administrator Agent for new preferences'),
        ('COMPARE DECISIONS AND PREDICTIONS (2.12)', 'at most 15 errors in 50 labels AND at most 4 in a row', 'keep the model', 'ask the Administrator Agent for new preferences'),
        ('CHECK RISK CONSTRAINTS (2.11)', 'volatility, drawdown, ATR and liquidity are inside the limits of the chosen risk level', 'keep the predicted action', 'change BUY into HOLD and write the reason'),
        ('APPLY INVESTMENT PREFERENCES (2.11)', 'the probability is above the threshold of the chosen risk level', 'propose the action with the size that the preferences allow', 'propose HOLD'),
    ]
    return table(['Rule task', 'IF', 'THEN', 'ELSE'], rows, 'small')


def data_table():
    free, prem = 'not marked as premium', 'premium'
    rows = [
        ('Income Statement, Cash Flow, Balance Sheet, Shares Outstanding', 'INCOME_STATEMENT, CASH_FLOW, BALANCE_SHEET, SHARES_OUTSTANDING', free, 'once a quarter'),
        ('News Sentiment', 'NEWS_SENTIMENT', prem, 'every day'),
        ('Market Trends', 'index data', prem, 'every day, one call'),
        ('Congress Trading', 'CONGRESS_TRADES', free, 'every day'),
        ('Insider Transactions', 'INSIDER_TRANSACTIONS', free, 'every day'),
        ('OHLCV Price Data', 'TIME_SERIES_DAILY', 'last 100 days free, full history premium', 'every day'),
        ('SMA and EMA, RSI, Bollinger Bands', 'SMA, EMA, RSI, BBANDS', free, 'not needed, calculated from the prices'),
    ]
    return table(['Input of slide 5', 'Function', 'Status', 'How often'], rows, 'small')


# ==============================================================================================
# Section 6
# ==============================================================================================
def prob_table():
    names = {'G_first': 'FIRST SESSION?', 'G_valid': 'RAW SESSION VALID?', 'G_dev': 'DEVELOPMENT PHASE?', 'G_suff': 'SESSIONS SUFFICIENT?', 'G_bal': 'CLASSES BALANCED?',
             'G_cov': 'COVERAGE SATISFIED?', 'G_it': '#ITERATIONS FINE?', 'G_vclf': 'VALID CLASSIFIER?', 'G_test': 'TEST PASSED?', 'G_model': 'MODEL APPROVED?',
             'G_ask': 'QUESTION?', 'G_eval': 'EVALUATION PHASE?', 'G_lab': 'LABELS SUFFICIENT?', 'G_good': 'CLASSIFIER GOOD?'}
    why = {'G_first': 'one configuration at the start of each classifier', 'G_valid': 'our assumption', 'G_dev': 'brief: 500 of 5,550 valid sessions',
           'G_suff': 'AS-IS: 15 checks for one good group of sets. TO-BE: the Memory Unit completes the sets, so one check is enough', 'G_bal': 'brief', 'G_cov': 'brief', 'G_it': 'brief', 'G_vclf': 'brief', 'G_test': 'brief',
           'G_model': 'same quality of the classifier as in the AS-IS', 'G_ask': 'our assumption: one question every four proposals', 'G_eval': 'brief: 50 of 5,050 sessions',
           'G_lab': 'brief: one evaluation every 50 labels', 'G_good': 'brief: 6 good evaluations for 1 bad'}
    only_steps = {'G_bal', 'G_cov', 'G_it', 'G_vclf', 'G_test'}

    def p(d, k):
        if k not in d or (d is u.PROB_TOBE and k in only_steps):
            return '-'
        x = d[k]
        return '1 / %s' % n(1 / x) if x < 0.005 else pct(x, 1 if abs(x * 100 - round(x * 100)) > 1e-9 else 0)
    return table(['Gateway', 'P(YES) AS&#8209;IS', 'P(YES) TO&#8209;BE', 'Source'], [(names[k], p(u.PROB_ASIS, k), p(u.PROB_TOBE, k), why[k]) for k in names], 'small first')


def kpi_table():
    ex, rep = {s: SC[s]['exact'] for s in STEPS}, {s: SC[s]['replications'] for s in STEPS}
    base = ex['AS-IS']['cost']
    rows = [
        ['Human tasks in the model'] + [n(len(ex[s]['visits'])) for s in STEPS],
        ['Configurations for one classifier'] + [n(ex[s]['configurations'], 1) for s in STEPS],
        ['Handoffs between people'] + [n(rep[s]['handoffs_mean'], 1) for s in STEPS],
        ['Executions of human tasks for one session'] + [n(ex[s]['executions_per_session'], 2) for s in STEPS],
        ['Cost of one execution'] + [n(ex[s]['cost_per_execution'], 1) for s in STEPS],
        ['Cost of the factory'] + [n(ex[s]['factory']) for s in STEPS],
        ['Cost of the desk'] + [n(ex[s]['desk']) for s in STEPS],
        ['Mean of five simulated runs (standard deviation)'] + ['%s (%s)' % (n(rep[s]['cost_mean']), n(rep[s]['cost_sd'])) for s in STEPS],
        ['Change from the AS-IS'] + ['&minus;' + pct(1 - ex[s]['cost'] / base, 1) if s != 'AS-IS' else '' for s in STEPS],
        ['Total cost for one classifier'] + [n(ex[s]['cost']) for s in STEPS],
    ]
    return table(['For one classifier', 'AS-IS', '+ handoff', '+ service', '+ task (TO&#8209;BE)'], rows, 'small num', total=True)


def discussion(v):
    e = {s: SC[s]['exact'] for s in STEPS}
    c = {s: e[s]['cost'] for s in STEPS}
    points = [
        'The human cost of one classifier falls from %s to %s units, which is %s less.' % (n(c['AS-IS']), n(c['TO-BE']), v['saving']),
        'One decision on one stock costs %s units instead of %s.' % (v['desk_tobe'], v['desk_asis']),
        'The factory falls from %s to %s units, which is %s less.' % (n(e['AS-IS']['factory']), n(e['TO-BE']['factory']), pct(1 - e['TO-BE']['factory'] / e['AS-IS']['factory'])),
        'The configurations fall from %s to %s. A failed check does not open the forms again.' % (v['conf_asis'], v['conf_tobe']),
        'The handoffs between people fall from %s to 0, because only one person is left.' % n(SC['AS-IS']['replications']['handoffs_mean'], 1),
        'The service level (agents and pipeline) gives %s of the whole saving.' % pct((c['STEP1'] - c['STEP2']) / (c['AS-IS'] - c['TO-BE'])),
        'The handoff level alone saves %s of the total cost, but %s of the cost of the factory.' % (pct(1 - c['STEP1'] / c['AS-IS'], 1), pct(1 - e['STEP1']['factory'] / e['AS-IS']['factory'])),
        'The task level saves another %s of what is left after the first two.' % pct(1 - c['TO-BE'] / c['STEP2']),
        'In the TO-BE the review of the proposals is %s of the human cost.' % pct((e['TO-BE']['cost_by_task']['APPROVE PROPOSAL'] + e['TO-BE']['cost_by_task']['ASK QUESTION']) / c['TO-BE'], 2),
        'No token waits for a resource in any scenario. Only the work is different.',
    ]
    return '<ol>%s</ol>' % ''.join('<li>%s</li>' % p for p in points)


def questions_table():
    rows = []
    for r in WHAT['questions']:
        q = r['questions_per_proposal']
        text = 'no questions' if q == 0 else 'one question for every proposal' if abs(q - 1) < 1e-9 else 'one question every %s proposals' % n(1 / q)
        rows.append((text + (' (used here)' if abs(r['p'] - 0.2) < 1e-9 else ''), n(r['per_proposal'], 2), n(r['cost']), n(r['cost'] / SC['STEP2']['exact']['cost'] * 100) + '%'))
    return table(['Questions', 'Cost of one proposal', 'Cost of one classifier', 'Compared with DECIDE INVESTMENT (step 2)'], rows, 'small num')


def production_table():
    rows = [(n(r['production']), n(r['asis']), n(r['tobe']), '&minus;' + pct(1 - r['tobe'] / r['asis'], 1)) for r in WHAT['production']]
    return table(['Production sessions for one classifier', 'AS-IS', 'TO-BE', 'Change'], rows, 'small num')


def whatif_table():
    b, h, c, f = WHAT['blind_evaluation'], WHAT['human_model_approval'], WHAT['cold_start'], WHAT['fourth_agent']
    ratio, = {n(x['ratio'], 3) for x in WHAT['salaries']}      # the three cases must give the same rounded number
    rows = [
        ('The salaries are different?', 'TO-BE / AS-IS is always %s: with our salaries, with four equal salaries, and when the professional earns twice as much.' % ratio),
        ('The team adds a fourth agent?', 'The professional reads %s units more for each session. The same analysis by hand would cost %s.' % (n(f['tobe_per_session'], 1), n(f['asis_per_session'], 1))),
        ('The Memory Unit is empty at the start?', 'In the worst case the first classifier still needs %s configurations. The mean of five classifiers becomes %s, and the cost %s units (+%s).' % (
            n(c['configurations_first'], 1), n(c['configurations_mean'], 1), n(c['cost_mean']), pct(c['cost_mean'] / SC['TO-BE']['exact']['cost'] - 1, 1))),
        ('The evaluation is blind?', 'In the 50 evaluation sessions the professional decides before seeing the proposal: +%s units (+%s).' % (n(b['extra']), pct(b['share'], 1))),
        ('A person approves each model?', '+%s units for each classifier (+%s).' % (n(h['extra']), pct(h['share'], 2))),
    ]
    return table(['What if ...', 'Effect'], rows, 'small')


# ==============================================================================================
# Section 7
# ==============================================================================================
def quality_table(key):
    rows = []
    for name, q in MIN[key]['models'].items():
        if key == 'normal' and name.startswith('Improved'):
            continue
        rows.append((escape(name), n(q['fitness'], 3), '%d of 100' % q['fitting'], n(q['precision'], 3), n(q['generalization'], 3), n(q['simplicity'], 3),
                     '%d + %d + %d' % (q['activities'], q['gateways'], q['flows'])))
    return table(['Model', 'Fitness', 'Sessions that fit', 'Precision', 'Generalization', 'Simplicity', 'Activities + gateways + flows'], rows, 'small num')


def injected():
    with open(os.path.join(ROOT, 'results', 'injected_violations.csv'), encoding='utf-8') as fh:
        return list(csv.DictReader(fh))


def violation_table():
    rows, part = injected(), {'V1': 'handoff level: SET PREFERENCES and Memory Unit', 'V2': 'service level: Model Training Pipeline', 'V3': 'service level: the three agents'}
    skip = {'V1': 'the seven CONFIGURE tasks', 'V2': 'SET #ITERATIONS, CHECK LEARNING PLOT', 'V3': 'the three ANALYZE tasks'}
    out = []
    for code in ('V1', 'V2', 'V3'):
        mine = [r for r in rows if r['code'] == code]
        out.append((code, escape(mine[0]['violation']) + '.', skip[code], ', '.join(r['Case_ID'] for r in mine), part[code]))
    return table(['Code', 'What happened', 'Skipped tasks', 'Cases', 'Improvement that it announces'], out, 'small')


def conformance_table():
    rows = []
    for r in MIN['conformance']['unfit']:
        ok = r['violation_found'] == r['violation_injected']
        rows.append((r['violation_injected'], r['Case_ID'], r['produced'], r['consumed'], r['missing'], r['remaining'], n(r['fitness'], 3), r['violation_found'] if ok else 'wrong name'))
    return table(['Violation', 'Case', 'Produced', 'Consumed', 'Missing', 'Remaining', 'Fitness', 'Name found by the alignment'], rows, 'small num')


def swot_table():
    rows = [
        ('Strength', 'All the sessions have one start and one end, and none stops in the middle.', 'normative fitness 1.000 on 100 sessions'),
        ('Strength', 'The important checks stay with a person even in the new cases.', 'CHECK VALIDATION RESULTS, CHECK TEST RESULTS, CHECK RISK and DECIDE INVESTMENT are never skipped'),
        ('Strength', 'The three analyses are always the same three tasks before CHECK RISK, so three specialised agents can take them.', 'transition map 5.2'),
        ('Weakness', 'One wrong setting opens all the seven forms, and three different roles and the professional have to work again.', 'the seven tasks always follow each other in 5.2'),
        ('Weakness', 'The professional repeats the same analysis for every session, also when nothing is new.', 'model 2.6, use case 14'),
        ('Weakness', 'When a machine does a task, the normative model sees only a missing task. It does not know who did the work.', 'nine sessions with fitness below 1'),
        ('Weakness', 'The log has only the names of the tasks. Without the answers of the gateways two different stories can look the same.', 'case 45'),
    ]
    return table(['', 'Observation', 'Where to see it'], rows, 'small')


# ==============================================================================================
# Appendices
# ==============================================================================================
def cases():
    out = []
    for t, c in ALL.items():
        sal, rows = u.SALARY[c['role']], ''
        for no, text, occ, lev in u.numbered(c['steps']):
            rows += '<tr><td>%s %s</td><td>%s</td><td>%s</td><td>%s</td></tr>' % (
                no, escape(text), n(occ, 0 if occ == int(occ) else 3 if occ < 0.1 else 2), lev.how if lev else '-', n(occ * lev * sal, 2) if lev else '-')
        rows += '<tr class="total"><td>Total (salary %s)</td><td></td><td></td><td>%s</td></tr>' % (n(sal, 2), n(u.cost(t), 2))
        out.append('<div class="case"><h4>%d. %s</h4><p>%s. %s</p><table><thead><tr><th>Step</th><th>Occ.</th><th>Lev.</th><th>Cost</th></tr></thead><tbody>%s</tbody></table></div>'
                   % (NO[t], escape(t), nice(c['role']), escape(c['goal']), rows))
    return ''.join(out)


def file_table():
    rows = [
        ('1. Landscape.drawio', 'AS-IS and TO-BE landscape, two pages'),
        ('2. BPMN models/AS-IS', '2.1 to 2.7, each one at handoff and at service level'),
        ('2. BPMN models/TO-BE', '2.8 slide 5 in BPMN, 2.9 to 2.12 the four processes'),
        ('3. Use cases, mockups and data model.drawio', 'use-case diagram, 22 mockups, three class diagrams'),
        ('4.1, 4.3', 'collapsed workflow of the AS-IS and of the TO-BE'),
        ('4.2, 4.4a, 4.4b, 4.4', 'the four scenarios with the parameters for BIMP'),
        ('4.5', 'the normative model with the settings for the log'),
        ('5.0, 5.1, 5.2, 5.3', 'normative log (MXML, CSV, XES), transition map, mined models (BPMN and Petri nets)'),
        ('5.4, 5.5, 5.6', 'log with the new cases, transition map, mined models'),
        ('5.7', 'the improved model'),
        ('6. STOCKMINERS - Report', 'this report, HTML and PDF'),
        ('figures/, results/, scripts/', 'pictures of all the models, numbers of the simulation and of the mining, Python scripts'),
    ]
    return table(['File', 'Content'], [(escape(a), escape(b)) for a, b in rows], 'small')


def sources():
    def link(url, text):
        return '<a href="%s">%s</a>' % (url, text)
    av, eri = 'https://www.alphavantage.co/', 'https://www.erieri.com/salary/job/%s/italy'
    items = [
        'The presentation of the team, "StockMiners - Agentic AI for Stock Analysis".',
        'Material of the course: project brief, reference factory, lecture "Agentic Engineering".',
        'Alpha Vantage: %s, %s, %s.' % (link(av + 'documentation/', 'documentation'), link(av + 'premium/', 'premium plans'), link(av + 'support/', 'limits of the free key')),
        'Salaries: ERI, yearly average in Italy for %s, %s, %s and %s. The pages do not allow automated reading, so the values come from the text of the search results. Please check them by hand.' % (
            link(eri % 'database-administrator', 'database administrator'), link(eri % 'data-analyst', 'data analyst'),
            link(eri % 'data-scientist', 'data scientist'), link(eri % 'portfolio-manager', 'portfolio manager')),
        'BIMP: %s. Apromore: %s.' % (link('https://bimp.cs.ut.ee/features/parameters', 'simulation parameters'),
                                     link('https://documentation.apromore.org/simulation/upperlimitsforsimulation.html', 'limits of a simulation')),
    ]
    return '<p>Web pages read on 28 December 2026.</p><ul>%s</ul>' % ''.join('<li>%s</li>' % i for i in items)


def visible_text(html):
    body = re.sub(r'<style.*?</style>|<script.*?</script>', ' ', html, flags=re.S)
    return re.sub(r'&[a-z#0-9]+;', ' ', re.sub(r'<[^>]+>', ' ', body))


def main():
    a, t = SC['AS-IS']['exact'], SC['TO-BE']['exact']
    proposals = t['visits']['APPROVE PROPOSAL'] - t['visits']['ASK QUESTION']
    desk_a = sum(u.cost(x) for x in u.DESK_TASKS)
    valid_sessions = u.DEV + u.PROD + u.EVAL
    llm = 3 * valid_sessions + proposals + t['visits']['ASK QUESTION'] + t['visits']['SET PREFERENCES']
    nm, vm = MIN['normal'], MIN['violated']
    q, qv = nm['models'], vm['models']
    v = dict(
        desk_asis=n(desk_a, 1), desk_tobe=n(t['desk'] / proposals, 1), conf_asis=n(a['configurations'], 1), conf_tobe=n(t['configurations'], 1),
        saving=pct(1 - t['cost'] / a['cost']), desk_share=pct(a['desk'] / a['cost'], 1), conf_share=pct(a['configuration_cost'] / a['factory']),
        cost_asis=n(a['cost']), stocks=u.STOCKS, raw=n(u.RAW), valid=pct(u.VALID, 1),
        sim_gap=pct(max(abs(SC[s]['replications']['cost_mean'] / SC[s]['exact']['cost'] - 1) for s in STEPS), 2),
        api_calls=4 * u.STOCKS + 1, llm_calls=n(round(llm, -3)),
        human_model=n(WHAT['human_model_approval']['extra']), human_model_share=pct(WHAT['human_model_approval']['share'], 2),
        blind=n(WHAT['blind_evaluation']['extra']), blind_share=pct(WHAT['blind_evaluation']['share'], 1),
        log_events=n(nm['events'] + 2 * nm['cases']), log_human=nm['events'], log_variants=nm['variants'], log_arcs=nm['arcs'], log_empty=nm['empty_cases'],
        v_events=n(vm['events'] + 2 * vm['cases']), v_variants=vm['variants'], found=MIN['conformance']['found'],
        n_eval=nm['task_counts'][u.label('EVALUATE CLASSIFIER')], prec_norm=n(q['Normative model (4.1)']['precision'], 3),
        prec_im=n(q['Inductive Miner']['precision'], 3), prec_imv=n(qv['Inductive Miner']['precision'], 3),
        prec_im2=n(qv['Inductive Miner, noise 0.2']['precision'], 3), fit_im2=qv['Inductive Miner, noise 0.2']['fitting'],
        prec_imp=n(qv['Improved model (5.7)']['precision'], 3),
        blocks_table=blocks_table(), process_table=process_table(), salary_table=salary_table(), cost_table=cost_table(),
        patterns_table=patterns_table(), rules_table=rules_table(), data_table=data_table(), prob_table=prob_table(), kpi_table=kpi_table(),
        questions_table=questions_table(), production_table=production_table(), whatif_table=whatif_table(), quality_normal=quality_table('normal'),
        quality_violated=quality_table('violated'), violation_table=violation_table(), conformance_table=conformance_table(), swot_table=swot_table(),
        cases=cases(), file_table=file_table(), sources=sources(), **figures())
    v['claims_table'], v['discussion'] = claims_table(v), discussion(v)
    # statements of the template that must stay true when the numbers change
    assert len(vm['new_arcs']) == 5 and len(MIN['conformance']['unfit']) == 9 and MIN['conformance']['false_alarms'] == 0
    assert not nm['noise_filter_changes_model'] and qv['Improved model (5.7)']['fitting'] == 100 and qv['Inductive Miner']['fitting'] == 100
    assert qv['Improved model (5.7)']['precision'] > qv['Inductive Miner, noise 0.2']['precision'] > qv['Inductive Miner']['precision']
    assert (q['Normative model (4.1)']['gateways'], qv['Improved model (5.7)']['gateways']) == (16, 21) and u.CHECKS == 15 and round(u.cost('DECIDE INVESTMENT'), 2) == 26.0
    assert all(SC[s]['replications']['max_waiting'] == 0 for s in STEPS) and len(u.USE_CASES) == 19 and len(u.USE_CASES_TOBE) == 3
    with open(os.path.join(HERE, 'report_template.html'), encoding='utf-8') as fh:
        html = Template(fh.read()).substitute(v)
    text = visible_text(html)
    assert ';' not in text, text[max(0, text.index(';') - 80):text.index(';') + 20]
    used = set(re.findall(r'\$(\w+)', open(os.path.join(HERE, 'report_template.html'), encoding='utf-8').read()))
    order = [int(k) for k in re.findall(r'<figcaption>Figure (\d+)', html)]
    assert order == list(range(1, len(FIGURES) + 1)), 'figures out of order: %s' % order
    print('placeholders never used:', sorted(set(v) - used) or 'none')
    with open(os.path.join(ROOT, OUT), 'w', encoding='utf-8', newline='\n') as fh:
        fh.write(html)
    print('wrote', OUT, len(html) // 1024, 'KB,', len(text.split()), 'words')


if __name__ == '__main__':
    main()
