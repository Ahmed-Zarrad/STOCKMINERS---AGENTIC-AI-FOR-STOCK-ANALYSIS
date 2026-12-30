# -*- coding: utf-8 -*-
"""Writes every BPMN file of the project after checking structure and layout."""
import importlib
import os
import sys

from lxml import etree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from check_layout import check_model  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FOLDER = '2. BPMN models'


def write(name, model, qbp=None):
    problems, crossings = check_model(model)
    path = os.path.join(ROOT, name)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8', newline='\n') as fh:
        fh.write(model.xml(qbp))
    etree.parse(path)   # must be well formed
    tasks = [n for n in model.nodes.values() if n.category == 'task']
    human = [n for n in tasks if n.kind == 'user']
    print('%-66s %2d tasks (%2d human)  crossings %d  %s' % (name, len(tasks), len(human), len(crossings), problems or 'OK'))
    return bool(problems)


def main():
    bad = 0
    for modname, attr, sub in (('models_asis', 'ASIS_MODELS', 'AS-IS'), ('models_tobe', 'TOBE_MODELS', 'TO-BE')):
        try:
            mod = importlib.import_module(modname)
        except ModuleNotFoundError:
            continue
        for name, handoff, service in getattr(mod, attr):
            for level, build in (('handoff', handoff), ('service', service)):
                if build:
                    bad += write('%s/%s/%s (%s).bpmn' % (FOLDER, sub, name, level), build())
    try:
        import collapsed as c
    except ModuleNotFoundError:
        return bad
    for name, variant, sim in c.FILES:
        m = c.collapsed(variant)
        bad += write(name, m, c.simulation_block(m, variant, sim) if sim else None)
    return bad


if __name__ == '__main__':
    sys.exit(1 if main() else 0)
