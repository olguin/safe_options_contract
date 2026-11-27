# 08 · Protective puts and collars: design an expiration floor

**Prerequisites:** lessons 04 and 06–07. **Time:** 75 minutes. **Objectives:** calculate insurance cost, floors, caps, and the tradeoff between loss protection and retained upside.

A **protective put** holds 100 shares and buys one put. At expiration below the put strike, each further dollar of stock loss is offset by a dollar of put intrinsic value per share. Above the strike, the stock participates in gains while the premium remains a cost. The put behaves like insurance with a deductible: the distance between stock entry and strike is loss you still bear.

A **collar** adds a short call to help fund that put. The premium received reduces net insurance cost, but the call caps gains. “Zero-cost collar” usually refers only to approximate net option premium. It does not mean free stock, zero trading costs, or zero risk. The floor and cap apply to matched quantities, standard deliverables, and intact contracts at a shared expiration.

For a protective put, maximum expiration loss is `100*(S0+put_premium-Kput)+F` when positive. For a collar subtract the short call premium from that expression. The cap is `100*(Kcall-S0-put_premium+call_premium)-F`. The general helper verifies these piecewise-linear bounds including all entry assumptions.

## Compare stock, insurance, and a collar

These positions use the same share entry and available near-term NVDA legs. Each is one 100-share package. The table keeps total entry debit separate from maximum loss. Protection can make the loss limit small while still tying up substantial cash in shares.
<!-- code -->
positions=[book['stock'],book['protective_put'],book['collar']]
table(comparison(positions),'hedge_bounds')
for p in positions[1:]:
    table(leg_table(p),p.name.replace(' ','_')+'_legs')
show(payoff_plot(positions,SPOT),'insurance_floor_and_cap')
<!-- /code -->

## What the flat left tail means—and when it ends

The chart's flat left side shows a contractual expiration floor under the model assumptions. It does not say that the account's daily marked value cannot fluctuate. Bid/ask spreads, early assignment, handling costs, after-hours movement, and contract adjustments can matter. The floor also expires. Keeping the shares after the put disappears changes the strategy back to unprotected stock unless you obtain new protection.

Protection on NVDA shares is specific to NVDA. Buying a put on a different stock or ETF adds basis risk: its payoff may not offset the stock you actually own. We keep identical underlyings and quantities in this course to isolate the basic idea.
<!-- code -->
shocks=np.array([0,.5,.7,.9,1.,1.1,1.3,1.6])
stress=pd.DataFrame({p.name:expiration_pnl(p,SPOT*shocks) for p in positions},index=shocks-1)
stress.index.name='stock_return_at_expiration'
table(stress,'hedge_stress')
print('Reserved funding:',{p.name:funding(p) for p in positions})
<!-- /code -->

## Insurance choices must match the question

A higher put strike generally offers a tighter floor at a higher premium. A lower short-call strike generally helps finance the hedge but sacrifices more upside. Shorter expirations require more frequent decisions; longer protection often costs more dollars and has different volatility sensitivity. None of those choices is universally smartest.

Write a concrete objective before comparing collars: for example, “I want to hold 100 shares for this horizon and limit the modeled expiration loss to a chosen dollar amount.” This is different from maximizing premium or targeting a monthly payout. If no available position fits both the cash and loss budget, zero positions is an acceptable answer.

## Exercise · Fit a loss budget without hiding funding

For an illustrative $50,000 allocation and a 2% loss allowance, check whether one protective put package or one collar fits the loss allowance. Also require the cash reservation to be at most 50% of capital. Vary the loss allowance and explain which constraint binds.
<!-- code -->
CAPITAL=50000
RISK_FRACTION=.02
ALLOCATION_FRACTION=.50
rows=[]
for p in positions[1:]:
    rows.append({'strategy':p.name,'one_package_loss':bounds(p)['max_loss'],'funding':funding(p),
                 'whole_packages':size_position(p,CAPITAL,RISK_FRACTION,ALLOCATION_FRACTION)})
table(pd.DataFrame(rows),'hedge_sizing_exercise')
<!-- /code -->

<details><summary>Worked solution</summary>

The count is the smaller whole-number limit from the loss budget and the funding budget. Premium financing can reduce a collar's modeled loss, but the share purchase still requires funding. The constraints can legitimately yield zero packages. State the date when protection ends and the plan needed to reassess it; “buy insurance once” is not a continuing stock risk policy.

</details>
