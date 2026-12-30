# -*- coding: utf-8 -*-
"""Process mining in plain Python (no external library).

  transition map        directly_follows(), like the map of Disco
  Inductive Miner       inductive(log, noise): noise 0 = IM, noise > 0 = IMf (Leemans, Fahland, van der Aalst)
  map-based miner       map_graph(log): one XOR split after and one XOR join before every activity that needs it
  conformance           token_replay() with the course formula, align() to name the skipped activities
  quality               fitness, precision, generalization, simplicity

A log is a Counter {trace: frequency}, a trace is a tuple of activity names.
test_mining.py checks everything against logs with known answers.
"""
import collections
import csv
import heapq
import itertools
from xml.sax.saxutils import escape

Counter = collections.Counter
TAU = ('tau',)
START, END = 'START', 'END'
LOG_MOVE = 20


# ---------------------------------------------------------------------------------------------
# Log
# ---------------------------------------------------------------------------------------------
def read_csv(path):
    """Disco-style CSV -> {case: [activity, ...]} in the order of the file."""
    cases = collections.OrderedDict()
    with open(path, encoding='utf-8') as fh:
        for r in csv.DictReader(fh):
            cases.setdefault(r['Case_ID'], []).append(r['Activity'])
    return cases


def variants(cases, endpoints=True):
    return Counter(tuple(a for a in t if endpoints or a not in (START, END)) for t in cases.values())


def directly_follows(log):
    d, s, e = Counter(), Counter(), Counter()
    for t, n in log.items():
        if t:
            s[t[0]] += n
            e[t[-1]] += n
            for a, b in zip(t, t[1:]):
                d[a, b] += n
    return d, s, e


def alphabet(log):
    return sorted({a for t in log for a in t})


# ---------------------------------------------------------------------------------------------
# Inductive Miner
# ---------------------------------------------------------------------------------------------
def _components(nodes, linked):
    """Connected components. linked(a, b): is there an edge, in any direction?"""
    nodes, groups = list(nodes), []
    left = set(nodes)
    for a in nodes:
        if a not in left:
            continue
        left.discard(a)
        group, todo = [a], [a]
        while todo:
            x = todo.pop()
            for y in [y for y in nodes if y in left and linked(x, y)]:
                left.discard(y)
                group.append(y)
                todo.append(y)
        groups.append(sorted(group))
    return groups


def _reach(acts, d):
    succ = collections.defaultdict(set)
    for a, b in d:
        succ[a].add(b)
    out = {}
    for a in acts:
        seen, todo = set(), [a]
        while todo:
            for y in succ[todo.pop()] - seen:
                seen.add(y)
                todo.append(y)
        out[a] = seen
    return out


def _keep_blocks(groups, d, s, e):
    """Strict sequence cut (Leemans, Robust Process Mining with Guarantees, 2017): neighbouring groups that can only
    be skipped together stay together, so that a block does not become a chain of optional activities."""
    g, n = [set(x) for x in groups], len(groups)
    where = {a: i for i, x in enumerate(groups) for a in x}
    came = [-1 if x & set(s) else n for x in g]        # earliest group that leads into this one (-1 = start)
    goes = [n if x & set(e) else -1 for x in g]        # latest group reached from this one (n = end)
    for a, b in d:
        came[where[b]] = min(came[where[b]], where[a])
        goes[where[a]] = max(goes[where[a]], where[b])
    jumps = [(where[a], where[b]) for a, b in d] + [(-1, where[a]) for a in s] + [(where[a], n) for a in e]
    for p in range(n):
        if any(i < p < j for i, j in jumps):           # group p can be skipped
            q = p - 1
            while q >= 0 and goes[q] <= p:
                g[p], g[q], q = g[p] | g[q], set(), q - 1
            q = p + 1
            while q < n and came[q] >= p:
                g[p], g[q], q = g[p] | g[q], set(), q + 1
    return [sorted(x) for x in g if x]


def find_cut(acts, d, s, e):
    if len(acts) < 2:
        return None
    # exclusive choice: the map falls into separate pieces
    g = _components(acts, lambda a, b: (a, b) in d or (b, a) in d)
    if len(g) > 1:
        return 'xor', g
    # sequence: the groups can only be reached in one direction
    r = _reach(acts, d)
    groups = [[a] for a in acts]
    merged = True
    while merged:
        merged = False
        for x, y in itertools.combinations(groups, 2):
            xy = any(b in r[a] for a in x for b in y)
            yx = any(a in r[b] for a in x for b in y)
            if xy == yx:
                groups = [z for z in groups if z is not x and z is not y] + [sorted(x + y)]
                merged = True
                break
    if len(groups) > 1:
        after = {id(x): sum(any(b in r[a] for a in x for b in y) for y in groups if y is not x) for x in groups}
        groups = _keep_blocks(sorted(groups, key=lambda x: -after[id(x)]), d, s, e)
        if len(groups) > 1:
            return 'seq', groups
    # parallel: every activity of a group is followed by, and follows, every activity of the others
    g = _components(acts, lambda a, b: not ((a, b) in d and (b, a) in d))
    good = [x for x in g if any(a in s for a in x) and any(a in e for a in x)]
    bad = [x for x in g if x not in good]
    if good and bad:
        good[0] = sorted(good[0] + [a for x in bad for a in x])
    if len(good) > 1:
        return 'and', good
    # loop: a body with all the start and end activities, and parts that go from an end back to a start
    body = set(s) | set(e)
    redo = _components([a for a in acts if a not in body], lambda a, b: (a, b) in d or (b, a) in d)
    ok = []
    for part in redo:
        p = set(part)
        bad = any((a, b) in d for a in s if a not in e for b in p) or any((a, b) in d for a in p for b in e if b not in s)
        into = [b for b in p if any((a, b) in d for a in e)]
        back = [a for a in p if any((a, b) in d for b in s)]
        bad = bad or any((a, b) not in d for b in into for a in e) or any((a, b) not in d for a in back for b in s)
        # an inner activity of the body must not touch the part
        bad = bad or any(((a, b) in d and a not in e) or ((b, a) in d and a not in s) for a in body for b in p)
        if bad:
            body |= p
        else:
            ok.append(part)
    if ok:
        return 'loop', [sorted(body)] + ok
    return None


def _split(log, op, groups):
    out = [Counter() for _ in groups]
    sets = [set(g) for g in groups]
    for t, n in log.items():
        if op == 'xor':
            i = max(range(len(groups)), key=lambda k: sum(a in sets[k] for a in t))
            out[i][tuple(a for a in t if a in sets[i])] += n
        elif op == 'and':
            for k, g in enumerate(sets):
                out[k][tuple(a for a in t if a in g)] += n
        elif op == 'seq':
            # cut the trace into one segment for each group, leaving out as few events as possible
            best = {0: (0, ())}                       # position -> (events left out, cut positions)
            for g in sets:
                new = {}
                for i, (c, cuts) in best.items():
                    cc = c
                    for j in range(i, len(t) + 1):
                        if j > i:
                            cc += t[j - 1] not in g
                        if j not in new or cc < new[j][0]:
                            new[j] = (cc, cuts + (j,))
                best = new
            i = 0
            for k, j in enumerate(best[len(t)][1]):
                out[k][tuple(a for a in t[i:j] if a in sets[k])] += n
                i = j
        else:                                          # loop
            last = None
            for k, run in itertools.groupby(t, key=lambda a: next(i for i, g in enumerate(sets) if a in g)):
                if k and last != 0:
                    out[0][()] += n                    # the body was skipped
                out[k][tuple(run)] += n
                last = k
            if last != 0:
                out[0][()] += n
    return out


def inductive(log, noise=0.0):
    """Process tree: ('act', a), ('tau',), ('seq' | 'xor' | 'and' | 'loop', [children])."""
    log = Counter({t: n for t, n in log.items() if n})
    acts, total = alphabet(log), sum(log.values())
    if not acts:
        return TAU
    empty = log.pop((), 0)
    if empty and not (noise and empty < noise * total):
        return ('xor', [TAU, inductive(log, noise)])
    total -= empty
    if len(acts) == 1:
        p = total / float(sum(len(t) * n for t, n in log.items()) + total)
        if all(len(t) == 1 for t in log) or (noise and abs(0.5 - p) <= noise):
            return ('act', acts[0])
    d, s, e = directly_follows(log)
    cut = find_cut(acts, d, s, e)
    if cut is None and noise:                          # IMf: drop the rare arcs and look again
        top = Counter(e)
        for (a, _), n in d.items():
            top[a] = max(top[a], n)
        cut = find_cut(acts, {k: n for k, n in d.items() if n >= noise * top[k[0]]}, s, e)
    if cut:
        op, groups = cut
        sub = [inductive(x, noise) for x in _split(log, op, groups)]
        if op == 'loop':
            return ('loop', [sub[0], sub[1] if len(sub) == 2 else ('xor', sub[1:])])
        return (op, sub)
    return _fall_through(log, acts, s, e, noise)


def _without(log, a):
    out = Counter()
    for t, n in log.items():
        out[tuple(x for x in t if x != a)] += n
    return out


def _fall_through(log, acts, s, e, noise):
    if len(acts) > 1:
        for a in acts:                                 # an activity that happens exactly once in every trace
            if all(t.count(a) == 1 for t in log):
                return ('and', [('act', a), inductive(_without(log, a), noise)])
        for a in acts:                                 # an activity that hides a cut
            rest = _without(log, a)
            keep = Counter({t: n for t, n in rest.items() if t})
            if find_cut(alphabet(keep), *directly_follows(keep)):
                only = Counter()
                for t, n in log.items():
                    only[tuple(x for x in t if x == a)] += n
                return ('and', [inductive(only, noise), inductive(rest, noise)])
    for strict in (True, False):                       # the whole behaviour is repeated
        new = Counter()
        for t, n in log.items():
            i = 0
            for j in range(1, len(t)):
                if t[j] in s and (not strict or t[j - 1] in e):
                    new[t[i:j]] += n
                    i = j
            new[t[i:]] += n
        if sum(new.values()) > sum(log.values()):
            return ('loop', [inductive(new, noise), TAU])
    return ('loop', [('xor', [('act', a) for a in acts]), TAU])      # flower model


def reduce_tree(t):
    """Same behaviour, fewer operators."""
    if t[0] in ('act', 'tau'):
        return t
    op, kids = t[0], [reduce_tree(k) for k in t[1]]
    if op == 'loop':
        body, redo = kids
        if redo == TAU and body[0] == 'loop' and body[1][1] == TAU:
            return body
        return ('loop', [body, redo])
    flat = []
    for k in kids:
        flat += k[1] if k[0] == op else [k]
    if op in ('seq', 'and'):
        flat = [k for k in flat if k != TAU]
    elif op == 'xor' and TAU in flat:
        flat = [TAU] + [k for k in flat if k != TAU]
    return TAU if not flat else flat[0] if len(flat) == 1 else (op, flat)


def tree_text(t):
    if t[0] == 'act':
        return t[1]
    if t[0] == 'tau':
        return 'tau'
    return '%s(%s)' % ({'seq': '->', 'xor': 'X', 'and': '+', 'loop': '*'}[t[0]], ', '.join(tree_text(k) for k in t[1]))


# ---------------------------------------------------------------------------------------------
# BPMN graphs
# ---------------------------------------------------------------------------------------------
class Graph:
    """nodes {id: (kind, name)} with kind start, end, task, xor, and.  flows: list of (source, target)."""

    def __init__(self):
        self.nodes, self.flows, self.k = collections.OrderedDict(), [], 0

    def add(self, kind, name=''):
        self.k += 1
        self.nodes['n%d' % self.k] = (kind, name)
        return 'n%d' % self.k

    def flow(self, a, b):
        self.flows.append((a, b))

    def ins(self, n):
        return [f for f in self.flows if f[1] == n]

    def outs(self, n):
        return [f for f in self.flows if f[0] == n]

    def size(self):
        kinds = Counter(k for k, _ in self.nodes.values())
        return kinds['task'], kinds['xor'] + kinds['and'], len(self.flows)

    def simplify(self):
        """Removes useless gateways and joins equal ones in a row. The behaviour does not change."""
        again = True
        while again:
            again = False
            self.flows = [f for i, f in enumerate(self.flows)
                          if not (self.nodes[f[0]][0] == self.nodes[f[1]][0] == 'xor' and (f[0] == f[1] or f in self.flows[:i]))]
            for g, (kind, _) in list(self.nodes.items()):
                if kind not in ('xor', 'and'):
                    continue
                i, o = self.ins(g), self.outs(g)
                if len(i) == len(o) == 1:
                    new = [(i[0][0], o[0][1])]
                elif len(o) == 1 and self.nodes[o[0][1]][0] == kind and len(self.outs(o[0][1])) == 1:       # join, join
                    new = [(a, o[0][1]) for a, _ in i]
                elif len(i) == 1 and self.nodes[i[0][0]][0] == kind and len(self.ins(i[0][0])) == 1:        # split, split
                    new = [(i[0][0], b) for _, b in o]
                else:
                    continue
                self.flows = [f for f in self.flows if g not in f] + new
                del self.nodes[g]
                again = True
                break
        return self


def tree_graph(tree):
    g = Graph()

    def build(t):
        if t[0] == 'act':
            n = g.add('task', t[1])
            return n, n
        if t[0] == 'tau':
            n = g.add('xor')                           # simplify() removes it
            return n, n
        if t[0] == 'seq':
            parts = [build(k) for k in t[1]]
            for (_, a), (b, _) in zip(parts, parts[1:]):
                g.flow(a, b)
            return parts[0][0], parts[-1][1]
        if t[0] == 'loop':
            join, split = g.add('xor'), g.add('xor')
            for (a, b), (x, y) in zip([build(k) for k in t[1]], [(join, split), (split, join)]):
                g.flow(x, a)
                g.flow(b, y)
            return join, split
        kind = 'and' if t[0] == 'and' else 'xor'
        split, join = g.add(kind), g.add(kind)
        for k in t[1]:
            a, b = build(k)
            g.flow(split, a)
            g.flow(b, join)
        return split, join

    s = g.add('start', START)
    a, b = build(tree)
    e = g.add('end', END)
    g.flow(s, a)
    g.flow(b, e)
    return g.simplify()


def map_graph(log):
    """The transition map as a BPMN model. log: traces with START and END."""
    d, _, _ = directly_follows(log)
    g, first, last = Graph(), {}, {}
    order = [START] + [a for a in alphabet(log) if a not in (START, END)] + [END]
    for a in order:
        n = g.add({START: 'start', END: 'end'}.get(a, 'task'), a)
        first[a] = last[a] = n
        if len([1 for x in d if x[1] == a]) > 1:
            first[a] = g.add('xor')
            g.flow(first[a], n)
        if len([1 for x in d if x[0] == a]) > 1:
            last[a] = g.add('xor')
            g.flow(n, last[a])
    for (a, b), _ in sorted(d.items(), key=lambda kv: (order.index(kv[0][0]), -kv[1], order.index(kv[0][1]))):
        g.flow(last[a], first[b])
    return g


def model_graph(m):
    """bpmn_lib.Model with human tasks and gateways -> Graph."""
    g = Graph()
    for n in m.nodes.values():
        g.nodes[n.id] = ({'user': 'task'}.get(n.kind, n.kind), {'start': START, 'end': END}.get(n.kind, n.name))
    g.flows = [(f['s'].id, f['t'].id) for f in m.seq]
    return g


# ---------------------------------------------------------------------------------------------
# Petri nets
# ---------------------------------------------------------------------------------------------
class Net:
    """One place for every sequence flow, one transition for every task. Gateways are silent transitions (label None).
    A marking is a sorted tuple of places."""

    def __init__(self, graph):
        self.trans = []
        place = {}
        for i, f in enumerate(graph.flows):
            place.setdefault(f, []).append('p%d' % (i + 1))
        for n, (kind, name) in graph.nodes.items():
            i = [p for f in dict.fromkeys(graph.ins(n)) for p in place[f]]
            o = [p for f in dict.fromkeys(graph.outs(n)) for p in place[f]]
            if kind == 'start':
                self.trans.append((START, ('source',), tuple(o)))
            elif kind == 'end':
                self.trans += [(END, (p,), ('sink',)) for p in i]
            elif kind == 'xor':
                self.trans += [(None, (a,), (b,)) for a in i for b in o]
            else:
                self.trans.append((None if kind == 'and' else name, tuple(i), tuple(o)))
        self.by_label, self.silent, self.visible = [collections.defaultdict(list) for _ in range(3)]
        for t in self.trans:                           # indexed by the first input place
            if t[0] is None:
                self.silent[t[1][0]].append(t)
            else:
                self.by_label[t[0]].append(t)
                self.visible[t[1][0]].append(t)
        self._closure, self._possible = {}, {}

    @staticmethod
    def enabled(marking, t):
        if len(t[1]) == 1:
            return t[1][0] in marking
        return all(p in marking for p in t[1])         # the input places of a transition are all different

    @staticmethod
    def fire(marking, t):
        if len(marking) == 1:                          # the usual case in a model without parallel parts
            return t[2] if len(t[2]) == 1 else tuple(sorted(t[2]))
        m = list(marking)
        for p in t[1]:
            m.remove(p)
        m += t[2]
        m.sort()
        return tuple(m)

    def closure(self, marking):
        """Markings that silent transitions can reach -> list of the transitions on the shortest path."""
        if marking not in self._closure:
            seen, todo = {marking: ()}, collections.deque([marking])
            while todo:
                m = todo.popleft()
                for p in dict.fromkeys(m):
                    for t in self.silent.get(p, ()):
                        if self.enabled(m, t):
                            x = self.fire(m, t)
                            if x not in seen:
                                if len(seen) > 20000:
                                    raise RuntimeError('too many markings')
                                seen[x] = seen[m] + (t,)
                                todo.append(x)
            self._closure[marking] = seen
        return self._closure[marking]

    def possible(self, marking):
        """Activities that the model allows as next one."""
        if marking not in self._possible:
            self._possible[marking] = {t[0] for m in self.closure(marking) for p in set(m) for t in self.visible.get(p, ())
                                       if self.enabled(m, t)}
        return self._possible[marking]


def token_replay(net, trace):
    """Course formula: fitness = 1/2 (1 - m/c) + 1/2 (1 - r/p). Returns fitness, p, c, m, r.
    A silent step that only moves one token through a XOR gateway is not counted."""
    marking, p, c, m = ('source',), 1, 0, 0
    for a in trace:
        best = None
        for t in net.by_label.get(a, []):
            for x, path in net.closure(marking).items():
                if net.enabled(x, t) and (best is None or len(path) < len(best[1])):
                    best = (x, path, t)
        if best:
            marking = best[0]
            for _, i, o in best[1]:
                if len(i) > 1 or len(o) > 1:
                    c += len(i)
                    p += len(o)
            t = best[2]
        elif net.by_label.get(a):
            t = net.by_label[a][0]
            lack = Counter(t[1]) - Counter(marking)
            m += sum(lack.values())
            marking = tuple(sorted(list(marking) + list(lack.elements())))
        else:                                          # an activity that the model does not know
            t = (a, ('?',), ('?',))
            m += 1
            marking = tuple(sorted(marking + ('?',)))
        c += len(t[1])
        p += len(t[2])
        marking = net.fire(marking, t)
    c += 1
    if 'sink' in marking:
        r = len(marking) - 1
    else:
        m += 1
        r = len(marking)
    assert p + m == c + r, (p, m, c, r)
    return 0.5 * (1 - m / c) + 0.5 * (1 - r / p), p, c, m, r


def align(net, trace):
    """Cheapest way to walk through the trace and the model together. Returns (number of deviations, moves).
    Move = (kind, activity, marking after it) with kind 'both', 'model' (skipped in reality) or 'log' (not foreseen).
    A skipped activity costs 1, an ignored event costs LOG_MOVE: what is in the log really happened, so it is ignored
    only when there is no other way. This is how the alignment names the skipped activities."""
    return _walk(net, trace, True) or _walk(net, trace, False)


def _walk(net, trace, perfect):
    start = (('source',), 0)
    best, prev = {start: (0, 0)}, {start: None}
    heap, tick = [((0, 0), 0, start)], itertools.count(1)
    while heap:
        c, _, st = heapq.heappop(heap)
        if c > best[st]:
            continue
        marking, i = st
        if marking == ('sink',) and i == len(trace):
            moves = []
            while prev[st]:
                st, move = prev[st]
                if move:
                    moves.append(move)
            return sum(x[0] != 'both' for x in moves), moves[::-1]
        nxt = []
        if i < len(trace) and not perfect:
            nxt.append(((LOG_MOVE, 0), (marking, i + 1), ('log', trace[i], marking)))
        for p in dict.fromkeys(marking):
            for t in net.silent.get(p, ()):
                if net.enabled(marking, t):
                    nxt.append(((0, 1), (net.fire(marking, t), i), None))
            for t in net.visible.get(p, ()):
                both = i < len(trace) and t[0] == trace[i]
                if (both or not perfect) and net.enabled(marking, t):
                    x = net.fire(marking, t)
                    if both:
                        nxt.append(((0, 0), (x, i + 1), ('both', t[0], x)))
                    if not perfect:
                        nxt.append(((1, 0), (x, i), ('model', t[0], x)))
        for dc, s2, move in nxt:
            c2 = (c[0] + dc[0], c[1] + dc[1])
            if s2 not in best or c2 < best[s2]:
                best[s2], prev[s2] = c2, (st, move)
                heapq.heappush(heap, (c2, next(tick), s2))
    if not perfect:
        raise RuntimeError('the model cannot reach its end')


def quality(graph, log):
    """The four quality dimensions of a BPMN graph on a log with START and END.

    fitness          token replay, average of all the instances
    precision        average over the events of |activities seen in this state| / |activities the model allows there|
    generalization   1 - average probability that the next visit of the state shows something new
                     pnew(w, n) = w(w+1) / (n(n-1)) if n >= w + 2, otherwise 1     (van der Aalst et al., 2012)
    simplicity       distinct activities of the log / (activities + gateways + sequence flows of the model)"""
    net = Net(graph)
    total = sum(log.values())
    res = {t: token_replay(net, t) for t in log}
    seen = collections.defaultdict(Counter)
    for t, n in log.items():
        state = ('source',)
        for kind, a, after in align(net, t)[1]:
            if kind == 'both':
                seen[state][a] += n
            if kind != 'log':
                state = after
    events = sum(sum(c.values()) for c in seen.values())
    prec = gen = 0.0
    for state, c in seen.items():
        w, n = len(c), sum(c.values())
        prec += n * w / float(len(net.possible(state)))
        gen += n * (w * (w + 1) / float(n * (n - 1)) if n >= w + 2 else 1.0)
    a, g, f = graph.size()
    acts = len([x for x in alphabet(log) if x not in (START, END)])
    return {'fitness': sum(res[t][0] * n for t, n in log.items()) / total,
            'fitting': sum(n for t, n in log.items() if res[t][3] == res[t][4] == 0), 'cases': total,
            'precision': prec / events, 'generalization': 1 - gen / events, 'simplicity': acts / float(a + g + f),
            'activities': a, 'gateways': g, 'flows': f, 'has_parallel': any(k == 'and' for k, _ in graph.nodes.values())}


# ---------------------------------------------------------------------------------------------
# Files
# ---------------------------------------------------------------------------------------------
def write_pnml(net, path, name):
    """Petri net for ProM."""
    places = sorted({p for _, i, o in net.trans for p in i + o}, key=lambda p: (p != 'source', p == 'sink', len(p), p))
    out = ['<?xml version="1.0" encoding="UTF-8"?>', '<pnml>',
           ' <net id="net1" type="http://www.pnml.org/version-2009/grammar/pnmlcoremodel">',
           '  <name><text>%s</text></name>' % escape(name), '  <page id="page1">']
    for p in places:
        mark = '<initialMarking><text>1</text></initialMarking>' if p == 'source' else ''
        out.append('   <place id="%s"><name><text>%s</text></name>%s</place>' % (p, p, mark))
    arcs = []
    for k, (lab, i, o) in enumerate(net.trans, 1):
        tool = '' if lab else '<toolspecific tool="ProM" version="6.4" activity="$invisible$" localNodeID="t%d"/>' % k
        out.append('   <transition id="t%d"><name><text>%s</text></name>%s</transition>' % (k, escape(lab or 'tau %d' % k), tool))
        arcs += [(p, 't%d' % k) for p in i] + [('t%d' % k, p) for p in o]
    for k, (a, b) in enumerate(arcs, 1):
        out.append('   <arc id="a%d" source="%s" target="%s"><inscription><text>1</text></inscription></arc>' % (k, a, b))
    out += ['  </page>', '  <finalmarkings><marking><place idref="sink"><text>1</text></place></marking></finalmarkings>', ' </net>', '</pnml>']
    with open(path, 'w', encoding='utf-8', newline='\n') as fh:
        fh.write('\n'.join(out) + '\n')
