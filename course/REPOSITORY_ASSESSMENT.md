# Repository assessment and course architecture

## What was already implemented

The project is a focused research workflow for new fully funded stock/ETF allocations, with standard 100-share contracts and a configurable default 20% portfolio expiration-loss budget. It was not a beginner options course.

| Existing implementation | What it does | Relevance to the new course |
|---|---|---|
| `safe_options/data.py` | Private `.env` parsing, HTTPS host allowlist, sanitized errors, retries, Alpaca/Massive options, Tiingo stock history, FRED, market clock, synthetic DEMO | Reuse credentials, safe read-only HTTP requests, contract identifier parsing, and stock-history access |
| `safe_options/ibkr.py` | Optional threaded `ib_async` read-only connection, disabled account synchronization, bounded quote subscriptions, receipt timestamps | Retained for research scans and gateway probes; its narrow strike/expiry sample is insufficient for the complete curriculum |
| `safe_options/engine.py` | Four funded strategies, bid/ask/cost assumptions, exact one-lot payoff, entry eligibility, event/quote gates, scenario metrics, heuristic allocation | Retained without relaxing investment gates; its constrained strategy set is not a general multi-leg teaching engine |
| `safe_options/charts.py` | Quote quality, chain/liquidity, payoff, funding, stress, distributions, history, paper cohort plots; PNG/SVG export | Existing research visualizations retained; course adds learner-focused formulas and charts for additional structures |
| `safe_options/reporting.py` | Markdown/CSV/JSON review reports and filesystem export | Existing report flow retained; capstone has a separate educational report |
| `safe_options/validation.py` | Frozen-report expiration evaluation, raw settlements, non-overlapping cohorts, explicit insufficient-data status | Sound boundary: stock history alone does not become an option backtest |
| `safe_options/cli.py`, `scripts/options.py` | `audit`, `scan`, `analyze`, `demo`, `history`, `evaluate` | Existing research entry points retained |
| `config/universe.json` | Eligibility, correlation groups, manually reviewed event windows | Research recommendations remain blocked when required event information is unknown |
| Seven original notebooks / `scripts/build_notebooks.py` | Demonstrate research workflow; default to fictional DEMO | Preserved, including edits present before this task; new course lives in its own directory |
| `tests/test_engine.py`, `scripts/check_notebooks.py` | Core regression tests and real-kernel demo notebook checks | Existing checks retained; new course checker uses actual captured NVDA data |

## Gaps addressed

The old material began with capital constraints and screening and assumed the reader understood option contracts. It covered cash-secured puts, covered calls, protective puts, and collars, but not long/short fundamentals, general option spreads, volatility trades, calendars, or a progressive learner assessment. Its synthetic default was appropriate for deterministic research demos but did not satisfy a course centered on real NVDA options.

The new course adds 20 independent lessons, a glossary, primary sources, exercises and worked solutions, and a capstone rubric. Lessons explain units before formulas and formulas before portfolio decisions. Every code cell has a preceding explanation; every notebook renders at least one chart and exports its source assumptions.

## New implementation boundaries

`safe_options/course_data.py` captures real observations with source labels, timestamps, contract metadata, a common historical session, archival copies, and SHA256 identifiers. It tries current Alpaca SIP/OPRA quotes, then actual historical option bars. Tiingo or Alpaca supplies raw/adjusted stock history. Failed live entitlements are visible. Indicative or fabricated prices are never used as the fallback. A strict refresh failure remains a failure; automatic cache fallback is explicitly labeled.

`safe_options/course.py` adds signed option legs, arbitrary common-expiration combinations, exact piecewise-linear payoff bounds, whole-package teaching sizing, and explicit exercise/assignment scenario ledgers. It also adds a separate European BSM benchmark, IV inversion, Greek sensitivities, and common-horizon valuation for mixed-expiry positions. It rejects attempts to treat mixed expirations as one terminal intrinsic payoff or to value after an expired leg without a ledger.

The course examples and reports always remain educational research. They do not feed a wider strategy universe into the existing investment selector, submit orders, read account holdings, assume a live entitlement, or manufacture a historical profitability claim.

## Remaining limits that affect interpretation

The course capture is a bounded sample selected with current metadata. Its historical option closes are transactions at potentially different intraday times, not simultaneous executable spread quotes. Open interest is not reconstructed historically. A valid capture permits lessons, not historical trade certification.

Contractual expiration risk is distinct from interim liquidity, assignment cash, after-hours movement, discrete dividends, tax, or broker liquidation. The simplified ledgers assume stated exercise outcomes; they do not simulate holder behavior or broker processing. Stock purchases do not include a separate stock commission/slippage model; option friction assumptions are explicit and adjustable. Calendar/diagonal examples are conditional model valuations, not asserted exact risk bounds.

A complete execution backtest would still need point-in-time chains/quotes and a full stock, cash, dividend, adjustment, assignment, and fill ledger. This course teaches how to recognize that missing evidence and how to begin collecting auditable paper research.
