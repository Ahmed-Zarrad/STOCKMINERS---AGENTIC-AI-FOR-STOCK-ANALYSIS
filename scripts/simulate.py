# -*- coding: utf-8 -*-
"""Discrete-event simulation of a collapsed BPMN model, reading the BIMP (QBP) block of the file.

It mirrors what BIMP does with the same parameters (arrivals, durations, resources, branch
probabilities), so results can be checked against a BIMP run. It can also write the event log in
BIMP's MXML layout, as a Disco-style CSV (with START/END endpoints) and as XES.
"""
import collections
import datetime as dt
import heapq
import itertools
import random
from xml.sax.saxutils import escape, quoteattr

import numpy as np
from lxml import etree

B = '{http://www.omg.org/spec/BPMN/20100524/MODEL}'
Q = '{http://www.qbp-simulator.com/Schema201212}'
TASK_TAGS = ('task', 'userTask', 'scriptTask', 'serviceTask', 'manualTask', 'sendTask', 'receiveTask', 'businessRuleTask')


def _dist(el):
    t = el.get('type')
    f = lambda k: float(el.get(k)) if el.get(k) not in (None, 'NaN') else None
    return (t, f('mean'), f('arg1'), f('arg2'))


def sample(d, rng):
    t, mean, a1, a2 = d
    if t == 'FIXED':
        return mean
    if t == 'UNIFORM':
        return rng.uniform(a1, a2)
    if t == 'NORMAL':
        return max(0.0, rng.gauss(mean, a1))
    if t == 'EXPONENTIAL':
        return rng.expovariate(1.0 / (a1 or mean))
    raise ValueError(t)


def mean_of(d):
    t, mean, a1, a2 = d
    return {'FIXED': mean, 'UNIFORM': None if a1 is None else (a1 + a2) / 2, 'NORMAL': mean,
            'EXPONENTIAL': a1 or mean}[t]


class CollapsedModel:
    def __init__(self, path):
        root = etree.parse(path).getroot()
        proc = root.find(B + 'process')
        self.process_id = proc.get('id')
        self.nodes, self.flows, self.flow_names = {}, {}, {}
        for el in proc:
            tag = etree.QName(el).localname
            if tag == 'sequenceFlow':
                self.flows[el.get('id')] = (el.get('sourceRef'), el.get('targetRef'))
                self.flow_names[el.get('id')] = el.get('name')
            elif tag in TASK_TAGS or tag.endswith('Event') or tag.endswith('Gateway'):
                self.nodes[el.get('id')] = {'tag': tag, 'name': el.get('name') or '', 'out': []}
        for fid, (s, t) in self.flows.items():
            self.nodes[s]['out'].append(fid)
            self.nodes[t]['in'] = self.nodes[t].get('in', 0) + 1
        info = root.find(Q + 'processSimulationInfo')
        self.instances = int(info.get('processInstances'))
        self.start = dt.datetime.strptime(info.get('startDateTime')[:19], '%Y-%m-%dT%H:%M:%S').replace(tzinfo=dt.timezone.utc)
        self.arrival = _dist(info.find(Q + 'arrivalRateDistribution'))
        self.resources = {}
        for r in info.iter(Q + 'resource'):
            self.resources[r.get('id')] = {'name': r.get('name'), 'amount': int(r.get('totalAmount')),
                                           'cph': float(r.get('costPerHour') or 0)}
        self.duration, self.resource_of, self.fixed_cost = {}, {}, {}
        for e in info.iter(Q + 'element'):
            eid = e.get('elementId')
            self.duration[eid] = _dist(e.find(Q + 'durationDistribution'))
            self.resource_of[eid] = e.find(Q + 'resourceIds').find(Q + 'resourceId').text
            self.fixed_cost[eid] = float(e.get('fixedCost') or 0)
        self.prob = {f.get('elementId'): float(f.get('executionProbability')) for f in info.iter(Q + 'sequenceFlow')}
        self.start_id = next(i for i, n in self.nodes.items() if n['tag'] == 'startEvent')

    def successor(self, nid, rng):
        out = self.nodes[nid]['out']
        if len(out) == 1:
            return self.flows[out[0]][1]
        r, acc = rng.random(), 0.0
        for fid in out:
            acc += self.prob[fid]
            if r < acc:
                return self.flows[fid][1]
        return self.flows[out[-1]][1]

    # ----- exact expected values (absorbing Markov chain over the nodes) -----
    def expected_visits(self):
        ids = list(self.nodes)
        idx = {n: i for i, n in enumerate(ids)}
        P = np.zeros((len(ids), len(ids)))
        for nid, n in self.nodes.items():
            out = n['out']
            for fid in out:
                p = 1.0 if len(out) == 1 or n['tag'] == 'parallelGateway' else self.prob[fid]
                t = self.flows[fid][1]
                if self.nodes[t]['tag'] == 'parallelGateway':     # a join goes on once, when all its branches have arrived
                    p /= self.nodes[t]['in']
                P[idx[nid], idx[t]] += p
        transient = [i for i, nid in enumerate(ids) if self.nodes[nid]['tag'] != 'endEvent']
        Qm = P[np.ix_(transient, transient)]
        N = np.linalg.inv(np.eye(len(transient)) - Qm)
        s = transient.index(idx[self.start_id])
        return {ids[transient[j]]: N[s, j] for j in range(len(transient))}

    def expected_human_work(self):
        v = self.expected_visits()
        out = {}
        for eid, d in self.duration.items():
            res = self.resources[self.resource_of[eid]]
            m = mean_of(d)
            out[self.nodes[eid]['name']] = {'visits': v.get(eid, 0.0), 'mean_s': m,
                                            'seconds': v.get(eid, 0.0) * m,
                                            'cost': v.get(eid, 0.0) * (m * res['cph'] / 3600 + self.fixed_cost[eid]),
                                            'role': res['name']}
        return out


def simulate(model, instances=None, seed=7, record=False, arrival=None):
    rng = random.Random(seed)
    n_inst = instances or model.instances
    arr = arrival or model.arrival
    heap, seq = [], itertools.count()
    t = 0.0
    for case in range(1, n_inst + 1):
        heapq.heappush(heap, (t, next(seq), 'node', (case, model.start_id)))
        t += sample(arr, rng)
    free = {rid: collections.deque('%s-%06d' % (r['name'], k + 1) for k in range(r['amount']))
            for rid, r in model.resources.items()}
    waiting = {rid: collections.deque() for rid in model.resources}
    busy = collections.Counter()
    log = collections.defaultdict(list)
    stats = {c: {'arrival': None, 'end': None, 'proc': 0.0, 'wait': 0.0, 'cost': 0.0, 'human': 0}
             for c in range(1, n_inst + 1)}
    arrived = collections.Counter()                 # branches that reached a parallel join
    task_stats = collections.defaultdict(lambda: {'count': 0, 'seconds': 0.0, 'wait': 0.0, 'cost': 0.0})

    def start_task(now, case, nid, assigned):
        rid = model.resource_of[nid]
        unit = free[rid].popleft()
        d = sample(model.duration[nid], rng)
        heapq.heappush(heap, (now + d, next(seq), 'done', (case, nid, unit, assigned, now, d)))

    def advance(now, case, nid):
        while True:
            node = model.nodes[nid]
            tag = node['tag']
            if tag == 'startEvent':
                stats[case]['arrival'] = now
                if record:
                    log[case].append(('START', nid, None, None, now, now, now, 0, 0))
                nid = model.successor(nid, rng)
            elif tag == 'endEvent':
                stats[case]['end'] = now
                if record:
                    log[case].append(('END', nid, None, None, now, now, now, 0, 0))
                return
            elif tag == 'parallelGateway':
                arrived[case, nid] += 1
                if arrived[case, nid] < node.get('in', 1):
                    return
                arrived[case, nid] = 0
                first, *others = [model.flows[f][1] for f in node['out']]
                for t in others:
                    advance(now, case, t)
                nid = first
            elif tag.endswith('Gateway'):
                nid = model.successor(nid, rng)
            elif nid in model.duration:
                rid = model.resource_of[nid]
                if free[rid]:
                    start_task(now, case, nid, now)
                else:
                    waiting[rid].append((case, nid, now))
                return
            else:  # task without simulation data: instantaneous
                nid = model.successor(nid, rng)

    while heap:
        now, _, kind, data = heapq.heappop(heap)
        if kind == 'node':
            advance(now, *data)
            continue
        case, nid, unit, assigned, started, d = data
        rid = model.resource_of[nid]
        res = model.resources[rid]
        cost = d * res['cph'] / 3600 + model.fixed_cost[nid]
        st = stats[case]
        st['proc'] += d
        st['wait'] += started - assigned
        st['cost'] += cost
        st['human'] += 1
        ts = task_stats[model.nodes[nid]['name']]
        ts['count'] += 1
        ts['seconds'] += d
        ts['wait'] += started - assigned
        ts['cost'] += cost
        busy[rid] += d
        if record:
            log[case].append((model.nodes[nid]['name'], nid, unit, rid, assigned, started, now,
                              model.fixed_cost[nid], d * res['cph'] / 3600))
        free[rid].append(unit)
        if waiting[rid]:
            c2, n2, a2 = waiting[rid].popleft()
            start_task(now, c2, n2, a2)
        advance(now, case, model.successor(nid, rng))

    span = max(s['end'] for s in stats.values()) - min(s['arrival'] for s in stats.values())
    cases = list(stats.values())
    with_human = [s for s in cases if s['human']]
    roles = {}
    for rid, r in model.resources.items():
        roles[r['name']] = {'units': r['amount'], 'busy_hours': busy[rid] / 3600,
                            'utilization': busy[rid] / (r['amount'] * span) if span else 0.0,
                            'cost': busy[rid] * r['cph'] / 3600}
    kpi = {
        'instances': n_inst, 'span_days': span / 86400,
        'cases_with_human_work': len(with_human),
        'avg_cycle_time_s': sum(s['end'] - s['arrival'] for s in cases) / len(cases),
        'avg_cycle_time_human_cases_s': (sum(s['end'] - s['arrival'] for s in with_human) / len(with_human)) if with_human else 0,
        'avg_processing_time_human_cases_s': (sum(s['proc'] for s in with_human) / len(with_human)) if with_human else 0,
        'avg_waiting_time_s': sum(s['wait'] for s in cases) / len(cases),
        'max_waiting_time_s': max(s['wait'] for s in cases),
        'total_cost': sum(s['cost'] for s in cases),
        'total_human_hours': sum(s['proc'] for s in cases) / 3600,
        'roles': roles,
        'tasks': {k: dict(v) for k, v in sorted(task_stats.items())},
    }
    return kpi, (log if record else None)


# ---------------------------------------------------------------------------------------------
# Log writers
# ---------------------------------------------------------------------------------------------
def _ts(model, seconds, fmt):
    t = model.start + dt.timedelta(seconds=seconds)
    if fmt == 'mxml':
        return t.strftime('%Y-%m-%dT%H:%M:%S.') + '%03d+00:00' % (t.microsecond // 1000)
    if fmt == 'csv':
        return t.strftime('%Y-%m-%dT%H:%M:%S.') + '%03d' % (t.microsecond // 1000)
    return t.strftime('%Y-%m-%dT%H:%M:%S.') + '%03d+00:00' % (t.microsecond // 1000)


def write_mxml(model, log, path):
    out = ['<?xml version="1.0" encoding="UTF-8" ?>',
           '<!-- MXML version 1.1 -->',
           '<!-- Written by the StockMiners simulation script, in the layout BIMP uses -->',
           '<WorkflowLog xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" '
           'xsi:noNamespaceSchemaLocation="http://is.tm.tue.nl/research/processmining/WorkflowLog.xsd">',
           '\t<Source program="com.qbpsimulator"/>',
           '\t<Process id=%s>' % quoteattr(model.process_id)]
    for case in sorted(log):
        out += ['\t\t<ProcessInstance id="%d">' % case,
                '\t\t\t<Data><Attribute name="LogType">MXML.EnactmentLog</Attribute></Data>']
        for name, nid, unit, rid, assigned, started, done, fixed, rcost in log[case]:
            for etype, when in (('assign', assigned), ('start', started), ('complete', done)):
                attrs = ['<Attribute name="elementId">%s</Attribute>' % nid,
                         '<Attribute name="processId">%s</Attribute>' % model.process_id]
                if rid and etype != 'assign':
                    attrs.append('<Attribute name="resourceId">%s</Attribute>' % rid)
                if rid and etype == 'complete':
                    attrs.append('<Attribute name="fixedCost">%s</Attribute>' % repr(float(fixed)))
                    attrs.append('<Attribute name="resourceCost">%s</Attribute>' % repr(float(rcost)))
                entry = ['\t\t\t<AuditTrailEntry>', '\t\t\t\t<Data>' + ''.join(attrs) + '</Data>',
                         '\t\t\t\t<WorkflowModelElement>%s</WorkflowModelElement>' % escape(name),
                         '\t\t\t\t<EventType>%s</EventType>' % etype,
                         '\t\t\t\t<Timestamp>%s</Timestamp>' % _ts(model, when, 'mxml')]
                if unit and etype != 'assign':
                    entry.append('\t\t\t\t<Originator>%s</Originator>' % escape(unit))
                entry.append('\t\t\t</AuditTrailEntry>')
                out += entry
        out.append('\t\t</ProcessInstance>')
    out += ['\t</Process>', '</WorkflowLog>']
    with open(path, 'w', encoding='utf-8', newline='\n') as fh:
        fh.write('\n'.join(out) + '\n')


def log_rows(model, log):
    """One row per activity instance, like Disco's CSV export with endpoints."""
    variants = collections.Counter(tuple(e[0] for e in log[c]) for c in log)
    rank = {v: i + 1 for i, (v, _) in enumerate(sorted(variants.items(), key=lambda kv: (-kv[1], kv[0])))}
    rows = []
    for case in sorted(log):
        v = rank[tuple(e[0] for e in log[case])]
        for name, nid, unit, rid, assigned, started, done, fixed, rcost in log[case]:
            rows.append({'Case_ID': str(case), 'Activity': name, 'Resource': unit or '',
                         'Variant': 'Variant %d' % v, 'Variant_index': str(v), 'elementId': nid,
                         'fixedCost': repr(float(fixed)) if rid else '', 'processId': model.process_id,
                         'resourceCost': repr(float(rcost)) if rid else '', 'resourceId': rid or '',
                         'Start_Time': _ts(model, started, 'csv'), 'End_Time': _ts(model, done, 'csv')})
    return rows


CSV_COLUMNS = ['Case_ID', 'Activity', 'Resource', 'Variant', 'Variant_index', 'elementId', 'fixedCost',
               'processId', 'resourceCost', 'resourceId', 'Start_Time', 'End_Time']


def write_csv(rows, path):
    import csv
    with open(path, 'w', encoding='utf-8', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=CSV_COLUMNS)
        w.writeheader()
        w.writerows(rows)


def write_xes(rows, path, log_name):
    by_case = collections.OrderedDict()
    for r in rows:
        by_case.setdefault(r['Case_ID'], []).append(r)
    out = ['<?xml version="1.0" encoding="UTF-8" ?>',
           '<log xes.version="1.0" xes.features="nested-attributes" xmlns="http://www.xes-standard.org/">',
           '\t<extension name="Lifecycle" prefix="lifecycle" uri="http://www.xes-standard.org/lifecycle.xesext"/>',
           '\t<extension name="Organizational" prefix="org" uri="http://www.xes-standard.org/org.xesext"/>',
           '\t<extension name="Time" prefix="time" uri="http://www.xes-standard.org/time.xesext"/>',
           '\t<extension name="Concept" prefix="concept" uri="http://www.xes-standard.org/concept.xesext"/>',
           '\t<global scope="trace"><string key="concept:name" value="__INVALID__"/></global>',
           '\t<global scope="event"><string key="concept:name" value="__INVALID__"/>'
           '<string key="lifecycle:transition" value="complete"/></global>',
           '\t<classifier name="Activity" keys="concept:name"/>',
           '\t<string key="concept:name" value=%s/>' % quoteattr(log_name)]
    for case, events in by_case.items():
        out.append('\t<trace><string key="concept:name" value=%s/>' % quoteattr(case))
        for r in events:
            res = '<string key="org:resource" value=%s/>' % quoteattr(r['Resource']) if r['Resource'] else ''
            out.append('\t\t<event><string key="concept:name" value=%s/><string key="lifecycle:transition" value="complete"/>'
                       '<date key="time:timestamp" value="%s+00:00"/><date key="start_timestamp" value="%s+00:00"/>%s</event>'
                       % (quoteattr(r['Activity']), r['End_Time'], r['Start_Time'], res))
        out.append('\t</trace>')
    out.append('</log>')
    with open(path, 'w', encoding='utf-8', newline='\n') as fh:
        fh.write('\n'.join(out) + '\n')
