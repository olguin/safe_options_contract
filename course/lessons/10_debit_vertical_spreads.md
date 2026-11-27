# 10 · Debit spreads: reduce premium by capping the target

**Prerequisites:** lessons 03–05 and 09. **Time:** 75 minutes. **Objectives:** construct bull-call and bear-put verticals and calculate their widths, net debits, and bounded outcomes.

A **vertical spread** combines the same option type and expiration at different strikes. A **bull call debit spread** buys a lower-strike call and sells a higher-strike call. The short premium helps pay for the long call, but the profit stops increasing above the short strike. A **bear put debit spread** buys a higher-strike put and sells a lower-strike put; it benefits from a decline until the lower strike is reached.

For a properly priced one-by-one debit vertical with width $W$ and net debit $D$ per share, maximum loss is `100*D+F` and maximum profit is `100*(W-D)-F`. The bull-call breakeven is lower strike plus debit plus per-share fees. The bear-put breakeven is higher strike minus debit minus per-share fees. Those textbook relationships assume matching expirations and quantities.

Our legs come from actual observations, but historical trade closes may not represent simultaneous executable spread prices. A negative debit or a debit exceeding width is a data/execution issue to investigate, not a reason to advertise free money. The helper calculates the actual signed payoff rather than forcing textbook labels onto the inputs.

## Build both directional spreads

Inspect each bought and sold contract. The wider the strike gap, the greater the possible intrinsic value difference. The debit determines how much of that possible value you have already paid away.
<!-- code -->
positions=[book['bull_call'],book['bear_put']]
for p in positions:
    table(leg_table(p),p.name.replace(' ','_')+'_legs')
table(comparison(positions),'debit_spread_bounds')
show(payoff_plot(positions,SPOT),'debit_spread_shapes')
<!-- /code -->

## What did the short leg buy you?

Compare the bull spread with the standalone long call that has the same bought strike and expiry. Below both strikes, the smaller debit usually reduces the spread's premium loss. At a very high stock price, the long call keeps gaining while the spread reaches a plateau. The tradeoff is a lower entry cost for giving up gains beyond a chosen target.

The bear put spread makes the analogous bargain on the downside. The short lower-strike put gives away some crash payoff in exchange for lower insurance/speculation cost. That makes it different from an uncapped long put hedge.
<!-- code -->
show(payoff_plot([book['long_call'],book['bull_call']],SPOT),'call_vs_bull_spread')
rows=[]
for p in positions:
    width=abs(p.legs[0].strike-p.legs[1].strike)
    rows.append({'strategy':p.name,'width_per_share':width,'net_debit_per_share':p.debit/100,
                 'textbook_debit_between_zero_and_width':0<p.debit/100<width,
                 'maximum_intrinsic_difference_USD':100*width})
table(pd.DataFrame(rows),'spread_widths')
<!-- /code -->

## Bounded payoff is not a complete settlement plan

The short leg can be assigned early while the protective long remains open. A call-spread assignment can create short stock, and a put-spread assignment can require a stock purchase. The long leg has economic value, but it does not automatically settle the short leg's cash/share obligation at the same instant. At expiration near a strike, uncertain exercise can also leave stock exposure.

A multi-leg limit order expresses the desired **net** debit. Entering the legs separately exposes you to price movement and partial completion. This course reports leg assumptions for transparency; it does not guarantee the displayed combination can be filled. Before real use, verify order handling, fees, exercise deadlines, and the broker's funding treatment.

## Exercise · Width, cost, and maximum reward

Derive the bull-call spread's maximum profit and loss manually from its two legs. Check them against the generic payoff engine. Then change the long-leg premium upward by $0.10/share and predict the changes in both bounds.
<!-- code -->
from dataclasses import replace
p=book['bull_call']
width=p.legs[1].strike-p.legs[0].strike
manual_loss=p.debit+p.costs
manual_profit=100*width-p.debit-p.costs
print({'manual_max_loss':manual_loss,'manual_max_profit':manual_profit,'computed':bounds(p)})
assert np.isclose(bounds(p)['max_loss'],max(0,manual_loss))
assert np.isclose(bounds(p)['max_profit'],max(0,manual_profit))
q=replace(p,legs=(replace(p.legs[0],premium=p.legs[0].premium+.10),p.legs[1]))
table(comparison([p,replace(q,name='Spread with $10 more entry cost')]),'spread_cost_exercise')
<!-- /code -->

<details><summary>Worked solution</summary>

Paying $10 more reduces P/L by $10 at every terminal stock price. For a normal debit spread it raises maximum loss by $10 and reduces maximum profit by $10. Width × 100 limits the spread's intrinsic value, not its net profit. Its lower premium does not by itself tell you the expected return or chance of reaching the cap.

</details>
