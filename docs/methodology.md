# Method and sources

## Decision sequence

1. Accept a new USD cash allocation and risk/cost/model parameters. Reject invalid or nonfinite parameters.
2. Query a broker clock and collect quotes with source timestamps; archive the observation.
3. Check underlying eligibility, shared risk group, event coverage, contract standardization, expiration range, quote quality, timing, sizes and open interest.
4. Enumerate fully funded puts, share-plus-call buy-writes, share-plus-put protective positions and same-expiration collars. Use OTM/ATM puts and calls. This finite universe does not establish global optimality.
5. Calculate funding, cost reserves, maximum loss/profit, breakeven and expiration stress outcomes.
6. Evaluate assumed terminal-price distributions and compare expected P/L with the configured cash yield and minimum required surplus.
7. Rank model excess return per committed dollar, with relative loss as a tie-breaker. Allocate whole lots to at most one candidate per symbol; subtract from remaining funding, loss and group budgets.
8. Return `REVIEW_CANDIDATES` only with a current open market and all portfolio gates satisfied. Otherwise return `DO_NOT_INVEST` and reasons. Synthetic examples always produce the latter.

## Payoffs and funding

Let `S` be the terminal underlying price; `A` the stock ask including entry slippage; `Kp`/`Kc` the put/call strike; `p` a put premium; `c` a call premium; and `F` the per-lot cost reserve. Premiums are per share, while F is in dollars. Long premiums use ask plus slippage; short premiums use bid less slippage. All contracts cover 100 shares.

| Strategy | One-lot expiration P/L |
|---|---|
| Cash-secured put | `100 * (p - max(Kp-S, 0)) - F` |
| Covered call buy-write | `100 * (S-A+c-max(S-Kc, 0)) - F` |
| Protective put | `100 * (S-A-p+max(Kp-S, 0)) - F` |
| Collar | `100 * (S-A-p+c+max(Kp-S, 0)-max(S-Kc, 0)) - F` |

`F = 2 * number_of_option_legs * fee_per_contract + 100 * exit_cost_per_share`. It is a conservative budget, not a claim that all positions incur exactly those charges. It must cover the investor's actual expected broker costs; stock commission and assignment fees must be reflected in an adequate exit reserve if applicable.

Put funding is `100*Kp + F`, without recycling premium. Stock strategies reserve `100*A + protective_put_cost + F`; short-call proceeds do not reduce this funding reservation. These are deliberately larger than some net cash debits. A candidate's `net_debit` includes stock purchase and signed option premium cash flows and can be negative for a short put.

For this restricted strategy set the worst terminal payoff occurs at S=0 or on the protective floor. The maximum loss is `max(0,-payoff(0))`. Covered-call/collar upside caps at the call strike; short-put upside is its premium less costs; protective puts have no finite maximum profit. Breakeven is the cost-adjusted root of the applicable linear region. Stress tables hold the entry fixed and vary terminal S.

The portfolio's sum of these individual maximum losses is a conservative expiration bound without assuming correlation diversification. It does not describe interim marks, liquidity during a crash, counterparty/settlement failures, taxes, errors in manually verified metadata, positions outside the allocation, or risk after protection expires. Do not confuse a loss budget with a stop order.

## Scenario distribution

Use `S_T = S_0 * exp((mu-sigma²/2)*T + sigma*sqrt(T)*Z)`, with `T=DTE/365` and 401 equally weighted normal-quantile midpoint scenarios. `mu` and `sigma` are user assumptions, not a fitted historical edge. The model uses spot midpoint for the starting state while entry costs use adverse bid/ask assumptions.

Expected P/L is the mean scenario payoff. Model profit probability is the fraction with positive P/L. The reported approximate 95% CVaR loss is the nonnegative loss corresponding to the mean of the worst 21 grid outcomes (~5.2%). Cash comparison is reserved capital times the user cash rate times T. The gate requires model expected P/L to exceed this comparison by `min_edge * reserved capital`. No annualized premium projection or delta-based probability is substituted.

Model outputs can fail during jumps, heavy tails and regime changes. Volatility sensitivity recomputes terminal-price outcomes; it is not an interim option revaluation. Actual IV and Greeks are descriptive fields only. No risk-neutral distribution is mislabeled as an empirical real-world probability.

## Validation boundary

The expiration evaluator uses frozen candidate entries plus independently supplied raw underlying expiration closes. It rejects reports entered at/after expiry and skips overlapping cohorts. It does not include actual exercise paths, interim trading, dividend flows or contract adjustments, so it must not be advertised as a validated American-option execution backtest. The initial event filter excludes known earnings/ex-dividend windows; unforeseen events remain possible.

Underlying history can describe stock returns but cannot recover executable past option quotes. For a later full backtest, obtain point-in-time historical chains/quotes, preserve delisted names and corporate actions, implement inventory/assignment/cash accounting, and freeze rule selection before an untouched validation window. Paper cohort results are evidence to inspect, not a promised edge.

## Primary documentation consulted

- [OIC cash-secured put](https://www.optionseducation.org/strategies/all-strategies/cash-secured-put): acquisition obligation, limited premium and substantial stock downside.
- [OIC covered call](https://www.optionseducation.org/strategies/all-strategies/covered-call-buy-write): stock coverage and upside cap.
- [OIC collar](https://prd-web.optionseducation.org/strategies/all-strategies/collar-protective-collar): same-expiration put/call protection and its horizon.
- [OIC protective put](https://prd-web.optionseducation.org/strategies/all-strategies/protective-put-married-put): stock plus insurance.
- [Alpaca option chain](https://docs.alpaca.markets/us/reference/optionchain): snapshots, pagination and OPRA versus indicative feeds.
- [Alpaca option contracts](https://docs.alpaca.markets/us/reference/get-options-contracts): metadata, explicit expiration bounds and pagination.
- [Alpaca stock quotes](https://docs.alpaca.markets/us/reference/stocklatestquotes-1): SIP, IEX and delayed feed distinction.
- [Alpaca stock quote-size change](https://docs.alpaca.markets/us/v1.1/changelog/marketdata-bid-and-ask-size-display-change): quote sizes are shares starting November 3, 2025, rather than round lots.
- [Alpaca historical option data](https://docs.alpaca.markets/us/docs/historical-option-data): limited history and indicative-data limitations.
- [Massive option chain snapshot](https://massive.com/docs/rest/options/snapshots/option-chain-snapshot): quote entitlement, real-time labels, Greeks and contract fields.
- [IBKR market-data subscriptions](https://www.interactivebrokers.com/docs/general/market-data-subscriptions/introduction): API entitlement requirements.
- [ib_async API](https://ib-api-reloaded.github.io/ib_async/api.html): read-only connection, disabled startup fetch, market data and event-loop usage.
- [FRED observations API](https://fred.stlouisfed.org/docs/api/fred/series_observations.html): dated economic/rate observations.
- [Tiingo documentation](https://www.tiingo.com/documentation/end-of-day): underlying end-of-day data.

API access and subscriptions can change. Use the local audit to verify current availability rather than relying on this document as an entitlement statement.
