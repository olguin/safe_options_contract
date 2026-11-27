# 16 · Execution, assignment, expiration, and rolling

**Prerequisites:** lessons 05–15. **Time:** 90 minutes. **Objectives:** reconcile stock/cash changes, model closing friction, and treat a roll as two transactions.

A payoff chart is incomplete operational knowledge. Before a real position, you need to know the precise contract, quantity, deliverable, order direction, total debit/credit, and possible cash/share obligations. A **limit order** states a price limit; it does not guarantee a fill. A multi-leg limit order specifies a net combination price, while independent leg orders can create temporary unintended exposure.

For a long option, a closing sale uses the available bid; for a short option, closing requires buying at the available ask. Historical last trades do not supply those exit quotes. A model exit price also omits execution friction. Add fees and slippage explicitly rather than assuming that an attractive midpoint is available for every leg.

US stock options can exercise before expiration. Exercise-by-exception is an administrative process with holder exceptions and broker-specific deadlines. Near a strike, **pin risk** refers to uncertainty about assignment and the remaining stock exposure. After-hours moves can change exercise choices. An apparently bounded spread can leave an unhedged stock position when one leg exercises and another does not.

## Follow physical assignment in dollars and shares

We use an explicit scenario: all ITM options exercise, OTM/ATM expire, and stock is marked at the stated terminal price. Fees are reserved at entry once. The ledger reconciles terminal equity with the earlier payoff equations. This is an accounting scenario, not an assignment probability model.
<!-- code -->
p=book['covered_call']
short=p.legs[0]
STARTING_CASH=50000
TERMINAL=1.1*max(SPOT,short.strike)
ledger=assignment_ledger(p,TERMINAL,STARTING_CASH)
table(ledger,'covered_call_assignment')
assert np.isclose(ledger.iloc[-1].pnl,expiration_pnl(p,TERMINAL))
fig,axes=plt.subplots(1,2,figsize=(11,4))
axes[0].bar(range(len(ledger)),ledger.cash); axes[0].set(title='Cash through assumed events',ylabel='USD',xlabel='Ledger row')
axes[1].step(range(len(ledger)),ledger.shares,where='mid'); axes[1].set(title='Share inventory',ylabel='Shares',xlabel='Ledger row')
fig.tight_layout(); show(fig,'assignment_cash_shares')
<!-- /code -->

## A spread's gross obligation can dwarf its net risk

The bull-put spread below may temporarily require payment of short strike × 100 even though its long put limits the modeled combined economic loss. Brokers can liquidate positions or impose requirements when obligations exceed available resources. A protective leg's value does not guarantee automatic or simultaneous exercise.

The table assumes a full ITM expiration scenario for accounting. It cannot model an overnight one-leg assignment path. Look at intermediate cash as well as terminal equity; a negative cash balance would need funding even if the final economic loss is small.
<!-- code -->
spread=book['bull_put']
LOW_STOCK=min(l.strike for l in spread.legs)*.9
small_cash=funding(spread)
table(assignment_ledger(spread,LOW_STOCK,small_cash),'spread_assignment_scenario')
print('Modeled loss reservation:',small_cash)
print('Short put gross purchase obligation:',100*next(l.strike for l in spread.legs if l.quantity<0))
<!-- /code -->

## Rolling does not erase the old trade

A roll buys back a short option and sells a different option, or closes and replaces a long position. The old realized P/L belongs in the ledger even if the replacement produces a net credit. A later expiry buys time by accepting a new exposure and sometimes a different strike. It can increase total risk or prolong a losing stock commitment.

The next example deliberately labels a hypothetical buyback price, because we have no future quote for the original contract. The replacement's price comes from another currently observed expiry, so this is a cash-flow illustration, not a historical roll. The net roll credit must not be reported as lifetime profit.
<!-- code -->
old=book['cash_put'].legs[0]
HYPOTHETICAL_BUYBACK=old.premium*1.5
later=chain[(chain.type=='put')&(chain.expiry>old.expiry)]
assert len(later), 'Need a later observed expiration for the roll illustration.'
newrow=later.iloc[(later.strike-old.strike).abs().argsort().iloc[0]]
new=from_row(newrow,-1,SLIPPAGE)
old_realized=100*(old.premium-HYPOTHETICAL_BUYBACK)-2*FEE
roll_cash=100*(new.premium-HYPOTHETICAL_BUYBACK)-2*FEE
print({'old_trade_realized_PnL':old_realized,'cash_from_close_plus_new_open':roll_cash,
       'new_short_premium_liability_reference':100*new.premium,'new_expiry':new.expiry})
<!-- /code -->

## Exercise · Closing cost sensitivity

Imagine closing the observed bull-call spread before expiry at the same reference values as entry, but with additional total exit slippage of $0.05/share on every option contract. How much worse is the P/L? What changes if you hold ten spreads? Then explain why “roll for a credit” is not enough information to judge whether the old trade lost money.
<!-- code -->
p=book['bull_call']
EXIT_SLIPPAGE=.05
SPREAD_COUNT=10
extra_cost=100*EXIT_SLIPPAGE*sum(abs(l.quantity) for l in p.legs)
print({'extra_cost_one_spread':extra_cost,'extra_cost_all_spreads':SPREAD_COUNT*extra_cost})
assert np.isclose(extra_cost,10)
<!-- /code -->

<details><summary>Worked solution</summary>

Two contracts incur $5 each, so the extra cost is $10 per spread and $100 for ten spreads. The roll credit mixes the cash cost of closing with a new premium liability; the old realized P/L requires its original entry premium and fees. Before using options operationally, review your broker's current exercise deadlines, fees, deliverable details, and liquidation practices rather than relying on an educational diagram.

</details>
