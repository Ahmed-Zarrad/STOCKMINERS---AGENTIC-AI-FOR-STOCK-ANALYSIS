# -*- coding: utf-8 -*-
"""Renders BPMN files to SVG with bpmn-js (the bpmn.io engine) in headless Chrome.

Usage: python render_bpmn.py <out_dir> <file.bpmn> [<file.bpmn> ...]
Writes <out_dir>/<file name>.svg for each model and prints bpmn-js import warnings.
"""
import html
import json
import os
import re
import subprocess
import sys
import tempfile
import time

CHROME = r'C:\Program Files\Google\Chrome\Application\chrome.exe'
VIEWER = 'https://unpkg.com/bpmn-js@17.11.1/dist/bpmn-viewer.production.min.js'


def render(files, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    blocks = []
    for i, f in enumerate(files):
        with open(f, encoding='utf-8') as fh:
            xml = fh.read()
        blocks.append('<script type="text/plain" id="x%d">%s</script>' % (i, xml))
    page = """<!doctype html><html><head><meta charset="utf-8"><script src="%s"></script></head><body>%s
<script>
(async () => {
  const out = [];
  for (let i = 0; i < %d; i++) {
    const div = document.createElement('div');
    div.style.width = '5000px'; div.style.height = '3000px';
    document.body.appendChild(div);
    const viewer = new BpmnJS({ container: div, textRenderer: { externalStyle: { fontSize: 10.5 } } });
    try {
      const res = await viewer.importXML(document.getElementById('x' + i).textContent);
      const { svg } = await viewer.saveSVG();
      out.push({ i: i, svg: svg, warnings: res.warnings.map(w => w.message) });
    } catch (e) { out.push({ i: i, error: String(e) }); }
    viewer.destroy(); div.remove();
  }
  const ta = document.createElement('textarea'); ta.id = 'result'; ta.textContent = JSON.stringify(out);
  document.body.appendChild(ta);
})();
</script></body></html>""" % (VIEWER, '\n'.join(blocks), len(files))
    work = tempfile.TemporaryDirectory(prefix='tmp_render_', dir=os.path.dirname(os.path.abspath(__file__)), ignore_cleanup_errors=True)
    tmp = work.name                                    # deleted at the end, Chrome profile included
    page_path = os.path.join(tmp, 'render.html')
    with open(page_path, 'w', encoding='utf-8') as fh:
        fh.write(page)
    url = 'file:///' + page_path.replace('\\', '/')
    dom = subprocess.run([CHROME, '--headless=new', '--disable-gpu', '--no-first-run',
                          '--user-data-dir=' + os.path.join(tmp, 'profile'), '--virtual-time-budget=60000',
                          '--dump-dom', url], capture_output=True, text=True, encoding='utf-8', timeout=240).stdout
    time.sleep(1)
    work.cleanup()
    m = re.search(r'<textarea id="result">(.*?)</textarea>', dom, re.S)
    if not m:
        raise SystemExit('render failed: no result in DOM')
    results = json.loads(html.unescape(m.group(1)))
    for r in results:
        name = os.path.splitext(os.path.basename(files[r['i']]))[0]
        if 'error' in r:
            print('ERROR', name, r['error'])
            continue
        path = os.path.join(out_dir, name + '.svg')
        with open(path, 'w', encoding='utf-8') as fh:
            fh.write(r['svg'])
        print('%-45s svg %6d bytes  warnings: %s' % (name, len(r['svg']), r['warnings'] or 'none'))


if __name__ == '__main__':
    render(sys.argv[2:], sys.argv[1])
