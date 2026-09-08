#!/usr/bin/env python3
"""Validate and execute every notebook in demo mode with a real Jupyter kernel."""
import os
from pathlib import Path
import nbformat
from nbclient import NotebookClient

ROOT = Path(__file__).resolve().parents[1]
os.environ['OPTIONS_MODE'] = 'demo'
os.environ['MPLCONFIGDIR'] = str(ROOT / 'reports/matplotlib-cache')
os.environ['JUPYTER_RUNTIME_DIR'] = str(ROOT / 'reports/jupyter-runtime')
os.environ['IPYTHONDIR'] = str(ROOT / 'reports/ipython')
out = ROOT / 'reports/executed_notebooks'
out.mkdir(parents=True, exist_ok=True)
for path in sorted((ROOT / 'notebooks').glob('*.ipynb')):
    nb = nbformat.read(path, as_version=4)
    nbformat.validate(nb)
    for i, cell in enumerate(nb.cells):
        if cell.cell_type == 'code':
            assert i and nb.cells[i-1].cell_type == 'markdown', f'Missing explanation: {path}:{i}'
    NotebookClient(nb, timeout=180, kernel_name='python3', resources={'metadata': {'path': str(ROOT / 'notebooks')}}).execute()
    nbformat.write(nb, out / path.name)
    print('PASS', path.name, flush=True)
