# 11 · Credit spreads: limit a short option's tail

**Prerequisites:** lessons 05 and 10. **Time:** 75 minutes. **Objectives:** construct bull-put and bear-call credit spreads, explain collateral versus loss, and test the premium/width relationship.

A **bull put credit spread** sells a higher-strike put and buys a lower-strike put at the same expiry. It benefits when the stock remains above the short strike. A **bear call credit spread** sells a lower-strike call and buys a higher-strike call. It benefits when the stock remains below the short strike. The purchased leg limits the short option's intrinsic loss beyond its strike.

For width $W$ and credit $C$ per share, maximum profit is `100*C-F`; maximum loss is `100*(W-C)+F`. A larger credit is not necessarily a better trade: it may reflect a closer short strike, greater event risk, wider spreads, or stale observations. For a standard quote combination, credit should generally be between zero and width before costs. Investigate violations.

The protection changes the payoff slope beyond the long strike. It does not prevent early assignment of the short option. Buying a spread with a $500 theoretical loss limit does not guarantee every temporary cash requirement will be $500 or less.

## Observe the credit and protective width

The entry-debit column is negative when the position receives a net credit. Fees reduce that receipt. We continue to display one complete spread and common expiration.
<!-- code -->
positions=[book['bull_put'],book['bear_call']]
for p in positions:
    table(leg_table(p),p.name.replace(' ','_')+'_legs')
table(comparison(positions),'credit_spread_bounds')
show(payoff_plot(positions,SPOT),'credit_spread_shapes')
<!-- /code -->

## Compare a short put with a protective wing

The bull put spread buys insurance against the short put's far-left tail. That protection costs premium and reduces maximum profit. The chart makes the change visible without a model of future probabilities: one payoff continues falling toward zero stock price, while the spread reaches its loss plateau.

A small width can make a spread affordable, but trading more spreads can recreate a large total loss. Capital efficiency can encourage leverage. Always state the number of spreads, total maximum modeled loss, and gross assignment exposure.
<!-- code -->
show(payoff_plot([book['short_put'],book['bull_put']],SPOT),'put_tail_protection')
rows=[]
for p in positions:
    short=next(l for l in p.legs if l.quantity<0)
    rows.append({'strategy':p.name,'net_credit_USD':-p.debit,'loss_reservation_USD':funding(p),
                 'gross_short_strike_cash_USD':100*short.strike,
                 'gross_assignment_meaning':'buy shares for put; deliver shares for call'})
table(pd.DataFrame(rows),'spread_cash_vs_risk')
<!-- /code -->

## Match the alternative carefully

A bull call debit spread and bull put credit spread can produce closely related expiration profiles when the strikes and expiration match. Their upfront cash flows differ. Exact equivalence requires financing and dividend assumptions, as well as consistent pricing. Our example book's bull-call and bull-put strikes may differ; inspect the table before comparing them as substitutes.

Do not infer expected profit from “credit received / max loss.” That ratio describes contractual reward versus risk, not their probabilities. A large number of small credits can be offset by a few full-width losses. Overlapping positions on NVDA may all lose in the same move.

## Exercise · Ten wins and one loss

For the observed bull-put spread, compute how many maximum-profit expirations would be needed to offset one maximum loss, ignoring reinvestment. This is a payoff arithmetic exercise, not a prediction of repeated results. Also calculate the break-even win fraction in an artificial two-outcome model containing only those two endpoints.
<!-- code -->
p=book['bull_put']; b=bounds(p)
if b['max_profit']>0:
    wins_needed=b['max_loss']/b['max_profit']
    artificial_break_even_probability=b['max_loss']/(b['max_loss']+b['max_profit'])
    print({'full_wins_per_full_loss':wins_needed,'two_endpoint_break_even_win_fraction':artificial_break_even_probability})
else:
    print('No positive maximum profit after costs: inspect the data and entry assumptions.')
width=abs(p.legs[0].strike-p.legs[1].strike)
assert np.isclose(b['max_loss'],max(0,100*width+p.debit+p.costs))
<!-- /code -->

<details><summary>Worked solution</summary>

Divide maximum loss by maximum profit for the win count. The toy break-even probability solves `p*profit-(1-p)*loss=0`. Actual outcomes include partial profits/losses, exits, assignments, and changing premiums, so this two-endpoint probability is not the spread's real win probability. It is useful precisely because it exposes the asymmetry hidden by a high win-rate slogan.

</details>
