# -*- coding: utf-8 -*-
"""Process mining on the log of the normative model (5.1) and on the log with the violations (5.4).

  5.2, 5.5   transition maps
  5.3, 5.6   mined models: map-based and Inductive Miner (BPMN for Signavio and Camunda, PNML for ProM)
  4.1, 5.7   Petri nets of the normative and of the improved model, for the replay in ProM
  results/mining.json, results/conformance.csv, results/quality.csv
"""
import csv
import json
import os

import usecases as u
from check_layout import check_model
from collapsed import collapsed
from layout import map_model, map_svg, tree_model
from make_logs import BAL, COV, NOTES, PLOT, SET, VAL, CFG
from mining import (END, START, Net, align, directly_follows, inductive, model_graph, quality, read_csv, reduce_tree,
                    token_replay, tree_text, variants, write_pnml)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEV_ROW = [BAL, COV, SET, PLOT, VAL, u.label('CHECK TEST RESULTS')]
DESK_ROW = [u.label(t) for t in u.DESK_TASKS + ['EVALUATE CLASSIFIER']]
ORDER = [START] + CFG + DEV_ROW + DESK_ROW + [END]
SIGNATURE = {'V1': CFG, 'V2': [SET], 'V3': NOTES}             # what is missing in each violation (the plot can be skipped during the validation)


def out(name):
    return os.path.join(ROOT, name)


def save(name, text):
    with open(out(name), 'w', encoding='utf-8', newline='\n') as fh:
        fh.write(text)


def main():
    normative, improved = model_graph(collapsed('AS-IS')), model_graph(collapsed('IMPROVED'))
    write_pnml(Net(normative), out('4.1 PetriNet_CollapsedWorkflow_AS-IS.pnml'), 'Normative model')
    write_pnml(Net(improved), out('5.7 PetriNet_ImprovedModel_NewCases.pnml'), 'Improved model')
    res, first_map = {}, None
    for key, src, map_no, model_no, tag in (('normal', '5.1 LOG_PM', '5.2', '5.3', 'LOG_PM'),
                                            ('violated', '5.4 LOG_Violated', '5.5', '5.6', 'LOG_Violated')):
        cases = read_csv(out(src + '.csv'))
        log, bare = variants(cases), variants(cases, endpoints=False)
        arcs = directly_follows(log)[0]
        first_map = first_map or arcs
        new = [k for k in arcs if k not in first_map]
        title = {'normal': 'Transition map of the normative log (100 sessions)', 'violated': 'Transition map of the log with violations (100 sessions)'}[key]
        svg = map_svg(log, ORDER, title, new)
        save('%s TransitionMap_%s.svg' % (map_no, tag), svg)
        models = [('Normative model (4.1)', collapsed('AS-IS')), ('Map-based model', map_model(log, (CFG, DESK_ROW, DEV_ROW), 'Map_' + tag, 'Map-based model of ' + src, new))]
        trees = {n: reduce_tree(inductive(bare, n)) for n in (0.0, 0.2)}
        for n, name in ((0.0, 'Inductive Miner'), (0.2, 'Inductive Miner, noise 0.2')):
            models.append((name, tree_model(trees[n], 'IM_%s_%d' % (tag, 10 * n), '%s of %s' % (name, src))))
        models.append(('Improved model (5.7)', collapsed('IMPROVED')))
        r = res[key] = {'cases': len(cases), 'events': sum(map(len, cases.values())) - 2 * len(cases), 'variants': len(log),
                        'arcs': len(arcs), 'empty_cases': bare[()], 'longest': max(map(len, bare)),
                        'new_arcs': [[a, b, arcs[a, b]] for a, b in new], 'tree': tree_text(trees[0.0]), 'tree_noise': tree_text(trees[0.2]),
                        'models': {}, 'task_counts': {t: sum(n * v.count(t) for v, n in log.items()) for t in ORDER[1:-1]}}
        for name, m in models:
            problems = [p for p in check_model(m)[0] if 'unnamed split' not in p]
            assert not problems, (name, problems)
            g = model_graph(m)
            r['models'][name] = quality(g, log)
            files = {'Map-based model': 'BPMN_MapBased_', 'Inductive Miner': 'BPMN_InductiveMiner_', 'Inductive Miner, noise 0.2': 'BPMN_InductiveMiner_noise0.2_'}
            if name in files and not (key == 'normal' and 'noise' in name and trees[0.0] == trees[0.2]):
                save('%s %s%s.bpmn' % (model_no, files[name], tag), m.xml())
                write_pnml(Net(g), out('%s %s%s.pnml' % (model_no, files[name].replace('BPMN', 'PetriNet'), tag)), name + ' of ' + src)
        r['noise_filter_changes_model'] = trees[0.0] != trees[0.2]
        print('\n%s: %d events of human tasks, %d variants, %d arcs in the map (%d new)' % (src, r['events'], r['variants'], r['arcs'], len(new)))
        for name, q in r['models'].items():
            print('  %-28s fitness %.3f (%3d of 100 fit)  precision %.3f  generalization %.3f  simplicity %.3f  = 19 / (%d + %d + %d)' % (
                name, q['fitness'], q['fitting'], q['precision'], q['generalization'], q['simplicity'], q['activities'], q['gateways'], q['flows']))

    # conformance of the 100 instances with violations, one by one
    with open(out('results/injected_violations.csv'), encoding='utf-8') as fh:
        injected = {r['Case_ID']: r['code'] for r in csv.DictReader(fh)}
    net, rows = Net(normative), []
    for c, trace in read_csv(out('5.4 LOG_Violated.csv')).items():
        fit, p, cons, m, r_ = token_replay(net, trace)
        missing = [a for kind, a, _ in align(net, trace)[1] if kind == 'model']
        found = next((k for k, sig in SIGNATURE.items() if missing == sig or missing and k == 'V2' and set(missing) == set(sig)), '' if not missing else '?')
        rows.append({'Case_ID': c, 'human_tasks': len(trace) - 2, 'produced': p, 'consumed': cons, 'missing': m, 'remaining': r_, 'fitness': round(fit, 4),
                     'skipped_activities': ' | '.join(u.task_of(a) for a in missing), 'violation_found': found, 'violation_injected': injected.get(c, '')})
    with open(out('results/conformance.csv'), 'w', encoding='utf-8', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    bad = [r for r in rows if r['fitness'] < 1]
    res['conformance'] = {'unfit': sorted(bad, key=lambda r: (r['violation_injected'], int(r['Case_ID']))),
                          'found': sum(r['violation_found'] == r['violation_injected'] != '' for r in rows),
                          'false_alarms': sum(bool(r['violation_found']) and not r['violation_injected'] for r in rows),
                          'average_unfit': sum(r['fitness'] for r in bad) / len(bad)}
    print('\nconformance: %d instances do not fit, %d of 9 violations named, %d false alarms' % (len(bad), res['conformance']['found'], res['conformance']['false_alarms']))
    for r in res['conformance']['unfit']:
        print('  case %3s  %s  fitness %.3f = 1/2 (1 - %d/%d) + 1/2 (1 - %d/%d)   skipped: %s' % (
            r['Case_ID'], r['violation_injected'], r['fitness'], r['missing'], r['consumed'], r['remaining'], r['produced'], r['skipped_activities'][:90]))
    with open(out('results/mining.json'), 'w', encoding='utf-8') as fh:
        json.dump(res, fh, indent=1)
    with open(out('results/quality.csv'), 'w', encoding='utf-8', newline='') as fh:
        w = csv.writer(fh)
        w.writerow(['log', 'model', 'fitness', 'fitting_instances', 'precision', 'generalization', 'simplicity', 'activities', 'gateways', 'sequence_flows'])
        for key in ('normal', 'violated'):
            for name, q in res[key]['models'].items():
                w.writerow([key, name] + [round(q[k], 4) for k in ('fitness', 'fitting', 'precision', 'generalization', 'simplicity', 'activities', 'gateways', 'flows')])


if __name__ == '__main__':
    main()
