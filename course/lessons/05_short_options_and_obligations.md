# 05 · Selling options: premium today, an obligation tomorrow

**Prerequisites:** lessons 03–04. **Time:** 60–75 minutes. **Objectives:** distinguish opening and closing trades, calculate short-option risk, and explain assignment.

Selling to open creates a short option position. Buying to close removes it. Selling to close a previously purchased option is different: it disposes of an asset rather than opening an obligation. In code, a positive option quantity is long and a negative quantity is short. Every signed leg contributes its signed cash flow and signed payoff.

| Transaction | Position effect | Typical premium cash flow |
|---|---|---|
| Buy to open | Create/increase a long option | Pay |
| Sell to close | Reduce a long option | Receive |
| Sell to open | Create/increase a short option | Receive |
| Buy to close | Reduce a short option | Pay |

A short call obligates delivery of shares at the strike if assigned. Without covering shares, rising stock prices create an unbounded potential loss. A short put obligates buying shares at the strike; its stock-to-zero loss is large but finite. Brokers impose permissions and margin/funding requirements. In this lesson uncovered exposure is a mathematical risk demonstration; subsequent strategies show stock coverage, cash reservation, and protective legs.

## Derive the short payoffs

Ignoring different entry prices and costs, a long and short position in the same contract have opposite payoffs. With bid/ask friction and commissions, entering both sides loses money. A high premium received should never be displayed without the associated downside and funding obligation.
<!-- code -->
positions = [book['short_call'],book['short_put']]
table(pd.concat([leg_table(p).assign(strategy=p.name) for p in positions]), 'short_legs')
table(comparison(positions), 'short_risk')
show(payoff_plot(positions,SPOT), 'short_option_payoffs')
<!-- /code -->

## A finite plot cannot show an infinite loss

The short call's line slopes downward on the chart's right edge. Extending the axis keeps increasing the loss. The maximum-loss calculation uses the exact high-price slope, not the minimum of the plotted grid. The put's loss stops increasing when the stock reaches zero. A cash-secured put reserves the assignment cash; reservation does not remove that stock loss.

The maximum profit of a short option is its premium less costs. Receiving $200 while risking several thousand dollars can produce many small wins and an occasional large loss. **Win rate is not expected return.** A hypothetical nine wins of $100 and one loss of $1,500 produce a total loss despite a 90% win rate.
<!-- code -->
call = book['short_call']
put = book['short_put']
table(pd.DataFrame({'stock_at_expiry':[SPOT,2*SPOT,5*SPOT,10*SPOT],
                    'short_call_PnL':expiration_pnl(call,np.array([SPOT,2*SPOT,5*SPOT,10*SPOT]))}), 'unbounded_tail')
print('Short call maximum loss:',bounds(call)['max_loss'])
print('Illustrative 90% win-rate total:',9*100-1500)
assert np.isinf(bounds(call)['max_loss'])
<!-- /code -->

## American exercise and assignment

US listed stock options are generally American-style: holders can exercise before expiration. If assigned, a short seller must fulfill the contract. You do not get to refuse simply because you planned to keep the option open longer. Assignment risk often increases when a contract is deep ITM with little time value. Ex-dividend timing matters for short calls. A put holder may exercise early when financing considerations outweigh remaining time value.

An OTM short option is not a promise of no assignment. Holders control exercise decisions, and prices can change after regular trading ends. Your broker's deadlines and treatment of exercise-by-exception require current review. Lesson 16 expands these mechanics into cash/share ledgers.

## Exercise · Premium receipt versus profit

For the selected short put, set a terminal stock price 20% below its strike. Compute premium received, assignment cash, marked value of delivered stock, and total P/L. Why does the premium not fund the full assignment obligation?
<!-- code -->
l = put.legs[0]
TERMINAL = .8*l.strike
cash_received = 100*l.premium
assignment_cash = 100*l.strike
stock_value = 100*TERMINAL
manual_pnl = cash_received+stock_value-assignment_cash-put.costs
print({'premium_received':cash_received,'assignment_cash':assignment_cash,
       'stock_value_after_assignment':stock_value,'net_PnL':manual_pnl})
assert np.isclose(manual_pnl,expiration_pnl(put,TERMINAL))
<!-- /code -->

<details><summary>Worked solution</summary>

The obligation is strike × 100 even when the stock is worth much less. The premium reduces the economic loss but is typically a small part of the acquisition cost. A short call needs stock coverage or a protective option to bound its rising-price risk. Do not continue until you can explain why cash received and maximum profit are different from assignment funding.

</details>
