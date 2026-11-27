# 01 · Understand the stock before adding options

**Prerequisite:** lesson 00. **Time:** 60 minutes. **Objectives:** calculate returns, compounding, drawdown, and realized volatility; distinguish raw and adjusted prices.

An option strategy is a position in a changing business risk, not just a diagram. Before adding a call or put, study the stock itself. We download real daily NVDA prices. A daily close is a session observation, not a promise that you could trade any size at that price.

The simple return from yesterday's price $P_{t-1}$ to today's $P_t$ is $P_t/P_{t-1}-1$. A return of `0.02` means 2%. Two returns compound by multiplication: `(1+r1)*(1+r2)-1`. A +10% return followed by −10% leaves 99% of the starting value. Log returns, `log(Pt/Pt_1)`, add through time and are useful in volatility calculations.

**Raw close** describes the contemporaneous dollar stock price and is the relevant unit for comparing an option's strike with the stock. **Adjusted close** removes mechanical discontinuities such as splits and includes the provider's dividend adjustments. It is more useful for a continuous return series. Do not compare a historical option strike with a backward-adjusted stock price as if both were in the same units.

## Inspect prices and returns

Use the provider's adjusted series only when it actually exists. We do not silently substitute raw prices and call the result adjusted. The first missing return is expected because there is no preceding observation within the sample.
<!-- code -->
history = pd.DataFrame(bundle['stock_history']).set_index('date')
history.index = pd.to_datetime(history.index)
assert history.adjusted_close.notna().all(), 'Adjusted history unavailable; resolve data before interpreting returns.'
prices = history.adjusted_close.astype(float)
returns = prices.pct_change()
logs = np.log(prices).diff()
table(pd.DataFrame({'raw_close': history.close, 'adjusted_close': prices,
                    'simple_return': returns, 'log_return': logs}).tail(12), 'stock_returns')
<!-- /code -->

## Drawdown and volatility answer different questions

**Drawdown** is the percentage decline from the highest prior value in this sample: `P / P.cummax() - 1`. A −30% drawdown needs a subsequent rise of about 42.9% just to return to the previous peak. The sample start matters because the earlier peak may be outside our data.

**Realized volatility** measures dispersion of past returns. We calculate a trailing 20-session standard deviation of daily log returns and multiply by `sqrt(252)` to express an annualized scale. That scaling assumes comparable independent daily increments; it does not make volatility a forecast. Volatility ignores whether moves were welcome, whereas a drawdown measures a loss from a past peak.
<!-- code -->
drawdown = prices / prices.cummax() - 1
rv = logs.rolling(20).std() * np.sqrt(252)
fig, axes = plt.subplots(3, 1, figsize=(10, 9), sharex=True)
axes[0].plot(prices); axes[0].set(ylabel='Adjusted close (USD)', title='Observed NVDA history')
axes[1].fill_between(drawdown.index, drawdown.to_numpy()*100, 0, alpha=.4)
axes[1].set(ylabel='Drawdown (%)')
axes[2].plot(rv*100); axes[2].set(ylabel='20-session volatility (% annualized)')
fig.tight_layout()
show(fig, 'stock_history_risk')
<!-- /code -->

## The distribution includes uncomfortable days

A histogram describes the observed sample, including its tails. It does not guarantee that a worse day cannot happen. A call seller faces the right tail; a shareholder or put seller faces the left tail. NVDA alone cannot teach cross-company diversification: ten NVDA option positions still depend heavily on one company.
<!-- code -->
fig, ax = plt.subplots(figsize=(9, 4))
ax.hist(returns.dropna()*100, bins=45, edgecolor='white')
ax.set(xlabel='Observed daily return (%)', ylabel='Number of sessions', title='Past frequency is not future probability')
show(fig, 'return_histogram')
table(pd.Series({'observations': len(prices), 'sample_total_return': prices.iloc[-1]/prices.iloc[0]-1,
                 'sample_worst_drawdown': drawdown.min(), 'worst_daily_return': returns.min(),
                 'latest_trailing_volatility': rv.iloc[-1]}).to_frame('value'), 'history_summary')
<!-- /code -->

## Exercise · Recovery is asymmetric

Choose a drawdown magnitude below. Derive the gain needed to recover from it. Then compare the most recent 20-session volatility with the sample's median rolling volatility. Which number could you legitimately label “NVDA's volatility next month”?
<!-- code -->
LOSS = 0.30  # try 0.10, 0.30, 0.50
recovery = 1/(1-LOSS)-1
print(f'A {LOSS:.0%} loss needs a {recovery:.2%} recovery.')
print('Latest and median rolling vol:', rv.iloc[-1], rv.median())
assert np.isclose((1-LOSS)*(1+recovery), 1)
<!-- /code -->

<details><summary>Worked solution</summary>

The recovery is `LOSS/(1-LOSS)`. A 50% loss needs a 100% gain. Both volatility values summarize observed data; neither is automatically a future forecast. The next lessons use historical volatility as context and explicitly selected model volatility as an assumption. Avoid a claim about future risk merely because a chart is precise.

</details>
