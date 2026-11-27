# Safe Options Research — Status and Handoff

**Priority: read this file before running a live scan or interpreting a notebook result.**

## Project goal

Build an auditable research workflow for fully funded, unleveraged stock and diversified ETF option strategies. Given a configurable cash allocation and a configurable portfolio-loss budget, the workflow should:

1. retrieve current or historical data from authorized providers;
2. reject stale, delayed, indicative, incomplete, illiquid or event-unsafe inputs;
3. compare cash-secured puts, covered calls, protective puts and collars;
4. size only positions whose full cash/share obligation is reserved;
5. enforce concentration and aggregate modeled-loss limits;
6. explain the payoff, price intervals, stress cases and assumptions with charts; and
7. return either conditional candidates for manual review or a clear `DO_NOT_INVEST` decision with reasons.

This is a research and decision-support project. It does not place orders, manage positions, roll options, borrow, use naked options or guarantee that the configured loss percentage will not be exceeded intraday. A 20% loss budget is the default screening constraint, not a stop-loss or a promise of safety.

## Current implementation

- Seven Jupyter notebooks under `notebooks/`, each with step-by-step Markdown explanations and chart cells.
- Core calculation and allocation engine in `safe_options/engine.py`.
- Read-only provider adapters in `safe_options/data.py` and optional read-only IBKR support in `safe_options/ibkr.py`.
- Report generation in `safe_options/reporting.py`; paper-expiration evaluator in `safe_options/validation.py`.
- Chart utilities in `safe_options/charts.py`; notebook source generator in `scripts/build_notebooks.py`.
- Automated CLI wrapper: `scripts/options.py`.
- Starting universe: `config/universe.json`. Its event fields intentionally begin unknown and must be reviewed before live use.

## Run the notebooks

From the project directory:

```bash
cd /Users/juanpablo/jp/projects/safe_options_contract
uv sync --extra notebooks --extra brokers
.venv/bin/jupyter lab notebooks
```

Run each notebook from top to bottom. The initial cell reads `.env`, defines the parameters, and selects `demo` or `live` mode. Demo mode is safe and reproducible; it uses fictional data and always produces `DO_NOT_INVEST`. Charts are displayed in the notebook and exported as PNG/SVG files under `reports/charts/<notebook>/<UTC-run>/`.

To use live data when the provider is entitled:

```bash
OPTIONS_MODE=live \
OPTIONS_CAPITAL=100000 \
OPTIONS_MAX_LOSS=0.20 \
OPTIONS_PROVIDER=alpaca \
OPTIONS_SYMBOLS=SPY,IWM \
.venv/bin/jupyter lab notebooks
```

Notebook environment variables are described in the README. Provider access is checked separately; a credential being present does not prove that a real-time options subscription exists.

## Run the automated scanner

The scanner is read-only and must be given the total new cash allocation:

```bash
# Safe synthetic smoke test; produces candidate economics but no investment decision.
python3 scripts/options.py demo --capital 100000 --max-portfolio-loss 0.20

# Sanitize and test configured credentials/subscriptions without printing secrets.
python3 scripts/options.py audit

# Live Alpaca options research (indicative feed is not executable real-time data).
python3 scripts/options.py scan \
  --capital 100000 \
  --max-portfolio-loss 0.20 \
  --provider alpaca \
  --option-feed indicative \
  --symbols SPY IWM \
  --output reports/daily_alpaca

# Massive option chain plus Alpaca underlying/clock.
python3 scripts/options.py scan --capital 100000 --provider massive --symbols SPY IWM --output reports/daily_massive

# Read-only IBKR option/stock quotes through the running gateway.
.venv/bin/python scripts/options.py scan --capital 100000 --provider ibkr --symbols SPY IWM --output reports/daily_ibkr
```

`--capital` is required. `--max-portfolio-loss 0.20` means 20% of capital; for $100,000 the budget is $20,000. Other important parameters include `--max-symbol-allocation`, `--max-group-allocation`, `--cash-reserve`, `--min-dte`, `--max-dte`, `--max-quote-age`, `--max-spread-pct`, `--min-open-interest`, `--expected-return`, `--volatility`, `--cash-rate`, `--fee-per-contract`, and `--strategies`. Full defaults and meanings are in `README.md`.

Each scan writes:

- a human-readable Markdown decision report;
- a CSV candidate comparison;
- a JSON report with exact legs, quantities, costs, funding, breakeven, payoff, scenarios, stress P/L and rejection reasons;
- a normalized timestamped snapshot under `data/snapshots/`; and
- a frozen paper report under `data/paper_reports/`.

`REVIEW_CANDIDATES` means candidates passed the program’s gates and require manual broker review. It is not an order instruction. `DO_NOT_INVEST` means do not open a position from that report. Common reasons are market closed, stale or indicative data, missing event review, unavailable subscriptions, incomplete quotes, insufficient capital, excessive concentration, excessive modeled loss or insufficient modeled edge.

## Current provider status from the last verification

The last live checks found FRED and Tiingo accessible, Alpaca indicative options accessible, Alpaca OPRA/SIP and Massive options unavailable under the configured entitlements, and IBKR TCP reachable but SPY quote requests returning error 354 (`requested market data is not subscribed`). The market was closed during the check, so live reports correctly returned `DO_NOT_INVEST` with no selected positions. Re-run `python3 scripts/options.py audit` because subscriptions and market status change.

Do not treat an indicative feed as executable. Do not infer a real-time subscription from a successful API login. The IBKR adapter uses read-only mode; the gateway must be running and have the necessary stock/option market-data subscriptions. The project does not fall back to fabricated quotes.

## Data and event review required before a live recommendation

Edit `config/universe.json` only after reviewing the current security mandate, deliverable, earnings/distributions, ex-dividend dates and corporate actions. Set `eligible: true` only for a suitable unleveraged stock or diversified ETF; assign a meaningful `risk_group`; set `events_reviewed_through` at least through expiration; set `corporate_action_pending: false` only after checking; and enter relevant dates. Unknown event information intentionally blocks candidates. Review provider timestamps, feed labels, bid/ask sizes, open interest, contract multiplier and exercise style at the broker.

## Verification commands

```bash
python3 -m unittest discover -s tests -v
python3 scripts/build_notebooks.py
.venv/bin/python scripts/check_notebooks.py
```

The test suite covers payoff arithmetic, funding, shared risk limits, quote rejection, event gates, provider normalization, timezone handling, exports and paper settlement accounting. The notebook checker validates and executes all seven notebooks in demo mode. No orders are submitted by any verification command.

## Known limits and next owner actions

The project has not established historical profitability. The paper evaluator is not a full American-option execution backtest: it lacks point-in-time option quotes, actual fills, interim marks, early assignment, dividends, taxes, inventory and intraday drawdowns. The model’s lognormal expected P/L and probability are scenario outputs, not forecasts. Protective insurance expires; no automated rolling or position monitoring exists.

Before treating results as investable research, the next owner should obtain the required live OPRA/IBKR/Massive entitlement, complete event and universe review, capture a frozen paper cohort during open market hours, collect exact expiration settlements, and extend validation with point-in-time chains, execution costs, assignment and cash-flow accounting. Keep `DO_NOT_INVEST` as the default when any required evidence is missing.

Never commit `.env`, captured data, reports containing account information or broker credentials. The repository ignores these paths, and a credential-leak scan was clean in the last verification.
