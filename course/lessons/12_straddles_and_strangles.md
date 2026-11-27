# 12 · Straddles and strangles: buy movement, pay for two options

**Prerequisites:** lessons 03–05 and 09–11. **Time:** 75 minutes. **Objectives:** construct long volatility strategies and distinguish being right about movement from earning a profit.

A **long straddle** buys a call and a put at the same strike and expiry. At expiration, one of them has intrinsic value when the stock differs from the strike. A **long strangle** buys a lower-strike put and a higher-strike call at the same expiry. It typically costs less but has a wider region where both options expire worthless.

For straddle total premium $D$ per share, expiration breakevens are `K-D-F/100` and `K+D+F/100`, when the lower one is nonnegative. For a strangle, use the put strike minus total cost and the call strike plus total cost. Maximum loss is the combined premium and costs. The right tail has unbounded potential profit; the left tail is bounded because stock cannot fall below zero.

These positions express a view that movement or changes in option valuation will justify what was paid. “I do not know the direction” is insufficient by itself. If everyone expects a large earnings move, both options may already be expensive. After the event, implied volatility can fall and reduce their value even if the stock moves.

## Read the two-sided payoff

Both legs are purchased; there is no short-option premium funding the entry. Each leg still has its own spread and fees. Mark the observed stock reference and compare it with both expiration breakevens.
<!-- code -->
positions=[book['straddle'],book['strangle']]
for p in positions:
    table(leg_table(p),p.name.replace(' ','_')+'_legs')
table(comparison(positions),'long_volatility_bounds')
show(payoff_plot(positions,SPOT),'straddle_strangle')
<!-- /code -->

## Compare distance to breakeven

The breakeven moves below are expiration thresholds after the entry premium and cost assumptions. They are not a market-implied confidence interval. A rough “expected move” sometimes quoted from ATM premiums also depends on conventions and should not be treated as a guaranteed range or probability statement.

Historical transaction closes of the two legs might have occurred at different times. A low combined cost derived from those observations may never have been simultaneously available. Preserve that limitation when explaining the results.
<!-- code -->
rows=[]
for p in positions:
    roots=bounds(p)['breakevens']
    rows.extend({'strategy':p.name,'breakeven_stock':r,'move_from_reference':r/SPOT-1} for r in roots)
table(pd.DataFrame(rows),'movement_required')
<!-- /code -->

## What if you sold both options instead?

A short straddle sells the same call and put. It collects premium but has an unbounded rising-price loss and a large falling-price loss. A short strangle has a similar tail problem beyond its strikes. The next lesson's iron condor adds purchased wings to constrain those expiration tails. Here we use the uncovered short version only to understand what risk the long buyer transfers.
<!-- code -->
long=book['straddle']
short=Position('Short straddle — risk demonstration',
    tuple(from_row(choose(chain,l.kind,l.strike,l.expiry),-1,SLIPPAGE) for l in long.legs),fee=FEE)
show(payoff_plot([long,short],SPOT),'long_vs_short_straddle')
print('Uncovered short straddle maximum loss:',bounds(short)['max_loss'])
assert np.isinf(bounds(short)['max_loss'])
<!-- /code -->

## Exercise · A large move relative to what?

Choose a 5%, 10%, or 20% expiration move, in both directions. Calculate both long strategies' P/L. Determine whether the positive or negative move needs to be larger to break even relative to the observed stock price. The straddle strike may not equal that observed price exactly.
<!-- code -->
MOVE=.10
scenarios=SPOT*np.array([1-MOVE,1,1+MOVE])
table(pd.DataFrame({'stock':scenarios,**{p.name:expiration_pnl(p,scenarios) for p in positions}}),'movement_exercise')
for p in positions:
    assert np.isclose(bounds(p)['max_loss'],p.debit+p.costs)
<!-- /code -->

<details><summary>Worked solution</summary>

Compare the moves with each strategy's computed breakevens, not with an arbitrary label such as “big move.” The strangle can be cheaper yet need more movement because of its separated strikes. The next lesson changes time and volatility before expiration to show why even a move toward an eventual profitable region may coincide with an interim loss.

</details>
