# -*- coding: utf-8 -*-
"""Checks of mining.py on logs whose answer is known. Run: python test_mining.py   (about 20 seconds)

examples()      textbook logs with a known process tree, the token replay of the lecture, precision by hand
random_trees()  400 random logs: the Inductive Miner guarantees that every trace of the log fits its model
random_maps()   200 random logs: the map-based model must have fitness 1 and precision 1
The parts do not depend on each other and run in parallel.
"""
import collections
import concurrent.futures as cf
import os
import random

from mining import (END, START, TAU, Net, align, directly_follows, inductive, map_graph, quality, reduce_tree, token_replay,
                    tree_graph, tree_text)

C = collections.Counter
a, b, c, d, e, f = [('act', x) for x in 'abcdef']


def L(**kw):
    return C({tuple(k): n for k, n in kw.items()})


def wrap(log):
    return C({(START,) + t + (END,): n for t, n in log.items()})


def canon(t):
    if t[0] in ('act', 'tau'):
        return t
    kids = [canon(k) for k in t[1]]
    return (t[0], sorted(kids, key=repr) if t[0] in ('xor', 'and') else kids)


def same(log, tree, noise=0.0):
    got = reduce_tree(inductive(log, noise))
    assert repr(canon(got)) == repr(canon(tree)), '%s  instead of  %s' % (tree_text(got), tree_text(tree))


def examples():
    # van der Aalst, Process Mining: Data Science in Action, chapter 7
    same(L(abcd=3, acbd=2, aed=1), ('seq', [a, ('xor', [('and', [b, c]), e]), d]))
    same(L(abcd=3, acbd=4, abcefbcd=2, abcefcbd=1, acbefbcd=2, acbefbcefcbd=1),
         ('seq', [a, ('loop', [('and', [b, c]), ('seq', [e, f])]), d]))
    same(L(a=2, aa=1, aaa=1), ('loop', [a, TAU]))
    same(C({(): 2, ('a',): 3}), ('xor', [TAU, a]))
    same(L(abd=1, acd=1), ('seq', [a, ('xor', [b, c]), d]))
    same(L(ab=1, ba=1), ('and', [a, b]))
    same(L(abc=1, ac=1), ('seq', [a, ('xor', [TAU, b]), c]))
    same(L(abcd=3, abbcd=1), ('seq', [a, ('loop', [b, TAU]), c, d]))
    # strict sequence cut: b and c are skipped together, so they are one optional block
    same(L(abcd=2, ad=1), ('seq', [a, ('xor', [TAU, ('seq', [b, c])]), d]))
    # noise filter: it is used only when the complete map has no cut. In the odd trace d comes too early
    odd = L(abcd=30, adbc=1)
    assert 'and' in repr(inductive(odd))
    same(odd, ('seq', [a, b, c, d]), noise=0.2)
    assert directly_follows(L(ab=2))[0] == {('a', 'b'): 2}

    # token replay: the example of the lecture, <A, C> on A -> B -> C  (3 and 3 tokens in the lecture, here plus one for
    # START and one for END)
    net = Net(tree_graph(('seq', [('act', 'A'), ('act', 'B'), ('act', 'C')])))
    fit, p, cons, m, r = token_replay(net, (START, 'A', 'C', END))
    assert (p, cons, m, r) == (5, 5, 1, 1) and abs(fit - 0.8) < 1e-9
    assert token_replay(net, (START, 'A', 'B', 'C', END))[0] == 1
    cost, moves = align(net, (START, 'A', 'C', END))
    assert cost == 1 and [x[1] for x in moves if x[0] == 'model'] == ['B']
    cost, moves = align(net, (START, 'A', 'B', 'B', 'C', END))
    assert cost == 1 and [x[1] for x in moves if x[0] == 'log'] == ['B']

    # X, Y and Z were skipped before B: the alignment must name them, not ignore B
    net = Net(tree_graph(('xor', [TAU, ('seq', [('act', x) for x in 'XYZB'])])))
    cost, moves = align(net, (START, 'B', END))
    assert cost == 3 and [x[1] for x in moves if x[0] == 'model'] == ['X', 'Y', 'Z']

    # precision of a flower model: after every activity everything is possible, the log shows one thing only
    q = quality(tree_graph(('loop', [('xor', [a, b, c]), TAU])), wrap(L(abc=10)))
    assert q['fitness'] == 1 and abs(q['precision'] - (1 + 1 / 3 + 3 * 1 / 4) / 5) < 1e-9
    # generalization: each of the 5 states is seen 10 times with one result: pnew = 1 * 2 / (10 * 9)
    assert abs(q['generalization'] - (1 - 2 / 90)) < 1e-9
    return 'examples: ok'


def random_trees(seed, n=100):
    rng, parallel = random.Random(seed), 0
    for _ in range(n):
        acts = 'abcdef'[:rng.randint(1, 6)]
        log = C(tuple(rng.choice(acts) for _ in range(rng.randint(0, 7))) for _ in range(rng.randint(1, 9)))
        raw = inductive(log)
        inductive(log, 0.2)                            # must not crash
        for tree in {repr(t): t for t in (raw, reduce_tree(raw))}.values():
            g = tree_graph(tree)
            net = Net(g)
            for t in wrap(log):
                assert token_replay(net, t)[0] == 1 and align(net, t)[0] == 0, (dict(log), tree_text(tree), t)
        q = quality(g, wrap(log))
        assert 0 < q['precision'] <= 1 and 0 <= q['generalization'] <= 1 and q['fitness'] == 1
        parallel += q['has_parallel']
    return 'random logs, seed %d: %d ok (%d models with a parallel part)' % (seed, n, parallel)


def random_maps(seed, n=200):
    rng = random.Random(seed)
    for _ in range(n):
        acts = 'abcdefgh'[:rng.randint(1, 8)]
        log = wrap(C(tuple(rng.choice(acts) for _ in range(rng.randint(0, 9))) for _ in range(rng.randint(1, 9))))
        q = quality(map_graph(log), log)
        assert q['fitness'] == 1 and abs(q['precision'] - 1) < 1e-9
    return 'random maps, seed %d: %d ok' % (seed, n)


if __name__ == '__main__':
    with cf.ProcessPoolExecutor(max_workers=max(1, min(4, (os.cpu_count() or 2) // 2))) as pool:
        jobs = [pool.submit(examples), pool.submit(random_maps, 9)] + [pool.submit(random_trees, s) for s in (1, 2, 3, 4)]
        for j in jobs:
            print(j.result())
    print('all checks passed')
