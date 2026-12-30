# -*- coding: utf-8 -*-
"""Heatmaps of the collapsed workflows, by number of executions and by duration (expected values of results/simulation.json).

The colour uses a logarithmic scale, because the daily tasks happen thousands of times and the others a few times.
Every task shows its number for one classifier (6,000 raw sessions). The files go to figures/, they are only pictures.
"""
import json
import math
import os

from collapsed import collapsed
from usecases import task_of

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAMP = ['#FFFFFF', '#FFF0D6', '#FFD79A', '#FDBA6A', '#F99B50', '#F0803C']      # white to orange


def number(v):
    return '{:,.0f}'.format(v) if v >= 20 else '%.1f' % v if v >= 0.95 else '%.2f' % v


def colour(v, top):
    k = math.log(1 + v) / math.log(1 + top) * (len(RAMP) - 1)
    i = min(int(k), len(RAMP) - 2)
    a, b = [[int(c[j:j + 2], 16) for j in (1, 3, 5)] for c in RAMP[i:i + 2]]
    return '#%02X%02X%02X' % tuple(round(x + (y - x) * (k - i)) for x, y in zip(a, b))


def main():
    with open(os.path.join(ROOT, 'results', 'simulation.json'), encoding='utf-8') as fh:
        res = json.load(fh)['scenarios']
    for variant in ('AS-IS', 'TO-BE'):
        for key, title, unit in (('visits', 'count', 'x'), ('cost_by_task', 'duration', 's')):
            m, values = collapsed(variant), res[variant]['exact'][key]
            top = max(max(res[v]['exact'][key].values()) for v in ('AS-IS', 'TO-BE'))
            for n in m.nodes.values():
                if n.kind in ('user', 'service'):
                    v = values[task_of(n.name)]
                    n.fill, n.stroke = colour(v, top), '#14213D'
                    n.name = '%s [%s%s]' % (task_of(n.name), number(v), unit)
            with open(os.path.join(ROOT, 'figures', '4.%d Heatmap_%s_%s.bpmn' % (2 if variant == 'AS-IS' else 4, variant, title)), 'w',
                      encoding='utf-8', newline='\n') as fh:
                fh.write(m.xml())


if __name__ == '__main__':
    main()
