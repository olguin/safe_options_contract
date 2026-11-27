# 04 · Long puts: bearish exposure and the building block of insurance

**Prerequisite:** lesson 03. **Time:** 60 minutes. **Objectives:** calculate a put's asymmetric payoff and compare bearish speculation with hedging.

A put gives its owner the right to sell 100 shares at strike $K$. Paying premium $p$ gives expiration profit

$$\mathrm{P/L}=100[\max(K-S_T,0)-p]-F.$$

The maximum loss is premium plus costs. Unlike a call's upside, a put's maximum intrinsic value is finite: a stock cannot fall below zero. The greatest expiration profit is therefore `100*(K-p)-F`, provided this is positive. Breakeven is `K-p-F/100` if that price is nonnegative. A sufficiently expensive put might have no profitable expiration region.

A standalone long put expresses a bearish view. A put combined with owned stock has a different purpose: it can offset some stock losses. You cannot describe the risk of a strategy by looking at one leg in isolation. Lesson 08 combines these pieces into insurance.

## Compute the downside payoff directly

The code uses the actual selected NVDA put reference, then varies a hypothetical expiration stock price. Notice that the premium is paid even if the stock never declines.
<!-- code -->
p = book['long_put']
l = p.legs[0]
table(leg_table(p), 'put_contract')
prices = np.array([0,.5*SPOT,.8*SPOT,l.strike,SPOT,1.3*SPOT])
manual = 100*(np.maximum(l.strike-prices,0)-l.premium)-p.costs
table(pd.DataFrame({'stock_at_expiry':prices,'put_PnL':manual}), 'put_scenarios')
assert np.allclose(manual,expiration_pnl(p,prices))
show(payoff_plot([p,book['long_call']],SPOT), 'put_and_call')
<!-- /code -->

## A falling stock is not sufficient

Just as a call must rise enough to recover its premium, a put must finish sufficiently below its strike to recover its premium. Buying a deep OTM put may appear cheap, but it needs a large decline before its expiration to pay off. Repeating small premium losses is a real cost, including for insurance.

The table compares puts across available strikes at one expiration. Every row is one contract and uses the same cost assumptions. Higher strikes usually cost more because the right to sell at a higher price is more valuable, but asynchronous historical transactions can violate that pattern. Such observations merit a data-quality review rather than a trading conclusion.
<!-- code -->
expiry = l.expiry
puts = chain[(chain.expiry==expiry)&(chain.type=='put')].copy()
examples = [Position(f'Put K={row.strike:g}',(from_row(row,1,SLIPPAGE),),fee=FEE) for _,row in puts.iterrows()]
table(comparison(examples), 'put_strike_comparison')
<!-- /code -->

## Exercise requires stock delivery

The put is a right to sell shares, not a cash-settled bet. If you hold 100 shares, exercising a put delivers them for strike × 100 in cash. If you do not own the shares, exercising may create a short stock position, or your broker may restrict exercise or liquidate the option. The simple expiration chart assumes an orderly realization of the option's intrinsic value; it does not execute that workflow.

Before expiration, the put may still have time value. Selling to close realizes its market value without deliberately initiating the stock delivery. Compare a closing sale with exercise after fees and spreads; do not assume intrinsic value is the whole price.
<!-- code -->
ITM_STOCK = .8*l.strike
print({'put_intrinsic_USD':100*max(l.strike-ITM_STOCK,0),
       'cash_received_on_exercise_USD':100*l.strike,
       'shares_delivered_on_exercise':100,
       'original_premium_USD':100*l.premium})
<!-- /code -->

## Exercise · Compare strike protection and price

Choose a second available put strike. Calculate both contracts' maximum losses and expiration breakevens. Which one costs more? Which has the higher breakeven? Is the lower premium automatically the better hedge for 100 shares bought at the observed stock reference?
<!-- code -->
SECOND_STRIKE = float(puts.strike.max())
q = Position('Alternative put',(from_row(choose(chain,'put',SECOND_STRIKE,expiry),1,SLIPPAGE),),fee=FEE)
table(comparison([p,q]), 'put_exercise')
assert np.isclose(float(expiration_pnl(p,0)),100*(l.strike-l.premium)-p.costs)
<!-- /code -->

<details><summary>Worked solution</summary>

Loss is premium plus costs for each standalone put. Its breakeven is strike minus premium minus per-share costs. A cheaper OTM put generally allows a larger initial stock decline before insurance pays, so premium alone is not a protection metric. The protection question requires adding the stock purchase, which we do in lesson 08.

</details>
