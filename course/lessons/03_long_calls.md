# 03 · Long calls: buying upside with an expiration date

**Prerequisites:** lessons 00–02. **Time:** 60 minutes. **Objectives:** calculate a call's payoff, profit, breakeven, and loss limit; explain why a correct directional view can still lose money.

A long call gives you the right to buy 100 shares at strike $K$. You pay premium $c$ per share. At expiration, its value is $100\max(S_T-K,0)$, where $S_T$ is the stock price then. Your profit subtracts the premium and costs:

$$\mathrm{P/L}=100[\max(S_T-K,0)-c]-F.$$

$F$ is a dollar fee reserve for the whole position. The helper reserves opening and potential closing option commissions; it is not a statement of your broker's actual charges. The minimum P/L is `-100*c-F`. The upside has no finite contractual cap because stock prices have no fixed upper bound. This does not mean extremely large gains are likely.

**Breakeven at expiration** is $K+c+F/100$. It is above the strike: merely being ITM is not enough. Before expiration, a call can have time value, so this breakeven is not an early-exit rule.

## Trace one purchased call

The chosen contract is near the stock reference, at an available expiration near 30 days. It is an illustration, not a ranking recommendation. Inspect the exact strike, date, and premium basis rather than assuming the strike equals the stock price.
<!-- code -->
p = book['long_call']
l = p.legs[0]
table(leg_table(p), 'long_call_contract')
call_breakeven = l.strike+l.premium+p.costs/100
print('Expiration breakeven:', call_breakeven, '| maximum loss:', 100*l.premium+p.costs)
terminal_prices = np.array([0, .8*SPOT, l.strike, (l.strike+call_breakeven)/2, call_breakeven, 1.25*SPOT])
manual = 100*(np.maximum(terminal_prices-l.strike,0)-l.premium)-p.costs
table(pd.DataFrame({'terminal_stock':terminal_prices, 'intrinsic_per_contract':100*np.maximum(terminal_prices-l.strike,0),
                    'profit_after_costs':manual}), 'call_scenarios')
assert np.allclose(manual, expiration_pnl(p,terminal_prices))
<!-- /code -->

## Compare owning shares with owning the right to buy them

A one-call comparison with 100 shares compares deliverable units, not equal initial capital or equal delta. The call commits less cash but that money can fall to zero. The stock can also fall sharply, but it does not need to rise by a specific date to avoid contractual expiration. The chart uses one position of each and includes the call's fees.
<!-- code -->
show(payoff_plot([p,book['stock']], SPOT), 'call_vs_stock')
table(comparison([p,book['stock']]), 'call_stock_comparison')
<!-- /code -->

## Leverage changes the denominator

A return on option premium divides P/L by premium paid; a return on the student's total cash divides by their whole allocation. Those are different questions. A 100% option gain need not double your account. Conversely, buying enough calls to use the entire cost of 100 shares changes the position into many contracts, multiplying the risk of losing that entire premium allocation.

A long option's premium cap describes the contract position. If you exercise the call and keep the resulting shares, you have changed the position and added stock risk. Brokers may sell positions or prevent exercise when funding is insufficient. Selling to close a valuable long call often preserves remaining time value better than exercising it; compare actual quotes and circumstances.
<!-- code -->
CAPITAL = 10000
scenario = 1.15*SPOT
pnl = float(expiration_pnl(p,scenario))
table(pd.Series({'one_call_PnL':pnl, 'return_on_call_cost':pnl/(p.debit+p.costs),
                 'return_on_total_illustrative_capital':pnl/CAPITAL,
                 'cash_needed_to_exercise_one_call':100*l.strike}).to_frame('value'), 'return_denominators')
<!-- /code -->

## Exercise · Up, ITM, and still losing

Find a stock price above the strike but below the breakeven. Verify that the call has positive intrinsic value and negative profit. Then change the slippage assumption by +$0.10/share for the purchase and predict the effect on the breakeven.
<!-- code -->
from dataclasses import replace
TEST_PRICE = (l.strike+call_breakeven)/2
more_expensive = replace(p, legs=(replace(l,premium=l.premium+.10),))
print('Intrinsic:', float(intrinsic('call',l.strike,TEST_PRICE)), 'P/L:', float(expiration_pnl(p,TEST_PRICE)))
print('New breakevens:', bounds(more_expensive)['breakevens'])
assert float(expiration_pnl(p,TEST_PRICE)) < 0
assert np.isclose(bounds(more_expensive)['breakevens'][0]-call_breakeven,.10,atol=1e-5)
<!-- /code -->

<details><summary>Worked solution</summary>

Any price strictly between strike and breakeven has positive exercise value but a loss after premium and fees. Paying $0.10 more per option share raises cost by $10 per contract and raises the expiration breakeven by $0.10. To explain a long call adequately, state the direction, magnitude, deadline, maximum premium loss, and the funding needed if exercised.

</details>
