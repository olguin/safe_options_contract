# 07 · Cash-secured puts and the wheel's cash/share transitions

**Prerequisites:** lessons 05–06. **Time:** 75 minutes. **Objectives:** reserve assignment cash, compute acquisition economics, and model the wheel as a sequence of changing positions.

A cash-secured put sells one put and keeps sufficient cash to buy 100 shares at the strike if assigned. The put's P/L is identical to a short put; the difference is how the obligation is funded. Reserving cash removes the need to find the purchase money later, but it does not make the stock's downside small.

Premium less fees reduces the effective acquisition cost if assignment occurs. That is a useful accounting quantity, not a guarantee that the stock will recover to that price. Waiting for a stock to return to your cost basis can leave capital exposed for years. The strike should represent a purchase obligation you understand, not merely a way to maximize premium.

## Calculate the cash reservation

Our teaching reservation keeps the full strike × 100 plus the fee reserve. It does not reuse premium to support another obligation. A broker may display a different buying-power number; that does not change the contractual cash needed at assignment.
<!-- code -->
p=book['cash_put']; l=p.legs[0]
table(leg_table(p),'cash_put_leg')
reserve=100*l.strike+p.costs
effective_basis=l.strike-l.premium+p.costs/100
print({'assignment_cash':100*l.strike,'teaching_reservation':reserve,
       'effective_acquisition_cost_per_share':effective_basis})
show(payoff_plot([p,book['covered_call']],SPOT),'cash_put_vs_buy_write')
table(comparison([p,book['covered_call']]),'income_strategy_comparison')
<!-- /code -->

## The wheel is a state machine, not a guaranteed yield

The **wheel** commonly begins with cash plus a short put. If the put expires without assignment, cash remains and a later put may be considered. If assigned, the position becomes stock; a covered call may then be sold. If that call is assigned, the stock is sold and the account returns to cash. Every new option requires a new quote and a new decision.

| State | Event | New state |
|---|---|---|
| Cash + short put | Put expires unassigned | Cash |
| Cash + short put | Put assigned | 100 shares purchased at strike |
| 100 shares + short call | Call expires unassigned | 100 shares |
| 100 shares + short call | Call assigned | Shares sold at call strike; cash |

The wheel can spend a long time in the stock state during a decline. A covered call below the original acquisition price can crystallize a stock loss if assigned. A high call strike may earn little premium. Rolling a losing put or call closes an old position and opens a new one; it does not erase the old loss.

## Reconcile assignment using observed entry inputs

The next ledger uses today's captured put entry and a hypothetical expiration price below the strike. It assumes all ITM contracts are exercised and all OTM/ATM contracts expire; real assignment is not guaranteed. Cash changes and shares change separately. Marked equity combines them.
<!-- code -->
STARTING_CASH=100*l.strike+p.costs
TERMINAL=.85*l.strike
ledger=assignment_ledger(p,TERMINAL,STARTING_CASH)
table(ledger,'put_assignment_ledger')
assert np.isclose(ledger.iloc[-1].pnl,expiration_pnl(p,TERMINAL))
print('Shares after assumed assignment:',ledger.iloc[-1].shares)
<!-- /code -->

## Cash alternatives and repeated premium claims

Cash reserved for assignment has an opportunity cost. Depending on your broker and account, collateral may earn interest, earn less than a published Treasury rate, or earn nothing. We do not silently credit a yield. A comparison can show an explicit assumed cash return over the same horizon. Do not annualize one premium as though the same trade can be repeated risklessly 12 times.

Covered calls and cash-secured puts can have closely related payoffs at the **same strike and expiry**, after accounting for financing and dividends. The examples above use different strikes, so their curves are not a parity test. Lesson 09 examines a carefully labeled European model relationship.
<!-- code -->
CASH_YIELD=.03
DAYS=(date.fromisoformat(l.expiry)-AS_OF).days
print('Assumed cash comparison over this horizon:',reserve*CASH_YIELD*DAYS/365)
print('Put maximum premium profit after costs:',bounds(p)['max_profit'])
<!-- /code -->

## Exercise · Preserve the loss when changing states

After the put assignment, imagine valuing the acquired 100 shares at `TERMINAL`. Calculate the unrealized stock loss relative to the strike and show how the original premium offsets part of it. What additional data would be necessary to compute the result of the next covered call?
<!-- code -->
stock_loss=100*(TERMINAL-l.strike)
net=stock_loss+100*l.premium-p.costs
print({'stock_loss_since_assignment_basis':stock_loss,'premium_net_of_fees':100*l.premium-p.costs,'total':net})
assert np.isclose(net,ledger.iloc[-1].pnl)
<!-- /code -->

<details><summary>Worked solution</summary>

The total is stock loss plus premium minus costs. The next call needs its actual later quote, strike, expiry, and entry/exit costs; it cannot be priced using the old dataset and called a historical wheel result. The current notebook teaches a state transition and reconciles a single observed entry. It does not manufacture a multi-cycle return history.

</details>
