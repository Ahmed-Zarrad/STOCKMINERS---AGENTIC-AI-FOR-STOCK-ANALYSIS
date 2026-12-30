# -*- coding: utf-8 -*-
"""Builds the whole StockMiners project from usecases.py, in the right order (about one minute).

  python build_all.py              everything
  python build_all.py report       only the report (HTML and PDF)
  python build_all.py --from mine  from one step to the end

It needs Python 3 with lxml, Google Chrome for the pictures and the PDF, and internet (bpmn-js and the fonts).
PyMuPDF and Pillow are optional. Close the PDF of the report before you start.
"""
import glob
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
FIGURES = os.path.join(ROOT, 'figures')


def python(*args):
    subprocess.run([sys.executable] + list(args), cwd=HERE, check=True)


def pictures():
    """SVG pictures of the BPMN models. The heatmaps exist only as pictures, so their .bpmn files are deleted at the end."""
    heat = glob.glob(os.path.join(glob.escape(FIGURES), '4.? Heatmap_*.bpmn'))
    models = glob.glob(os.path.join(glob.escape(ROOT), '2. BPMN models', '*', '*.bpmn'))
    for start in ('4.1 ', '4.3 ', '4.4a', '4.4b', '5.3 ', '5.6 ', '5.7 '):
        models += glob.glob(os.path.join(glob.escape(ROOT), start + '*.bpmn'))
    python('render_bpmn.py', FIGURES, *sorted(models), *sorted(heat))
    for f in heat:
        os.remove(f)


STEPS = [
    ('models', 'BPMN models of 2, 4 and 5.7, checked before they are written', lambda: python('build_models.py')),
    ('simulate', 'simulation of the four scenarios and what-if questions', lambda: python('run_simulations.py')),
    ('logs', 'normative log and log with the new cases', lambda: python('make_logs.py')),
    ('mine', 'transition maps, mined models, quality, conformance', lambda: python('mine.py')),
    ('heatmaps', 'heatmaps of the collapsed workflows', lambda: python('heatmaps.py')),
    ('pictures', 'pictures of the BPMN models', pictures),
    ('diagrams', 'landscapes, use cases, mockups, data models', lambda: python('diagrams.py')),
    ('report', 'report, HTML and PDF', lambda: (python('build_report.py'), python('print_pdf.py'))),
]


def main(args):
    names = [s[0] for s in STEPS]
    if args[:1] == ['--from'] and len(args) == 2 and args[1] in names:
        todo = STEPS[names.index(args[1]):]
    elif all(a in names for a in args):
        todo = [s for s in STEPS if not args or s[0] in args]
    else:
        raise SystemExit(__doc__ + '\nSteps: ' + ', '.join(names))
    for name, what, run in todo:
        t = time.time()
        print('\n=== %s: %s' % (name, what), flush=True)
        run()
        print('=== %s done in %.0f s' % (name, time.time() - t), flush=True)


if __name__ == '__main__':
    main(sys.argv[1:])
