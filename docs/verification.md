# Verification record

Implemented and checked during this workspace session (September 7, 2026, Americas local date).

- 26 unit/integration-style tests pass: known payoff arithmetic; floors/caps; full funding; shared loss and concentration limits; small capital; missing/stale/future/delayed quotes; events; displayed size; expiry matching; parameter validation; provider pagination; modern Alpaca share-size units; timezone boundaries; exports; and paper-evaluation overlap/settlement rules.
- All seven notebooks were validated and executed with real Python/Jupyter kernels in demo mode. Executed copies are in `reports/executed_notebooks/`.
- The expanded chart cells include position payoff intervals, model price ranges, probability/tail illustrations, capital and loss budgets, quote quality, chain scope, liquidity, stress and assumption heatmaps, historical trends and the final allocation. PNG and SVG exports are saved per notebook/run; representative rendered charts were visually inspected.
- Downloaded 255 real SPY daily observations from Tiingo for the underlying-history notebook. These observations do not constitute historical option quotes.
- Retrieved 2,592 Alpaca indicative SPY option records and normalized their contract metadata. The investment report rejected them because the feed is indicative, quotes were old while the market was closed, and event review was incomplete. The report is `reports/alpaca_research.md`.
- Connected to the local IBKR gateway using the read-only adapter. Its SPY market-data request returned 354 (requested market data is not subscribed). This prevented a usable underlying quote and option-chain discovery; it does not establish that option subscriptions work. The report is `reports/ibkr_live.md`.
- Alpaca OPRA and SIP requests and Massive option snapshots returned HTTP 403. FRED and Tiingo requests succeeded. Credential status is in `reports/data_audit.json`; accessibility may change with subscriptions or session settings.
- The market clock returned closed during these checks. Both real-data scans produced `DO_NOT_INVEST` and selected no positions.
- A local scan found no configured API secrets in project source, notebooks, reports or captured market data. The existing `.env` was not edited.

No orders were placed. Historical profitability, real-time subscribed option quote handling at an open market, actual execution and assignment lifecycle behavior have not been established by these checks. The paper expiration evaluator correctly returns `INSUFFICIENT_DATA` until frozen selections and matching settlements exist.
