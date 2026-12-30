# -*- coding: utf-8 -*-
"""Runs the four scenarios and the what-if questions. Writes results/simulation.json and two CSV tables.

Every scenario is calculated twice:
  exact      expected number of executions of every task (absorbing Markov chain on the collapsed workflow)
  simulated  30,000 tokens, event by event, with the same data that BIMP reads from the .bpmn files
"""
import collections
import csv
import json
import os
import statistics
import sys

import usecases as u
from collapsed import INSTANCES
from simulate import CollapsedModel, simulate

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'results')
SCENARIOS = [('AS-IS', '4.2 Simulation_AS-IS.bpmn'),
             ('STEP1', '4.4a Simulation_TO-BE step 1 (handoff).bpmn'),
             ('STEP2', '4.4b Simulation_TO-BE step 2 (service).bpmn'),
             ('TO-BE', '4.4 Simulation_TO-BE.bpmn')]
SEEDS = [7, 11, 23, 42, 77]
N = u.CLASSIFIERS
DESK = set(u.DESK_TASKS + u.DESK_TOBE)
PER_PROPOSAL = ['EXPLAIN RESULTS', 'ANSWER QUESTION']


def group(task):
    return 'agents' if task in u.AGENT_TASKS else 'desk' if task in DESK else 'factory'


def kpis(visits, handoffs=None):
    """visits: executions of every task for ONE classifier. Factory and desk are human work, agents is the third part."""
    total = {t: visits[t] * u.cost(t) for t in visits}
    g = collections.Counter()
    for t, c in total.items():
        g[group(t)] += c
    human = {t: v for t, v in visits.items() if group(t) != 'agents'}
    out = {'visits': visits, 'cost_by_task': total, 'cost': sum(total.values()), 'factory': g['factory'], 'desk': g['desk'],
           'human': g['factory'] + g['desk'], 'agents': g['agents'],
           'executions': sum(human.values()), 'executions_per_session': sum(human.values()) / u.RAW,
           'agent_executions': sum(visits.values()) - sum(human.values()),
           'cost_per_execution': (g['factory'] + g['desk']) / sum(human.values()),
           'configurations': visits.get('CONFIGURE INGESTION SYSTEM', visits.get('SET PREFERENCES', 0)),
           'configuration_cost': sum(total.get(t, 0) for t in u.CONFIG_TASKS + ['SET PREFERENCES'])}
    if handoffs is not None:
        out['handoffs'] = handoffs
    return out


def exact(model):
    v = model.expected_visits()
    names = {eid: u.task_of(model.nodes[eid]['name']) for eid in model.duration}
    return kpis({names[e]: v[e] * INSTANCES / N for e in names})


def simulated(model, seed):
    k, log = simulate(model, INSTANCES, seed, record=True)
    visits = {u.task_of(t): s['count'] / N for t, s in k['tasks'].items()}
    for eid in model.duration:                       # a rare task may never happen in one run
        visits.setdefault(u.task_of(model.nodes[eid]['name']), 0.0)
    h = 0
    for ev in log.values():
        roles = [e[0].split(':')[0] for e in ev if e[3] and u.task_of(e[0]) not in u.AGENT_TASKS]      # between people
        h += sum(a != b for a, b in zip(roles, roles[1:]))
    out = kpis(visits, h / N)
    out['cost_measured'] = k['total_cost'] / N       # with the +/- 5% durations
    out['waiting'] = k['max_waiting_time_s']
    return out


def with_prob(model, changes):
    """Exact KPIs after changing YES probabilities: {gateway: p}."""
    old = dict(model.prob)
    for g, p in changes.items():
        yes, no = [f for f in model.nodes[g]['out']]
        if model.flow_names[yes] == 'NO':
            yes, no = no, yes
        model.prob[yes], model.prob[no] = p, 1 - p
    try:
        return exact(model)
    finally:
        model.prob = old


def main():
    os.makedirs(OUT, exist_ok=True)
    res = {'instances': INSTANCES, 'classifiers': N, 'raw_sessions': u.RAW, 'scenarios': {}}
    models = {}
    for key, fname in SCENARIOS:
        m = models[key] = CollapsedModel(os.path.join(ROOT, fname))
        ex = exact(m)
        runs = [simulated(m, s) for s in SEEDS]
        costs = [r['cost_measured'] for r in runs]
        res['scenarios'][key] = {'exact': ex, 'simulated': runs[0],
                                 'replications': {'cost_mean': statistics.mean(costs), 'cost_sd': statistics.stdev(costs),
                                                  'factory_mean': statistics.mean(r['factory'] for r in runs),
                                                  'factory_sd': statistics.stdev(r['factory'] for r in runs),
                                                  'handoffs_mean': statistics.mean(r['handoffs'] for r in runs),
                                                  'configurations_mean': statistics.mean(r['configurations'] for r in runs),
                                                  'max_waiting': max(r['waiting'] for r in runs)}}
        r = res['scenarios'][key]['replications']
        print('%-6s exact %10.0f  one run %10.0f  5 runs %10.0f +/- %5.0f | factory %7.0f (sim %7.0f +/- %4.0f) desk %8.0f | '
              'agents %7.0f | configurations %5.2f handoffs %6.1f waiting %g'
              % (key, ex['cost'], costs[0], r['cost_mean'], r['cost_sd'], ex['factory'], r['factory_mean'], r['factory_sd'],
                 ex['desk'], ex['agents'], ex['configurations'], r['handoffs_mean'], r['max_waiting']))
        assert r['max_waiting'] == 0, 'tokens wait for a resource: increase the inter-arrival time'
        assert abs(r['cost_mean'] / ex['cost'] - 1) < 0.02, 'simulation and exact values disagree'

    a, t = res['scenarios']['AS-IS']['exact'], res['scenarios']['TO-BE']['exact']
    wi = res['what_if'] = {}
    # 1. share of questions
    wi['questions'], base_steps = [], u.USE_CASES_TOBE['APPROVE PROPOSAL']['steps']
    for p in (0, .1, .2, 1 / 3, .5):
        u.USE_CASES_TOBE['APPROVE PROPOSAL']['steps'] = u.approve_steps(p)
        k = with_prob(models['TO-BE'], {'G_ask': p})
        wi['questions'].append({'p': p, 'questions_per_proposal': p / (1 - p), 'cost': k['cost'],
                                'per_proposal': (k['desk'] + sum(k['cost_by_task'][x] for x in PER_PROPOSAL)) / (u.PROD + u.EVAL)})
    #    the task level saves something only below this share of questions, and only above this share of followed proposals
    def tobe(p, follow):
        keep, u.P_FOLLOW = u.P_FOLLOW, follow
        u.USE_CASES_TOBE['APPROVE PROPOSAL']['steps'] = u.approve_steps(p)
        u.P_FOLLOW = keep
        return with_prob(models['TO-BE'], {'G_ask': p})['cost']

    def equal(f, low, high):                         # f grows from low to high: where is it equal to step 2?
        for _ in range(50):
            mid = (low + high) / 2
            low, high = (mid, high) if f(mid) < res['scenarios']['STEP2']['exact']['cost'] else (low, mid)
        return low
    p = equal(lambda x: tobe(x, u.P_FOLLOW), 0, .5)
    wi['task_level_limit'] = {'share_of_reviews_with_question': p, 'questions_per_proposal': p / (1 - p),
                              'share_of_followed_proposals': 1 - equal(lambda x: tobe(u.PROB_TOBE['G_ask'], 1 - x), 0, 1)}
    u.USE_CASES_TOBE['APPROVE PROPOSAL']['steps'] = base_steps
    # 2. number of production sessions of a classifier
    rows, decide = [], u.USE_CASES['DECIDE INVESTMENT']
    for prod in (1000, 2500, 5000, 10000):
        decide['steps'] = u.decide_steps(prod / (prod + u.EVAL))
        valid = u.DEV + prod + u.EVAL
        raw = valid / u.VALID
        ch = {'G_first': 1 / raw, 'G_dev': u.DEV / valid, 'G_eval': u.EVAL / (prod + u.EVAL)}
        scale = raw / u.RAW
        rows.append({'production': prod, 'asis': with_prob(models['AS-IS'], ch)['cost'] * scale,
                     'tobe': with_prob(models['TO-BE'], ch)['cost'] * scale})
    wi['production'] = rows
    decide['steps'] = u.decide_steps(0)              # in the evaluation phase there is no label to compare
    # 3. blind evaluation: the 50 evaluation sessions are analysed by hand before the proposal is shown
    by_hand = sum(u.cost(x) for x in u.DESK_TASKS)
    decide['steps'] = u.decide_steps(u.P_PRODUCTION)
    wi['blind_evaluation'] = {'extra': u.EVAL * by_hand, 'share': u.EVAL * by_hand / t['cost']}
    # 4. a data scientist approves every new model
    models_per_classifier = 1 / u.PROB_TOBE['G_model']
    extra = models_per_classifier * (u.cost('CHECK VALIDATION RESULTS') + u.cost('CHECK TEST RESULTS'))
    wi['human_model_approval'] = {'extra': extra, 'share': extra / t['cost']}
    # 5. empty Memory Unit: the first of the five classifiers must collect its sessions as in the AS-IS
    first = with_prob(models['TO-BE'], {'G_suff': u.PROB_ASIS['G_suff'], 'G_model': u.P_BALANCED * u.P_COVERED * 0.99})
    wi['cold_start'] = {'configurations_first': first['configurations'],
                        'configurations_mean': (first['configurations'] + (N - 1) * t['configurations']) / N,
                        'cost_mean': (first['cost'] + (N - 1) * t['cost']) / N}
    # 6. one more agent or one more analysis by hand (as long as the technical analysis)
    #    TO-BE: the professional reads one more explanation (one rule), and the agent works on every valid session
    wi['fourth_agent'] = {'tobe_per_session': u.rule() * u.SALARY[u.IP] + u.cost('SUMMARIZE TECHNICAL SIGNALS') * (u.DEV + u.PROD + u.EVAL) / (u.PROD + u.EVAL),
                          'asis_per_session': u.cost('ANALYZE TECHNICAL INDICATORS')}
    # 7. other salaries
    base, wi['salaries'] = dict(u.SALARY), []
    for name, sal in (('ERI (used here)', base), ('all people paid the same', dict.fromkeys(u.ROLES, statistics.mean(base[r] for r in u.ROLES))),
                      ('professional paid twice as much', {**base, u.IP: 2 * base[u.IP]}),
                      ('agents ten times more expensive', {a_: 10 * base[a_] for a_ in u.AGENTS})):
        u.SALARY.update({**base, **sal})
        ca, ct = exact(models['AS-IS']), exact(models['TO-BE'])
        wi['salaries'].append({'name': name, 'asis': ca['cost'], 'tobe': ct['cost'], 'ratio': ct['cost'] / ca['cost']})
    u.SALARY.update(base)
    # 8. the levels of the agents are not measured yet: how much more can they cost before the saving is zero?
    wi['agents'] = {'share_of_tobe': t['agents'] / t['cost'], 'break_even_factor': (a['cost'] - t['human']) / t['agents'],
                    'retry': [{'retry': r_, 'cost': t['human'] + t['agents'] * (1 + r_) / (1 + u.RETRY)} for r_ in (0, u.RETRY, .3, 1)]}

    with open(os.path.join(OUT, 'simulation.json'), 'w', encoding='utf-8') as fh:
        json.dump(res, fh, indent=1)
    with open(os.path.join(OUT, 'tasks_by_scenario.csv'), 'w', encoding='utf-8', newline='') as fh:
        w = csv.writer(fh)
        w.writerow(['scenario', 'task', 'role', 'cost_per_execution', 'executions_exact', 'executions_simulated', 'cost_exact', 'cost_simulated'])
        for key, _ in SCENARIOS:
            s = res['scenarios'][key]
            for x in s['exact']['visits']:
                w.writerow([key, x, u.case_of(x)['role'], round(u.cost(x), 4), round(s['exact']['visits'][x], 3), round(s['simulated']['visits'][x], 3),
                            round(s['exact']['cost_by_task'][x], 1), round(s['simulated']['cost_by_task'][x], 1)])
    print('\nTO-BE / AS-IS = %.3f   factory %.3f   desk %.3f' % (t['cost'] / a['cost'], t['factory'] / a['factory'], t['desk'] / a['desk']))
    print(json.dumps(wi, indent=1))


if __name__ == '__main__':
    sys.exit(main())
