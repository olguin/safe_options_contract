#!/usr/bin/env python3
"""Deterministically generate notebooks; every code cell has a preceding explanation."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

RUN_GUIDE = '''
## Project goal and how to run this notebook

**Project goal:** research fully funded, unleveraged stock/ETF options strategies and produce an auditable recommendation or an explicit `DO_NOT_INVEST` decision. The system is research-only: it does not submit orders, borrow on margin, sell naked options, or promise profit. Capital is configurable and the default portfolio loss budget is 20% of that allocation.

From a terminal, run:

```bash
cd /Users/juanpablo/jp/projects/safe_options_contract
uv sync --extra notebooks --extra brokers
.venv/bin/jupyter lab notebooks
```

Then run this notebook from top to bottom. It defaults to synthetic demo data. To use live provider data, launch Jupyter with `OPTIONS_MODE=live`, `OPTIONS_CAPITAL` and `OPTIONS_PROVIDER` set; credentials are read from `.env` and are never displayed. The live workflow can return `DO_NOT_INVEST` because the market is closed, data is stale/delayed/indicative, subscriptions are unavailable, events are unreviewed, or no position fits the funding and loss limits. Read the full operational handoff in [`docs/STATUS_HANDOFF.md`](../docs/STATUS_HANDOFF.md).

For the automated scanner, from the same project directory run:

```bash
python3 scripts/options.py scan --capital 100000 --max-portfolio-loss 0.20 --provider alpaca --option-feed indicative --symbols SPY IWM
```

Use `--provider ibkr` for the read-only IBKR adapter or `--provider massive` for Massive plus Alpaca underlying data. The scanner writes a Markdown decision, CSV candidate table, JSON details, and archives the snapshot/paper report. It never sends an order. The required `--capital` is the total new cash allocation; `--max-portfolio-loss 0.20` means a $20,000 modeled expiration-loss budget on $100,000. Review the generated report and broker data manually before any action.
'''

SETUP = '''from pathlib import Path
import os, sys, json
from dataclasses import asdict, replace
from datetime import datetime, timezone
ROOT = Path.cwd() if (Path.cwd() / 'safe_options').is_dir() else Path.cwd().parent
sys.path.insert(0, str(ROOT))
import pandas as pd
import matplotlib.pyplot as plt
from IPython.display import display, Markdown
from safe_options.engine import Policy, analyze, generate_candidates, payoff, distribution_metrics
from safe_options.data import load_env, demo_snapshot, collect, audit, tiingo_history
from safe_options.reporting import export_report
from safe_options import charts
CHART_DIR = ROOT / 'reports/charts' / '__NOTEBOOK_KEY__' / datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
def show_chart(fig, name):
    if fig is not None:
        charts.save_chart(fig, CHART_DIR, name)
        display(fig)
        plt.close(fig)
        print('Standalone PNG/SVG:', CHART_DIR / name)
load_env(ROOT / '.env')
# Edit these parameters or set environment variables before starting Jupyter.
MODE = os.getenv('OPTIONS_MODE', 'demo')  # 'demo' or 'live'
CAPITAL = float(os.getenv('OPTIONS_CAPITAL', '100000'))  # illustrative USD allocation
MAX_PORTFOLIO_LOSS = float(os.getenv('OPTIONS_MAX_LOSS', '0.20'))
PROVIDER = os.getenv('OPTIONS_PROVIDER', 'massive')
SYMBOLS = os.getenv('OPTIONS_SYMBOLS', 'SPY,IWM').split(',')
policy = Policy(capital=CAPITAL, max_portfolio_loss=MAX_PORTFOLIO_LOSS)
if MODE not in ('demo', 'live'):
    raise ValueError('MODE must be demo or live')
display(pd.Series(asdict(policy), name='parameter'))
'''

SNAPSHOT = '''universe = json.loads((ROOT / 'config/universe.json').read_text())
snapshot = (collect(SYMBOLS, policy, universe, provider=PROVIDER)
            if MODE == 'live' else demo_snapshot())
print('Data mode:', snapshot['mode'], '| as of:', snapshot['as_of'])
print('Collection issues:', snapshot.get('errors', []))
'''

CHART_STEPS = {
    '00_data_access_and_quality': [
        ('Visualize whether the data can support a decision',
         'The left panel counts feed/timestamp coverage; the right shows the freshest and oldest quote ages against your maximum-age limit. A logarithmic-like axis keeps both seconds and days visible. A green feed label alone is not approval: stale real-time quotes still fail. The chart shows the data mode and capture time.',
         "show_chart(charts.quote_quality(snapshot,policy,datetime.now(timezone.utc)), '00_quote_quality')")],
    '01_portfolio_and_constraints': [
        ('See which positions fit your capital and risk limits',
         'Compare the funding and worst expiration loss of one representative lot per strategy. Dashed lines show the standalone funding and loss ceilings for your allocation. A bar crossing a ceiling cannot fit even one lot. Bars in different rows are alternatives and must not be added together.',
         "show_chart(charts.budget_chart(candidates,policy), '01_funding_and_loss_budgets')")],
    '02_underlying_and_option_screen': [
        ('Map the expiration and strike search space',
         'The x-axis shows days to expiration; the y-axis shows strike relative to the snapshot underlying price. Triangles distinguish puts and calls, and larger points indicate more open interest. The shaded band is the configured DTE range. This chart maps raw coverage, including records that may later fail quality gates.',
         "show_chart(charts.chain_scope(snapshot,policy,datetime.now(timezone.utc)), '02_chain_scope')"),
        ('Find liquid areas of the chain',
         'The lower-right region contains narrower spreads and larger open interest. Threshold lines show your configured cutoffs. Open interest is not displayed size, and this view does not override feed freshness or event exclusions. Delayed or indicative data remains labeled as such.',
         "show_chart(charts.liquidity_chart(snapshot,policy), '02_liquidity')")],
    '03_strategy_comparison': [
        ('Explain each position and its profitable price interval',
         'Each chart shows one complete position: green shading marks positive expiration P/L and red marks losses. Vertical markers identify the input spot and every option strike. A black point marks breakeven. The box gives funding, maximum loss/profit and costs. By default, show up to eight representative symbol/strategy combinations; choose exact IDs from the comparison table to inspect other positions. These illustrations are not ranked trade recommendations.',
         "CHART_CANDIDATE_IDS = []  # Paste one or more candidate IDs here to inspect exact positions.\nposition_examples = ([c for c in candidates if c['id'] in CHART_CANDIDATE_IDS] if CHART_CANDIDATE_IDS else charts.representatives(candidates)[:8])\nif not position_examples:\n    print('No eligible position to explain. Inspect the rejection table.')\nfor index,c in enumerate(position_examples):\n    print('Position ID:',c['id'])\n    show_chart(charts.position_payoff(c,context=f\"{snapshot['mode'].upper()} input; unselected research illustration\"), f'03_position_{index:02}_{c[\"strategy\"]}')"),
        ('Expose the asymmetry behind modeled win probability',
         'The histogram shows expiration P/L under the stated lognormal drift and volatility assumptions. Each bin represents a share of 401 model scenarios, not historical outcomes. Compare the mean and modeled tail loss with the contractual maximum loss: frequent small profits can coexist with a much larger possible loss. Change the position index to inspect another structure.',
         "DISTRIBUTION_POSITION_INDEX = 0\nif position_examples:\n    c=position_examples[DISTRIBUTION_POSITION_INDEX]\n    show_chart(charts.outcome_distribution(c,policy), '03_model_outcome_distribution')"),
        ('Relate price intervals to the time remaining',
         'The bands show central 50% and 90% terminal-price intervals at each time horizon under your lognormal assumptions. Compare their width with option strikes and the expiration breakeven. These are pointwise model intervals, not bounds within which an entire price path will stay, and not empirically validated forecasts. The expiration breakeven line does not describe early-exit P/L.',
         "if position_examples:\n    show_chart(charts.price_intervals(position_examples[DISTRIBUTION_POSITION_INDEX],policy), '03_price_intervals')")],
    '04_stress_and_portfolio_risk': [
        ('Compare losses across price shocks',
         'Rows show one representative lot of each position and columns show underlying moves by expiration. Each number is P/L divided by your total allocated capital. The complete-failure column makes unprotected stock downside visible; the flat left side of a collar/protective put reveals its protective floor. Colors share one scale across positions.',
         "show_chart(charts.stress_heatmap(candidates,policy.capital), '04_expiration_stress_matrix')"),
        ('Find where model assumptions change the decision',
         'Each cell changes the annual drift and volatility assumptions and recomputes model expected excess return above the cash benchmark, per holding period. A star means the modeled edge clears your configured threshold; funding, events and data gates still apply. By default inspect the first representative position; change the index to compare another.',
         "SENSITIVITY_POSITION_INDEX = 0\nsensitivity_positions=charts.representatives(candidates)\nif sensitivity_positions:\n    show_chart(charts.assumption_heatmap(sensitivity_positions[SENSITIVITY_POSITION_INDEX],policy), '04_assumption_sensitivity')"),
        ('Check the actual proposed allocation',
         'The first panel splits capital into committed and uncommitted cash. The second splits the loss budget into selected expiration risk and unused capacity. In demo mode or a rejected live scan, both selected amounts are zero. Unused capacity is not a reason to force a trade.',
         "show_chart(charts.decision_chart(report), '04_portfolio_budget_use')")],
    '05_historical_validation': [
        ('Pinpoint historical trends, drawdowns and volatility changes',
         'The top panel overlays adjusted close with trailing 20- and 50-session moving averages; the middle measures decline from the prior peak within this sample; the bottom shows trailing 20-session realized volatility annualized with 252 sessions. Together they show direction, loss episodes and changes in variability. These use real Tiingo observations, never synthetic price paths, and do not establish that a trend will continue. For a custom saved history file, set the correct HISTORY_SYMBOL below.',
         "HISTORY_SYMBOL = SYMBOLS[0] if MODE == 'live' else 'SPY'  # Must match the downloaded history file.\nshow_chart(charts.trend_dashboard(history,HISTORY_SYMBOL), '05_historical_trend_risk')"),
        ('Compare settled paper outcomes without inventing an equity curve',
         'If complete non-overlapping paper cohorts exist, plot strategy, cash benchmark and matched-allocation stock returns side by side. Each bar uses that cohort’s starting capital; the chart is not compounded or a mark-to-market drawdown series. With no settled observations, report insufficient data instead of drawing a performance chart.',
         "show_chart(charts.paper_results_chart(evaluation), '05_paper_cohort_comparison')")],
    '06_daily_research_report': [
        ('Visualize the decision and the positions it actually proposes',
         'The capital/risk dashboard shows the selected allocation, including zero exposure for DO_NOT_INVEST. A payoff chart follows for each selected position, scaled by the proposed number of lots. These charts use exactly the report’s contracts and costs. If nothing is selected, use notebook 03 for explicitly illustrative candidate charts.',
         "show_chart(charts.decision_chart(report), '06_daily_allocation')\nby_id={c['id']:c for c in report['candidates']}\nfor index,position in enumerate(report['portfolio']['selected']):\n    c=by_id[position['candidate_id']]\n    show_chart(charts.position_payoff(c,lots=position['lots'],context='Conditional candidate for manual review'),f'06_selected_position_{index:02}')\nif not report['portfolio']['selected']:\n    print('No selected positions. Reasons:',report['reasons'])")]
}


def write(name, title, intro, steps, conclusion):
    cells = []
    def md(text):
        cells.append({'cell_type': 'markdown', 'metadata': {}, 'source': text.splitlines(keepends=True)})
    def code(text):
        cells.append({'cell_type': 'code', 'metadata': {}, 'execution_count': None, 'outputs': [], 'source': text.splitlines(keepends=True)})
    md('# ' + title + '\n\n' + intro + '\n\nRun top to bottom. Demo mode is reproducible and uses a fictional $100 ETF. Set `OPTIONS_MODE=live` to retrieve online data; missing permissions produce reasons, never fabricated quotes. No notebook submits orders.\n\n' + RUN_GUIDE)
    md('## Step 1 — Define the allocation and assumptions\n\nCapital is an input, not an account balance read from a broker. The default loss budget is 20% of this new allocation. It excludes your other holdings. Rates, volatility and expected return are explicit scenario assumptions. Percentages are decimals: `0.20` means 20%. The CLI requires capital; the notebook uses $100,000 only as an editable illustration.')
    code(SETUP.replace('__NOTEBOOK_KEY__', name))
    for i, (heading, explanation, source) in enumerate(steps + CHART_STEPS.get(name, []), 2):
        md(f'## Step {i} — {heading}\n\n{explanation}')
        code(source)
    md('## Interpret the result\n\n' + conclusion + '\n\nSee [method and parameter reference](../README.md) and [primary sources](../docs/methodology.md). Never interpret premium received, delta, or a high modeled win rate as a guarantee of profit.')
    for index, cell in enumerate(cells):
        cell['id'] = f'cell-{index:03}'
    nb = {'cells': cells, 'metadata': {'kernelspec': {'display_name': 'Python 3', 'language': 'python', 'name': 'python3'}, 'language_info': {'name': 'python', 'version': '3.13'}}, 'nbformat': 4, 'nbformat_minor': 5}
    path = ROOT / 'notebooks' / (name + '.ipynb')
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(nb, indent=1) + '\n')


write('00_data_access_and_quality', 'Data access and quote quality',
      'Establish what the accounts actually provide before evaluating any strategy. A successful login is not evidence of a real-time options subscription.', [
    ('Audit provider access', 'Live mode makes read-only requests to Alpaca, Massive, FRED and Tiingo and checks IBKR connectivity. Only credential presence and sanitized status are displayed. Demo mode can display a previously saved audit without making a network request.',
     "saved = ROOT / 'reports/data_audit.json'\naccess = audit() if MODE == 'live' else (json.loads(saved.read_text()) if saved.exists() else {'status': 'Run python3 scripts/options.py audit to test access'})\ndisplay(access)"),
    ('Retrieve a normalized snapshot', 'Quotes retain feed labels, bid/ask prices, sizes and timestamps. Provider failures remain visible. A saved snapshot is a point-in-time observation, not a perpetually live price.', SNAPSHOT),
    ('Inspect available fields', 'A contract requires a verified standard 100-share deliverable, usable bid/ask, sufficient open interest and a current timestamp. Missing fields are not estimated away.',
     "rows = [dict(underlying=s, **q) for s,a in snapshot['assets'].items() for q in a['options']]\ndisplay(pd.DataFrame(rows).head(20))"),
    ('Apply quality gates', 'The same filters used by the command-line scanner reject stale, delayed, indicative, crossed and wide quotes. Event review is required through expiration. Rejection here is a valid research outcome.',
     "candidates, rejected = generate_candidates(snapshot, policy)\nprint('Combinations:', len(candidates), '| rejected contracts:', len(rejected))\ndisplay(pd.DataFrame(rejected).head(30))")],
      'If quotes are missing or not executable, improve the data access before judging the strategy. The demo feed labels describe fixture structure; its top-level synthetic marker prevents recommendations.')

write('01_portfolio_and_constraints', 'Capital, loss budget and no leverage',
      'Translate risk preferences into cash and position limits before looking at premiums.', [
    ('Calculate dollar budgets', 'The loss budget is capital multiplied by the maximum loss fraction. The cash reserve stays unallocated. Symbol and risk-group limits restrict concentration, including correlated ETFs.',
     "budgets = {'total capital': policy.capital, 'expiration loss budget': policy.capital*policy.max_portfolio_loss, 'minimum cash reserve': policy.capital*policy.cash_reserve, 'symbol funding limit': policy.capital*policy.max_symbol_allocation, 'group funding limit': policy.capital*policy.max_group_allocation}\ndisplay(pd.Series(budgets).to_frame('USD'))"),
    ('Load candidate inputs', 'This allocation starts as cash. A covered-call candidate buys 100 shares and sells one call; it does not assume you already own or can reuse shares.', SNAPSHOT),
    ('Compare the funding needed for one lot', 'A cash-secured put reserves strike × 100 plus costs. A stock strategy reserves the full share purchase, protective premium and costs without relying on short premium to fund another position.',
     "candidates, rejected = generate_candidates(snapshot, policy)\ndisplay(pd.DataFrame([{k:c[k] for k in ['symbol','strategy','capital_required','max_loss','assignment_cash_required']} for c in candidates]))"),
    ('Test sensitivity to capital', 'One option generally represents 100 shares. Small allocations may be unable to fit even one lot inside the concentration and loss constraints. The correct result can be no investment.',
     "rows=[]\nfor capital in [5000, 25000, 100000, 250000]:\n    r=analyze(snapshot, replace(policy, capital=capital))\n    rows.append({'capital':capital, 'standalone_fitting_candidates':sum(c['max_lots_standalone']>0 for c in r['candidates']), 'loss_budget':r['portfolio']['loss_budget'], 'decision':r['decision']})\ndisplay(pd.DataFrame(rows))")],
      'The 20% default constrains the sum of modeled expiration maximum losses in the selected portfolio. It is not a stop-loss order or a guarantee that interim account drawdown stays below 20%.')

write('02_underlying_and_option_screen', 'Underlying and contract screening',
      'Select eligible underlyings and contracts before ranking strategies. Diversification must account for correlated funds.', [
    ('Review the eligible universe', 'The supplied SPY and IWM entries are starting research candidates. Both share a US-equity risk group. Event dates and corporate-action status start unknown and must be reviewed. Set eligible=false for leveraged/inverse funds or unsuitable securities.',
     "universe=json.loads((ROOT/'config/universe.json').read_text())\ndisplay(pd.DataFrame(universe).T)"),
    ('Collect the chain', 'The scanner uses the configured days-to-expiration range. It considers puts at or below spot and calls at or above spot; this is a transparent search scope, not an assertion that these strikes are optimal.', SNAPSHOT),
    ('Measure quote liquidity', 'Relative spread is (ask − bid) / midpoint. Open interest is a separate activity measure and does not guarantee a fill. Available displayed size limits proposed lots.',
     "rows=[]\nfor symbol,asset in snapshot['assets'].items():\n    for q in asset['options']:\n        b,a=q.get('bid'),q.get('ask')\n        rows.append({'underlying':symbol,'contract':q['symbol'],'spread_fraction':(a-b)/((a+b)/2) if b and a else None,'open_interest':q.get('open_interest'),'feed':q.get('feed'),'delta':q.get('delta'),'IV':q.get('implied_volatility')})\ndisplay(pd.DataFrame(rows).head(30))"),
    ('Explain exclusions', 'Earnings or an ex-dividend date before expiration excludes that contract in this first accounting model. Unknown event coverage also excludes it. This avoids silently assuming away cash flows or early-assignment complications.',
     "candidates,rejected=generate_candidates(snapshot,policy)\nfrom collections import Counter\ncounts=Counter(reason for row in rejected for reason in row['reasons'])\ndisplay(pd.Series(dict(counts),dtype='int64').to_frame('rejections'))\nprint('Eligible strategy combinations:',len(candidates))")],
      'Do not select an underlying simply because it pays a high premium. An expensive option can reflect a dangerous underlying or event. Delta is retained as descriptive data, not converted into a real-world win probability.')

write('03_strategy_comparison', 'Strategy payoffs and return assumptions',
      'Compare collars, cash-secured puts, covered calls and protective puts using one consistent accounting engine.', [
    ('Retrieve inputs', 'Entry costs use the stock ask plus slippage, option ask plus slippage for purchases, and option bid minus slippage for sales. Fees and an exit reserve reduce every expiration outcome.', SNAPSHOT),
    ('Calculate payoff bounds', 'For terminal stock price S, add stock value and signed option intrinsic values, subtract net entry debit and cost reserves. Cash-secured puts retain cash collateral but that cash is not profit. A collar uses put and call with the same expiration.',
     "candidates,rejected=generate_candidates(snapshot,policy)\ncolumns=['symbol','strategy','expiry','capital_required','max_loss','max_profit','breakeven','net_debit','cost_reserve']\ndisplay(pd.DataFrame(candidates).reindex(columns=columns))"),
    ('Plot expiration profit and loss', 'Each line represents one lot of a different strategy, not a combined portfolio. Select one representative per strategy for legibility. The x-axis varies terminal stock price while entry costs stay fixed.',
     "representatives={}\nfor c in candidates:\n    representatives.setdefault(c['strategy'],c)\nif representatives:\n    fig,ax=plt.subplots(figsize=(10,5))\n    spot=next(iter(representatives.values()))['spot']\n    prices=[spot*i/100 for i in range(0,151)]\n    for name,c in representatives.items():\n        ax.plot(prices,[payoff(c,s) for s in prices],label=name)\n    ax.axhline(0,color='black',linewidth=.7);ax.set(xlabel='Underlying price at expiration (USD)',ylabel='One-lot P/L (USD)',title='Expiration payoffs including costs — '+snapshot['mode'].upper());ax.legend();show_chart(fig,'03_strategy_overview')\nelse:\n    print('No valid candidates to plot; inspect notebook 00/02 rejection reasons.')"),
    ('Distinguish forecasts from scenarios', 'A lognormal terminal-price model uses your annual drift and volatility assumptions. The deterministic grid estimates expected P/L, probability of profit and the average loss in the worst 5% of modeled outcomes. It omits jumps and should be stress tested.',
     "rows=[]\nfor name,c in representatives.items():\n    for drift in [-.15,0,.08]:\n        rows.append({'strategy':name,'annual_drift_assumption':drift,**distribution_metrics(c,policy,drift=drift)})\ndisplay(pd.DataFrame(rows))")],
      'A high model win rate can coexist with a large maximum loss. Evaluate net return on all committed capital and check how conclusions change with drift and volatility. These are not historical results.')

write('04_stress_and_portfolio_risk', 'Stress tests and aggregate allocation',
      'Make downside and funding visible before considering return rankings.', [
    ('Load the same contract structure', 'The stress engine uses the exact entry prices and contract legs used by the screener.', SNAPSHOT),
    ('Stress terminal prices', 'Include a complete underlying failure as well as 10%, 20%, 30% and 50% declines. These are expiration scenarios, not mark-to-market estimates for tomorrow.',
     "candidates,rejected=generate_candidates(snapshot,policy)\nrows=[{'strategy':c['strategy'],'expiry':c['expiry'],**c['stress_pnl']} for c in candidates]\ndisplay(pd.DataFrame(rows))"),
    ('Stress distribution assumptions', 'Increase assumed volatility and reduce assumed drift. This sensitivity test changes modeled outcomes, not executable prices. It does not model an interim volatility surface shock or American early exercise.',
     "rows=[]\nfor c in candidates[:4]:\n    for vol in [.15,.30,.60]:\n        rows.append({'strategy':c['strategy'],'volatility':vol,**distribution_metrics(c,policy,drift=-.10,volatility=vol)})\ndisplay(pd.DataFrame(rows))"),
    ('Apply the shared loss budget', 'The allocator ranks modeled excess return per committed dollar, then adds at most one strategy per symbol. It subtracts each allocation from available cash, risk-group capacity and the shared maximum-loss budget. This greedy rule is not a proof of global optimality.',
     "report=analyze(snapshot,policy)\ndisplay(report['portfolio'])\nassert report['portfolio']['capital_committed'] <= policy.capital*(1-policy.cash_reserve)+1e-6\nassert report['portfolio']['aggregate_max_loss'] <= policy.capital*policy.max_portfolio_loss+1e-6\nprint(report['decision'],report['reasons'])")],
      'The loss bound assumes all protective legs and covering shares remain intact and settlement works as modeled. A live portfolio needs ongoing review before expiration; this project does not automatically roll or close positions.')

write('05_historical_validation', 'Evidence and paper expiration validation',
      'Separate underlying history, model scenarios and actual archived option observations. An underlying-only simulation cannot prove an options strategy was executable.', [
    ('Inspect underlying history', 'Live mode downloads one year of Tiingo daily data. Adjusted close is suitable for descriptive historical returns; it must not be mixed with raw option strikes for expiration settlement. Demo mode does not invent a market history.',
     "from datetime import timedelta\nfrom safe_options.data import DataError\nhistory=[]\nif MODE=='live':\n    end=datetime.now(timezone.utc).date()\n    try:\n        history=tiingo_history(SYMBOLS[0],(end-timedelta(days=365)).isoformat(),end.isoformat())\n    except DataError as error:\n        print(str(error))\nelse:\n    saved=ROOT/'data/underlying_history.json'\n    history=json.loads(saved.read_text()) if saved.exists() else []\nframe=pd.DataFrame(history)\ndisplay(frame.tail() if not frame.empty else 'No historical observations downloaded; run the documented history command.')"),
    ('Describe observed underlying risk', 'Daily adjusted returns summarize realized volatility and historical stock drawdown. They are descriptive, not a future drift estimate or an options backtest. A small dataset is insufficient for inference.',
     "if len(frame)>20 and 'adjClose' in frame:\n    prices=frame.sort_values('date')['adjClose']\n    returns=prices.pct_change().dropna()\n    display(pd.Series({'observations':len(prices),'annualized_realized_volatility':returns.std()*252**.5,'stock_max_drawdown':(prices/prices.cummax()-1).min()}))\nelse:\n    print('Insufficient underlying observations for a useful risk summary.')"),
    ('Load frozen paper decisions and settlement observations', 'Each live scan archives its snapshot and report. Supply raw underlying expiration closes using symbol, expiry and underlying_close columns. Archive decisions before outcomes; do not tune a strategy using its future outcome.',
     "from safe_options.validation import evaluate_reports,load_settlements\nreports=[json.loads(p.read_text()) for p in sorted((ROOT/'data/paper_reports').glob('*.json'))]\nsettlement_file=ROOT/'data/settlements.csv'\nsettlements=load_settlements(settlement_file) if settlement_file.exists() else {}\nprint('Archived reports:',len(reports),'| settlements:',len(settlements))"),
    ('Evaluate non-overlapping cohorts', 'Only fully expired cohorts with matching settlement observations are evaluated. Overlapping cohorts are skipped to prevent reusing the same capital. Compare expiration P/L with a cash benchmark and a matched-dollar underlying price benchmark. No interim drawdown or early-assignment performance is inferred.',
     "evaluation=evaluate_reports(reports,settlements)\nprint(evaluation['status'])\ndisplay(pd.DataFrame(evaluation['cycles']))\ndisplay(evaluation['skipped'])\ndisplay(evaluation['limitations'])")],
      'INSUFFICIENT_DATA is expected at project start. This is a paper expiration evaluator, not a full historical American-option execution backtest. A credible full backtest additionally needs point-in-time option quotes, corporate actions, exercise/assignment handling, stock inventory, cash flows and untouched validation periods.')

write('06_daily_research_report', 'Daily decision and investment details',
      'Generate the same auditable output from a notebook or the command line.', [
    ('Retrieve a current snapshot', 'A fresh scan retrieves data anew. A previously saved quote can be inspected but cannot pass the current freshness gate after it ages.', SNAPSHOT),
    ('Run the decision engine', 'Candidates must pass data quality, event coverage, full funding, concentration, aggregate loss and assumed-return gates. A closed market or incomplete data forces DO_NOT_INVEST. Passing yields REVIEW_CANDIDATES, which still requires manual broker checks.',
     "report=analyze(snapshot,policy)\nprint(report['decision'])\ndisplay(report['reasons'])\ndisplay(report['portfolio'])"),
    ('Inspect candidate details', 'The complete JSON includes exact contract identifiers, buy/sell direction, quantities, entry assumptions, breakeven, cost reserves, assignment cash and stress outcomes. Alternatives in the candidate table must not be combined without reallocation.',
     "columns=['symbol','strategy','expiry','capital_required','max_loss','max_profit','model_expected_pnl','model_probability_profit','reasons']\ndisplay(pd.DataFrame(report['candidates']).reindex(columns=columns).head(30))\nif report['candidates']:\n    display(report['candidates'][0])"),
    ('Export the decision', 'Markdown is the human-readable decision, CSV is the candidate comparison and JSON retains full leg-level details and reasons. These files contain market analysis, never .env credentials.',
     "prefix=ROOT/'reports/notebook_daily'\nexport_report(report,prefix)\nprint('Written:',str(prefix)+'.md',str(prefix)+'.csv',str(prefix)+'.json')\ndisplay(Markdown(Path(str(prefix)+'.md').read_text()))")],
      'Run `python3 scripts/options.py scan --capital 100000 --max-portfolio-loss 0.20` for the same workflow. Use the README to change provider, symbols and all risk/cost/model parameters. No automatic orders, margin borrowing or implicit position reuse occurs.')

print('Generated seven explanatory notebooks in', ROOT / 'notebooks')
