# 02 · Read a real NVDA option chain

**Prerequisites:** lessons 00–01. **Time:** 60–75 minutes. **Objectives:** decode an option identifier, classify moneyness, understand bid/ask, and assess missing data.

An **option chain** groups contracts for the same underlying across expiration dates, strike prices, and call/put type. These are different instruments, not interchangeable quotes for one option. A contract identifier such as the one printed below encodes the root symbol, expiration, C/P type, and strike. The eight strike digits are scaled by 1,000, not by 100.

**Days to expiration (DTE)** here means calendar days from the dataset observation date. Replaying an old lesson preserves this original horizon; it does not make its contracts currently tradable. A call is **in the money (ITM)** when the stock exceeds its strike; a put is ITM when the stock is below its strike. At-the-money (ATM) informally means near the stock price. Out-of-the-money (OTM) means zero immediate exercise value. Being ITM says nothing about whether you recovered your purchase premium.

## Read one instrument carefully

The chain is deliberately sampled near the stock across several expirations to bound data requests. The table is not the complete universe of NVDA contracts. Open interest belongs to its own reported date and may be missing; it is not necessarily intraday data.
<!-- code -->
from safe_options.data import occ_parts
example = chain.iloc[len(chain)//2]
print('Contract:', example.symbol)
print('Decoded root, expiry, type, strike:', occ_parts(example.symbol))
view = chain.copy()
view['intrinsic_at_reference'] = np.where(view.type.eq('call'),
    np.maximum(SPOT-view.strike, 0), np.maximum(view.strike-SPOT, 0))
view['moneyness_label'] = np.where(view.intrinsic_at_reference > 0, 'ITM', 'OTM or exactly ATM')
view['reference_minus_intrinsic'] = view.reference_price-view.intrinsic_at_reference
table(view[['symbol','type','strike','expiry','dte','reference_price','bid','ask','volume',
            'open_interest','open_interest_date','moneyness_label','reference_minus_intrinsic']].head(25), 'chain_reading')
<!-- /code -->

## Intrinsic value and time value

A call's immediate exercise value per share is `max(S-K,0)`; a put's is `max(K-S,0)`. Premium in excess of intrinsic value is often called extrinsic or time value. It reflects remaining opportunities, volatility, interest, dividends, and exercise terms. For well-synchronized American equity option quotes, a materially negative extrinsic value calls for investigation.

Our daily transaction references may be asynchronous. An apparent negative extrinsic value can arise because the option last traded earlier than the stock close. Do not “repair” it by altering prices. Flag it, investigate, and avoid claiming arbitrage from stale observations. Model-implied volatility may also be undefined for such an input.
<!-- code -->
fig, ax = plt.subplots(figsize=(10, 5))
for (expiry, kind), rows in view.groupby(['expiry','type']):
    ax.scatter(rows.strike, rows.reference_price, s=20, label=f'{expiry} {kind}')
ax.axvline(SPOT, color='black', ls=':')
ax.set(xlabel='Strike (USD)', ylabel='Observed option reference (USD/share)', title='Prices across strikes and expirations')
ax.legend(fontsize=7, ncol=2)
show(fig, 'chain_map')
print('Negative reference-minus-intrinsic observations:', int((view.reference_minus_intrinsic < -0.01).sum()))
<!-- /code -->

## Bid, ask, last trade, volume, and open interest

The **bid** is the displayed buying price; the **ask** is the displayed selling price. The **spread** is ask minus bid. A midpoint is a convenient reference, not a guaranteed execution. Volume counts contracts traded during a period; open interest counts outstanding contracts after clearing. Neither establishes the size you can execute right now.

Live exercises assume buying at ask and selling at bid, then add adverse slippage. Historical exercises use the observed transaction close with an explicit adverse slippage assumption, since actual bid/ask is absent. The second calculation is a learning scenario, not a reconstruction of executable historical entry costs. The code keeps missing fields missing.
<!-- code -->
quality = pd.DataFrame({
    'field': ['bid','ask','volume','open_interest','observed_at'],
    'available': [chain[x].notna().sum() for x in ['bid','ask','volume','open_interest','observed_at']],
    'total': len(chain)})
table(quality, 'data_completeness')
table(chain.groupby('expiry').agg(contracts=('symbol','count'),
      minimum_DTE=('dte','min'), min_strike=('strike','min'), max_strike=('strike','max')), 'expiration_coverage')
<!-- /code -->

## Exercise · A low premium can be expensive

Pick a call and a put at the same expiry near `SPOT`. Calculate intrinsic value and premium paid for two contracts of each. Explain why a $0.10 spread on a $0.20 midpoint is a much larger relative friction than the same $0.10 spread on a $10 midpoint. Does high open interest solve stale timestamps?
<!-- code -->
EXPIRY = book['long_call'].legs[0].expiry
chosen = [choose(chain, kind, SPOT, EXPIRY) for kind in ['call','put']]
answer = pd.DataFrame([{'type': row.type, 'strike': row.strike,
    'intrinsic': float(intrinsic(row.type,row.strike,SPOT)),
    'two_contract_reference_premium': 200*row.reference_price} for row in chosen])
table(answer, 'exercise_chain')
print('Relative spreads:', .10/.20, .10/10)
<!-- /code -->

<details><summary>Worked solution</summary>

The relative spreads are 50% and 1%. Small dollar premiums can face enormous percentage friction. Open interest helps describe activity but does not validate timestamp freshness, bid/ask availability, deliverables, or available size. An ITM put can still lose money after paying a high premium. Describe all those dimensions before deciding that a contract is “cheap.”

</details>
