# NVDA stock options: a complete notebook course

Twenty progressive lessons for a programmer who knows basic Python and some mathematics but little investing. Learn one notebook at a time with actual NVDA stock/option observations, explanatory text, charts, tables, exercises, worked solutions, and a final research report. No swaps or futures are required.

Allow roughly 25–30 hours including exercises. Complexity increases as the course progresses; safety does not increase automatically. The course distinguishes defined expiration risk, funding obligations, and the separate problems of execution and assignment.

## Start learning

From the repository root:

```bash
# Existing environment already has these dependencies. For a new checkout:
uv sync --extra notebooks --extra brokers

# Download real NVDA observations with your configured credentials.
.venv/bin/python scripts/course_data.py refresh

# Open the course and begin with 00_start_here.ipynb.
.venv/bin/jupyter lab notebooks/stock_options_course
```

The `.env` file is read privately by the existing provider helpers. Never paste keys into notebook cells. A fresh installation needs Alpaca API credentials for contracts/options and either Tiingo or Alpaca access for stock history. See [the credential template](../.env.example). Live OPRA/SIP data needs the appropriate entitlements. Historical options access is tested independently; having a key does not prove a subscription.

This workspace has a real capture already saved under `data/course/NVDA/`. To study offline:

```bash
COURSE_DATA_MODE=replay .venv/bin/jupyter lab notebooks/stock_options_course
```

Run each notebook top to bottom. Read the prose, predict each exercise result, run its cell, and explain the discrepancy. Edit the uppercase parameters and rerun the dependent cells. Restart and Run All when changing data or entry assumptions. Each notebook loads its own inputs and works independently of previous notebook kernels.

## Syllabus

| Lesson | Topic | What you produce |
|---|---|---|
| [00](../notebooks/stock_options_course/00_start_here.ipynb) | Shares, contracts, rights, obligations, units | Contract/cost table and first chart |
| [01](../notebooks/stock_options_course/01_stock_returns_and_risk.ipynb) | Stock returns, compounding, drawdown, volatility | Actual NVDA history dashboard and return histogram |
| [02](../notebooks/stock_options_course/02_read_an_option_chain.ipynb) | Strikes, expiry, moneyness, intrinsic/time value, liquidity | Observed option-chain map and quality tables |
| [03](../notebooks/stock_options_course/03_long_calls.ipynb) | Long calls | Formula, payoff, premium loss, breakeven, stock comparison |
| [04](../notebooks/stock_options_course/04_long_puts.ipynb) | Long puts | Downside payoff and strike-cost comparison |
| [05](../notebooks/stock_options_course/05_short_options_and_obligations.ipynb) | Short calls/puts and transaction directions | Unbounded-tail demonstration and assignment funding |
| [06](../notebooks/stock_options_course/06_covered_calls.ipynb) | Covered calls | Upside cap, remaining downside, alternative strikes |
| [07](../notebooks/stock_options_course/07_cash_secured_puts_and_wheel.ipynb) | Cash-secured puts and wheel mechanics | Cash/share state transitions and acquisition ledger |
| [08](../notebooks/stock_options_course/08_protective_puts_and_collars.ipynb) | Protective puts and collars | Insurance floor/cap charts and loss-budget exercise |
| [09](../notebooks/stock_options_course/09_time_value_pricing_and_greeks.ipynb) | Pricing, time value, delta/gamma/theta/vega, parity | Model curves and numerical sensitivity checks |
| [10](../notebooks/stock_options_course/10_debit_vertical_spreads.ipynb) | Bull-call and bear-put debit spreads | Width/debit calculations and single-leg comparisons |
| [11](../notebooks/stock_options_course/11_credit_vertical_spreads.ipynb) | Bull-put and bear-call credit spreads | Tail protection, gross assignment versus net loss |
| [12](../notebooks/stock_options_course/12_straddles_and_strangles.ipynb) | Long straddles/strangles, short-volatility risks | Two breakevens and movement-cost comparisons |
| [13](../notebooks/stock_options_course/13_volatility_surface_and_event_risk.ipynb) | Inferred IV, skew, term structure, event stress | Observed-price IV curves and model stress heatmap |
| [14](../notebooks/stock_options_course/14_iron_condors_and_butterflies.ipynb) | Iron condors, iron butterflies, call butterflies | Full-tail and zoomed payoff charts, fee sensitivity |
| [15](../notebooks/stock_options_course/15_calendars_and_diagonals.ipynb) | Different expirations, calendar/diagonal spreads | Common-date model valuation and remaining time value |
| [16](../notebooks/stock_options_course/16_execution_assignment_and_rolling.ipynb) | Orders, closing, physical settlement, pin risk, rolls | Assignment ledger, cash/share charts, roll accounting |
| [17](../notebooks/stock_options_course/17_position_sizing_and_portfolio_risk.ipynb) | Funding, whole-contract sizing, common-stock risk | Budget charts, shared-shock stress, labeled Monte Carlo |
| [18](../notebooks/stock_options_course/18_historical_evidence_and_paper_journal.ipynb) | Actual option history and sound research design | Transaction-history plots, frozen journal, research rules |
| [19](../notebooks/stock_options_course/19_capstone_strategy_research_report.ipynb) | Defend a complete study | Markdown/JSON report, CSV tables, plots, assessment rubric |

## How real data works

The default data mode is `auto`. It fetches current observations when no recent capture exists and reuses that capture for six hours so adjacent lessons use consistent inputs. The source timestamp, capture timestamp, observation age, loading status, and SHA256 are displayed every time. A cache is always labeled cached or replayed, including when its original observations were live.

- `refresh`: a new provider request must succeed. It never silently returns an old capture.
- `auto`: prefer a capture from the last six hours; otherwise refresh. If refresh fails and a valid older capture exists, display `STALE CACHE` and the sanitized failure.
- `replay`: read the saved real capture without network requests. Missing data stops the lesson with setup instructions.

The course adapter tries actual Alpaca SIP stock quotes and OPRA option quotes, requiring positive uncrossed prices, timestamps within 120 seconds, and stock/option timestamp separation within 30 seconds. It requires enough shared strikes and expirations for the curriculum. These criteria classify observations, not certify a trade: current event review, sizes, spreads, and broker execution requirements remain separate.

Without usable live coverage, it retrieves **actual historical option daily transaction bars** and raw stock closes from a common completed session. It samples up to 17 shared call/put strikes per expiry, using expirations nearest 30, 60, and 120 days. This is a bounded course sample, not the entire NVDA chain. The option identifiers, timestamps, reported open interest dates, and missing bid/ask fields are retained.

Alpaca's indicative quotes are modified derivatives of its options feed. They are not substituted for actual transaction bars in this course. Historical transaction closes are still not simultaneous executable bid/ask quotes: premiums in multi-leg examples may have last traded at different times. Every historical lesson labels the resulting entry/slippage assumptions. Missing IV or transaction history is not invented.

The existing IBKR and Massive research adapters remain available through `scripts/options.py`; the new course capture uses Alpaca options and Tiingo/Alpaca stock history. The course does not silently switch the scanner's production gates to accept historical inputs. [Repository assessment](REPOSITORY_ASSESSMENT.md) explains what is reused and what is separate.

## Outputs you can inspect or share

Each lesson saves PNG and SVG charts, CSV tables, and a provenance JSON under `reports/course/<lesson>/<UTC-run>/`. Lesson 18 saves paper entries and research-rule exercises. Lesson 19 saves `capstone.md` and `capstone.json`. The cache and generated reports are local ignored files; this repository does not redistribute provider data or your credentials.

The course notebooks in `notebooks/stock_options_course/` are clean, unexecuted sources. Executed notebooks with rendered outputs are written to `reports/executed_course/` by the checker. You can open those to read the verified worked examples immediately, or run the source notebooks yourself with a newer capture.

## Verification and maintenance

```bash
# Course and existing research-engine arithmetic tests; notebook extra required.
MPLCONFIGDIR=reports/course-check/matplotlib-cache .venv/bin/python -m unittest discover -s tests -v

# Regenerate the 20 notebooks from their readable lesson sources.
.venv/bin/python scripts/build_course.py

# Execute every notebook in an independent Jupyter kernel against cached real data.
.venv/bin/python scripts/check_course.py

# Rerun an individual lesson after editing it.
.venv/bin/python scripts/check_course.py --lesson 09
```

Canonical lesson text/code lives under `course/lessons/`; explicit markers delimit executable Python. Shared educational arithmetic is in `safe_options/course.py`, and capture/provenance logic is in `safe_options/course_data.py`. Update those sources before regenerating. The original seven research notebooks and their generator are separate.

[Glossary](GLOSSARY.md), [primary sources](SOURCES.md), and [verification record](VERIFICATION.md) support the lessons. This is a broad core course in stock options; advanced American numerical pricing, taxes, detailed corporate actions, and a full historical execution/assignment backtest remain extensions rather than claims made by these notebooks.
