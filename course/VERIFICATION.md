# Course verification — September 17, 2026

The final 20 source notebooks executed successfully in independent Python/Jupyter kernels against a cached **real NVDA dataset**. The checker validated the notebook format, required explanatory Markdown before every code cell, and verified rendered chart output in every lesson. It produced **31 embedded charts**, with PNG/SVG exports and CSV tables. No synthetic test fixture was used to execute the course.

## Observed data used

| Item | Verified value |
|---|---|
| Option provider | Alpaca historical daily option transaction bars |
| Stock provider | Tiingo daily raw and adjusted history |
| Capture timestamp | 2026-09-17T13:49:31.402992+00:00 |
| Entry observation session | 2026-09-16 |
| Raw NVDA stock reference | $213.90 |
| Selected option observations | 99 |
| Expirations | 2026-10-16, 2026-11-20, 2027-01-15 |
| Retrieved historical option bars | 1,491 across sampled contracts |
| Stock-history sessions | 378 |
| Bundle SHA256 | `8771394f77be3258d49e5e086a1e29131ab8fe3219e7e164a8c65266790623cf` |

The option references are observed historical transactions, not synchronous bid/ask closing quotes. Strategy entries add explicit hypothetical slippage/fee assumptions. Inferred IV, event heatmaps, calendars, and Monte Carlo outputs are labeled model calculations. Payoff diagrams use hypothetical terminal stock scenarios with fixed observed-reference entries.

The current Alpaca SIP/OPRA quote attempt returned HTTP 403. An initial read-only IBKR Gateway connection succeeded but returned no usable NVDA stock quote during a closed session; a subsequent request during an open session failed in the existing adapter. These attempts did not establish working live IBKR quotes. No orders or account-position queries were submitted. The historical path succeeded independently and supports all lessons now.

## Checks completed

- **46 unit/regression tests pass**, including the original 26 research-engine tests and 20 course tests.
- Coverage includes known call/put values, four vertical structures, asymmetric condor risk, butterfly quantity/fee handling, short-call unbounded loss, cash/share assignment reconciliation, whole-package budgets, mixed-expiration rejection, BSM benchmarks/parity, IV inversion, and finite-difference Greek units.
- Data tests cover pagination, standard versus adjusted deliverables, missing-cache failure, rejected synthetic data, explicit stale-cache labeling, strict refresh failure, mixed-session rejection, invalid prices/identifiers, and New York/DST session handling.
- **All 20 notebooks pass** the real-data execution check and embed at least one chart. Final executed copies and machine-readable per-lesson results are in `reports/executed_course/`.
- Visual review covered real option/stock history, the volatility-event heatmap, and the protective-put/collar comparison. Payoff figures include full-tail and near-strike panels, breakeven dots, strike labels, leg legends, units, and source captions. Figure spacing reserves room for the provenance caption.
- The dependency lock was updated offline to declare NumPy explicitly in the notebook extra; no unrelated dependency upgrades were introduced.
- A credential-value scan found no configured secrets in course sources or generated notebook/report outputs. `.env` was not changed.
- The original seven notebooks and their generator had pre-existing edits and were preserved.

## Reproduce

```bash
MPLCONFIGDIR=reports/course-check/matplotlib-cache .venv/bin/python -m unittest discover -s tests -v
.venv/bin/python scripts/build_course.py
.venv/bin/python scripts/check_course.py
```

A real capture must exist for notebook execution; use `scripts/course_data.py refresh` to retrieve one. The checker sets `COURSE_DATA_MODE=replay` so all lessons use the same recorded observations. Its result log is `reports/executed_course/verification.json`. The source notebooks remain clean, while the executed copies contain visible figures and tables.

These checks establish working educational examples and their numerical consistency. They do not establish strategy profitability, actual fills, a full American-option execution backtest, or functioning live OPRA/IBKR entitlements.
