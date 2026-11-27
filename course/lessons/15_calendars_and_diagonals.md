# 15 · Calendars and diagonals: value every leg on the same date

**Prerequisites:** lessons 09–14. **Time:** 90 minutes. **Objectives:** work with mixed expirations, choose a common valuation horizon, and explain the limits of a payoff diagram for a calendar.

A **long call calendar** sells a near-term call and buys a later call at the same strike. A **call diagonal** also changes the strike. The long option still has time remaining when the short option expires. Therefore, subtracting the two options' intrinsic values as if both expired on that date is wrong.

We value both legs at the **near expiration**. The short's value is then intrinsic; the long's remaining value must come from an actual market quote or a model. We use a BSM benchmark and vary the assumed volatility to show model sensitivity. It is not the same as an exact contractual expiration bound. A simple “maximum loss = debit” claim is not a complete description of American assignment, stock inventory, and subsequent position management.

A longer-dated call is sometimes marketed as a replacement for the 100 shares in a covered call. It is not those shares. If the short call is assigned, you may need to deliver stock and finance or manage a short-stock position. Exercising the long call consumes its remaining time value and requires its own strike cash. A diagonal needs explicit handling of those obligations.

## Require actual matching observations

This notebook needs two observed expirations sharing the required strike. If the data sample lacks them, request a broader capture; the lesson does not fabricate a missing long leg. The default course capture samples several expirations for this reason.
<!-- code -->
assert 'calendar' in book, 'No common observed strike across expirations; broaden the capture before running this lesson.'
positions=[book['calendar']]
if 'diagonal' in book: positions.append(book['diagonal'])
for p in positions: table(leg_table(p),p.name.replace(' ','_')+'_legs')
near=min(l.expiry for l in positions[0].legs)
far=max(l.expiry for l in positions[0].legs)
print('Common valuation horizon:',near,'| long option expiry:',far)
print('Remaining long-option days:',(date.fromisoformat(far)-date.fromisoformat(near)).days)
<!-- /code -->

## Compare model values at the near expiry

The plot holds the observed entry premiums fixed. Every curve assumes a different volatility at the near expiry for the still-live long option. The short leg has zero remaining time at that horizon. The chart is a conditional model value, not a future observed quote and not a guaranteed maximum-profit map.

The plotted range is finite and cannot establish global calendar risk. Notice that an apparently attractive peak can change substantially when the long leg's volatility changes. Calendar P/L depends on the relative pricing of maturities, not merely on the calendar date passing.
<!-- code -->
RATE=.04
p=positions[0]
grid=np.linspace(.65*SPOT,1.4*SPOT,250)
fig,ax=plt.subplots(figsize=(10,5))
for vol in [.25,.45,.65]:
    ax.plot(grid,horizon_pnl(p,grid,near,RATE,vol),label=f'Long-leg assumed IV {vol:.0%}')
ax.axhline(0,color='black',lw=.8); ax.axvline(SPOT,color='gray',ls=':')
ax.set(xlabel='Stock price at near expiration (USD)',ylabel='MODEL P/L (USD)',title='Calendar at near expiry; long option retains time value')
ax.legend(); show(fig,'calendar_horizon')
<!-- /code -->

## What happens the following day?

After the near expiry, the portfolio state depends on assignment and stock management. A long-only later call is one possible remaining position; long call plus short stock is another. We refuse to value a horizon after a leg has expired without an explicit cash/share ledger. Otherwise the code would silently forget an assignment obligation.

The generic expiration payoff function also rejects mixed expirations. This deliberate error is part of the lesson: choosing the valuation date is as fundamental as choosing the strike. Do not catch that error and substitute zero for the missing value.
<!-- code -->
try:
    expiration_pnl(p,[SPOT])
except ValueError as exc:
    print('Expected model-boundary message:',exc)
scenarios=np.array([.85*SPOT,SPOT,1.15*SPOT])
table(pd.DataFrame({'stock_at_near_expiry':scenarios,**{p.name:horizon_pnl(p,scenarios,near,RATE,.45) for p in positions}}),'maturity_scenarios')
<!-- /code -->

## Exercise · Measure the value that intrinsic-only accounting loses

At the near-expiry stock scenario closest to the common strike, calculate the long leg's model value and intrinsic value. Their difference is remaining model time value. Then change assumed volatility and compare. Explain why a profitable model peak is not a limit order you can place today.
<!-- code -->
long=next(l for l in p.legs if l.quantity>0)
S=long.strike
remaining=(date.fromisoformat(long.expiry)-date.fromisoformat(near)).days/365
for vol in [.25,.65]:
    model=bsm(long.kind,S,long.strike,remaining,RATE,vol)
    exercise_value=float(intrinsic(long.kind,long.strike,S))
    print({'assumed_IV':vol,'long_model_value_per_share':model,'intrinsic':exercise_value,'time_value':model-exercise_value})
<!-- /code -->

<details><summary>Worked solution</summary>

At the long call's strike, intrinsic value is zero but remaining time gives the call positive model value. Higher volatility generally increases that value. The peak assumes a future stock price and future volatility, and it omits uncertain execution and American exercise effects. Model valuation is useful for conditional reasoning, but it is not a quote or an investment guarantee.

</details>
