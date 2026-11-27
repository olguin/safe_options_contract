#!/usr/bin/env python3
"""Build the standalone NVDA curriculum from reviewable Markdown/Python lesson sources."""
import json
from pathlib import Path
import textwrap

ROOT = Path(__file__).resolve().parents[1]
LESSONS = ROOT / 'course/lessons'
OUT = ROOT / 'notebooks/stock_options_course'

SETUP = '''from pathlib import Path
import os, sys, json
from datetime import date, datetime, timezone
ROOT = next(p for p in [Path.cwd(), *Path.cwd().parents] if (p / 'safe_options').is_dir())
sys.path.insert(0, str(ROOT))
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from IPython.display import display, Markdown, Image
from safe_options.course_data import load_course
from safe_options.course import (Leg, Position, intrinsic, expiration_pnl, bounds, chain_frame,
    choose, from_row, example_book, leg_table, comparison, payoff_plot, bsm, greeks,
    implied_vol, horizon_pnl, funding, size_position, assignment_ledger)
SYMBOL = 'NVDA'
DATA_MODE = os.getenv('COURSE_DATA_MODE', 'auto')  # auto | refresh | replay
FEE = 0.65       # assumed USD per contract per side, not your broker's quoted fee
SLIPPAGE = 0.02  # assumed adverse USD/share per option leg; edit and rerun
bundle = load_course(ROOT, SYMBOL, DATA_MODE)
chain = chain_frame(bundle)
SPOT = float(bundle['stock']['reference_price'])
AS_OF = date.fromisoformat(bundle['observation_date'])
book = example_book(bundle, fee=FEE, slippage=SLIPPAGE)
RUN_DIR = ROOT / 'reports/course' / '__SLUG__' / datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
RUN_DIR.mkdir(parents=True, exist_ok=True)
def show(fig, name):
    fig.tight_layout(rect=(0, .08, 1, .94 if fig._suptitle else 1))
    source_label = 'historical option trades' if bundle['basis'] == 'historical_trade_bars' else 'captured OPRA quotes'
    fig.text(.01, .012, f"{SYMBOL} | {source_label} | observed {AS_OF} | captured {bundle['captured_at'][:16]} UTC | educational study", fontsize=7)
    fig.savefig(RUN_DIR / (name + '.png'), dpi=150, bbox_inches='tight')
    fig.savefig(RUN_DIR / (name + '.svg'), bbox_inches='tight')
    display(Image(filename=str(RUN_DIR / (name + '.png'))))
    plt.close(fig)
def table(frame, name):
    display(frame)
    frame.to_csv(RUN_DIR / (name + '.csv'))
provenance = {k: bundle[k] for k in ['symbol', 'basis', 'captured_at', 'observation_date', 'load_status', 'bundle_sha256']}
provenance.update(stock_reference=SPOT, stock_price_basis=bundle['stock']['price_basis'],
                  fee_per_contract_per_side=FEE, option_slippage_per_share=SLIPPAGE)
(RUN_DIR / 'provenance.json').write_text(json.dumps(provenance, indent=2))
display(pd.Series(provenance, name='Source and assumptions').to_frame())
print('Observation age in calendar days:', (datetime.now(timezone.utc).date() - AS_OF).days)
print('Cached data is a dated observation, never a perpetually live quote.')
if bundle['basis'] == 'historical_trade_bars':
    print('Historical option transaction closes: NOT simultaneous bid/ask quotes. Entry fills below are assumptions.')
'''


def build():
    OUT.mkdir(parents=True, exist_ok=True)
    index = []
    for source in sorted(LESSONS.glob('*.md')):
        raw = source.read_text()
        title = raw.splitlines()[0].removeprefix('# ')
        cells = []
        def md(s):
            cells.append({'cell_type': 'markdown', 'metadata': {}, 'source': s.strip() + '\n'})
        def code(s, tags=None):
            cells.append({'cell_type': 'code', 'metadata': {'tags': tags or []}, 'source': textwrap.dedent(s).strip() + '\n', 'outputs': [], 'execution_count': None})
        # Explicit markers ensure ordinary fenced examples in prose stay Markdown.
        parts = raw.split('<!-- code -->')
        intro, *rest = parts
        intro, first_section = intro.split('\n## ', 1)
        md(intro + '\n\n[Course guide and setup](../../course/README.md) · '
           '[Glossary](../../course/GLOSSARY.md) · [Sources](../../course/SOURCES.md)\n\n'
           'Run cells from top to bottom. Each notebook starts independently. **Predict the answer before running each exercise.** '
           'Use the worked solution only after writing your own explanation.')
        md('## Load the observed NVDA dataset\n\nThe cell below loads credentials privately, fetches actual observations when needed, and displays provenance. '
           '`auto` shares a capture across lessons for six hours; `refresh` requires a new successful request; `replay` reads the saved capture offline. '
           'An older cache is explicitly labeled if a refresh fails. No synthetic/indicative fallback is permitted. '
           'With no usable data the cell stops with setup instructions. Do not skip that error. '
           'The helper functions calculate common arithmetic; the lesson cells below expose the formulas you are learning. '
           'Tables and figures are also saved in a timestamped report directory.')
        code(SETUP.replace('__SLUG__', source.stem), ['setup'])
        md('## ' + first_section)
        for chunk in rest:
            python, markdown = chunk.split('<!-- /code -->', 1)
            if cells[-1]['cell_type'] != 'markdown':
                raise ValueError(f'{source}: code cell lacks a preceding explanation')
            code(python)
            if markdown.strip():
                md(markdown)
        md('## Before moving on\n\nRecord your answer, the observation date, and one assumption that could change your conclusion. '
           'A completed calculation is not evidence that a strategy has an investment edge. '
           'Use the next lesson link in the [course syllabus](../../course/README.md).')
        for i, cell in enumerate(cells):
            cell['id'] = f'cell-{i:03}'
        nb = {'cells': cells, 'metadata': {'kernelspec': {'display_name': 'Python 3', 'language': 'python', 'name': 'python3'},
              'language_info': {'name': 'python'}, 'course': {'symbol': 'NVDA', 'real_data_required': True, 'source': str(source.relative_to(ROOT))}},
              'nbformat': 4, 'nbformat_minor': 5}
        (OUT / (source.stem + '.ipynb')).write_text(json.dumps(nb, indent=1) + '\n')
        index.append((source.stem, title, len(cells)))
    print(f'Built {len(index)} notebooks, {sum(n for _, _, n in index)} cells')

if __name__ == '__main__':
    build()
