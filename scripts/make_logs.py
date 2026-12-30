# -*- coding: utf-8 -*-
"""Writes the event log of the normative model (5.0, 5.1) and the log with the violations (5.4).

Normative log: 100 tokens, 1 second and 1 EUR per task, 10 resources, 50% on every gateway, as the brief asks.
The seed is the first one in which all the 19 human tasks appear, every violation finds at least three cases, and
CHECK LEARNING PLOT still appears after the three cases without it.

Violations: three realistic ones, three instances each, in nine different cases. In each one a human task of the
normative model is skipped because a machine has already done the work. results/injected_violations.csv lists them.
"""
import collections
import csv
import os
import random

import usecases as u
from simulate import CollapsedModel, log_rows, simulate, write_csv, write_mxml, write_xes

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CFG = [u.label(t) for t in u.CONFIG_TASKS]
BAL, COV, SET, PLOT, VAL, RISK = [u.label(t) for t in ('CHECK DATA BALANCING', 'CHECK COVERAGE', 'SET #ITERATIONS', 'CHECK LEARNING PLOT',
                                                       'CHECK VALIDATION RESULTS', 'CHECK RISK')]
NOTES = [u.label(t) for t in u.DESK_TASKS[:3]]
VIOLATIONS = [('V1', 'Classes not balanced, but nobody fills in the seven forms again: the missing sessions come from the memory'),
              ('V2', 'Nobody sets the iterations or checks the learning plot: the pipeline has already trained the classifiers'),
              ('V3', 'Nobody analyzes the stock by hand: the notes of the agents are ready')]


def skipped(code, trace):
    """Positions that the violation removes from the trace, [] if the trace is not eligible."""
    if code == 'V1':
        for i in range(len(trace) - 8):
            if trace[i] == BAL and trace[i + 1:i + 8] == CFG:
                return list(range(i + 1, i + 8))
    if code == 'V2':
        for i, a in enumerate(trace[:-1]):
            if a == COV and trace[i + 1] == SET:
                return list(range(i + 1, trace.index(VAL, i)))
    if code == 'V3':
        for i in range(len(trace) - 3):
            if trace[i:i + 4] == NOTES + [RISK]:
                return [i, i + 1, i + 2]
    return []


def cases_of(rows):
    out = collections.OrderedDict()
    for r in rows:
        out.setdefault(r['Case_ID'], []).append(r)
    return out


def names(events):
    return [e['Activity'] for e in events]


def main():
    gen = CollapsedModel(os.path.join(ROOT, '4.5 Simulation_LogGeneration.bpmn'))
    tasks = {n['name'] for i, n in gen.nodes.items() if i in gen.duration}
    for seed in range(1, 10000):
        _, log = simulate(gen, seed=seed, record=True)
        rows = log_rows(gen, log)
        cases = cases_of(rows)
        eligible = {c: [k for k, ev in cases.items() if skipped(c, names(ev))] for c, _ in VIOLATIONS}
        if tasks <= {r['Activity'] for r in rows} and min(map(len, eligible.values())) >= 3 and sum(PLOT in names(ev) for ev in cases.values()) >= 4:
            break
    write_mxml(gen, log, os.path.join(ROOT, '5.0 simulation_logs.mxml'))
    write_csv(rows, os.path.join(ROOT, '5.1 LOG_PM.csv'))
    write_xes(rows, os.path.join(ROOT, '5.1 LOG_PM.xes'), 'STOCKMINERS - log of the normative model')
    print('seed %d: %d cases, %d events (%d of human tasks), %d variants' % (
        seed, len(cases), len(rows), sum(r['Activity'] not in ('START', 'END') for r in rows), len({r['Variant'] for r in rows})))

    rng, used, injected = random.Random(2027), set(), []
    for code, text in sorted(VIOLATIONS, key=lambda v: len(eligible[v[0]])):      # the rarest first
        chosen = rng.sample([c for c in eligible[code] if c not in used], 3)
        used |= set(chosen)
        for c in sorted(chosen, key=int):
            pos = skipped(code, names(cases[c]))
            injected.append({'Case_ID': c, 'code': code, 'violation': text, 'events_removed': len(pos)})
            cases[c] = [e for i, e in enumerate(cases[c]) if i not in pos]
        print('%s possible in %2d cases, injected in %s' % (code, len(eligible[code]), ', '.join(sorted(chosen, key=int))))
    count = collections.Counter(tuple(names(ev)) for ev in cases.values())
    rank = {v: i + 1 for i, (v, _) in enumerate(sorted(count.items(), key=lambda kv: (-kv[1], kv[0])))}
    out = [dict(e, Variant='Variant %d' % rank[tuple(names(ev))], Variant_index=str(rank[tuple(names(ev))])) for ev in cases.values() for e in ev]
    write_csv(out, os.path.join(ROOT, '5.4 LOG_Violated.csv'))
    write_xes(out, os.path.join(ROOT, '5.4 LOG_Violated.xes'), 'STOCKMINERS - log with violations')
    with open(os.path.join(ROOT, 'results', 'injected_violations.csv'), 'w', encoding='utf-8', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=['Case_ID', 'code', 'violation', 'events_removed'])
        w.writeheader()
        w.writerows(sorted(injected, key=lambda x: (x['code'], int(x['Case_ID']))))
    print('violated log: %d events, %d variants' % (len(out), len(count)))


if __name__ == '__main__':
    main()
