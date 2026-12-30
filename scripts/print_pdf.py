# -*- coding: utf-8 -*-
"""Prints '6. STOCKMINERS - Report.html' to PDF with headless Chrome (internet needed for the fonts)."""
import os
import subprocess
import tempfile
import time
from urllib.request import pathname2url

from render_bpmn import CHROME

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
HTML = os.path.join(ROOT, '6. STOCKMINERS - Report.html')
PDF = os.path.join(ROOT, '6. STOCKMINERS - Report.pdf')


def clean_bookmarks():
    """Chrome writes the title of a heading twice in the bookmarks when the heading starts a page."""
    try:
        import fitz                                   # PyMuPDF, optional: without it the PDF is the same, only the bookmarks are not cleaned
    except ImportError:
        return
    with open(PDF, 'rb') as fh:
        doc = fitz.open(stream=fh.read(), filetype='pdf')
    toc = []
    for level, title, page in doc.get_toc():
        half = len(title) // 2
        toc.append([level, title[:half] if title[:half] == title[half:] else title, page])
    doc.set_toc(toc)
    doc.save(PDF, garbage=1, deflate=True)


def main():
    before = os.path.getmtime(PDF) if os.path.exists(PDF) else 0
    work = tempfile.TemporaryDirectory(prefix='tmp_print_', dir=HERE, ignore_cleanup_errors=True)
    run = subprocess.run([CHROME, '--headless=new', '--disable-gpu', '--no-first-run', '--no-pdf-header-footer', '--generate-pdf-document-outline',
                          '--user-data-dir=' + os.path.join(work.name, 'profile'), '--virtual-time-budget=30000',
                          '--print-to-pdf=' + PDF, 'file:' + pathname2url(HTML)], capture_output=True, text=True, timeout=240)
    time.sleep(1)
    work.cleanup()
    if not os.path.exists(PDF) or os.path.getmtime(PDF) <= before:
        raise SystemExit('the PDF was not written (is it open in another program?)\n' + run.stderr[-800:])
    clean_bookmarks()
    print('wrote', os.path.basename(PDF), os.path.getsize(PDF) // 1024, 'KB')


if __name__ == '__main__':
    main()
