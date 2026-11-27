# 06 · Covered calls: exchange upside for a premium

**Prerequisite:** lesson 05. **Time:** 60 minutes. **Objectives:** combine stock and a short call; quantify the upside cap and remaining stock downside.

A covered call holds 100 shares and sells one call on those shares. If assigned, the shares can be delivered at the strike. Coverage resolves the uncovered short call's unbounded rising-price loss, but it leaves substantial stock downside. We model buying the shares now, a **buy-write**, so the stock entry reference appears explicitly in total P/L.

With stock entry $S_0$, short call strike $K$, premium $c$, and costs $F$:

$$\mathrm{P/L}=100(S_T-S_0)+100[c-\max(S_T-K,0)]-F.$$

Below the strike the position behaves like stock plus a fixed premium. Above the strike, stock gains and short-call losses cancel. Maximum profit is `100*(K-S0+c)-F` when positive; the stock-to-zero loss is `100*(S0-c)+F`. The premium is only a small buffer, not portfolio insurance.

## Combine legs, not slogans

The table shows the option, but the position also contains 100 shares. A covered call on shares already owned needs a clearly chosen accounting basis: total gain since original purchase differs from forward P/L measured from today's stock value. We use today's reference to compare alternatives consistently.
<!-- code -->
p = book['covered_call']
l = p.legs[0]
table(leg_table(p), 'covered_call_leg')
print('Shares:',p.shares,'| stock entry:',p.stock_entry,'| fully reserved funding:',funding(p))
show(payoff_plot([book['stock'],p],SPOT), 'covered_call_vs_stock')
table(comparison([book['stock'],p]), 'covered_call_bounds')
<!-- /code -->

## Follow a rally and a crash

If NVDA finishes far above the strike, assignment sells your shares below the market price. That is the bargain you made when selling the call. It is not an unexpected defect of the contract. If the stock collapses, the call can expire worthless while the stock loss overwhelms the premium.

The next table includes scenarios on both sides of the strike. Profit above the cap is constant in the expiration model. Comparing only premium income while omitting the shares would hide the dominant risk.
<!-- code -->
scenarios = np.array([0,.6*SPOT,SPOT,l.strike,1.3*SPOT,2*SPOT])
table(pd.DataFrame({'terminal_stock':scenarios,'stock_only':expiration_pnl(book['stock'],scenarios),
                    'covered_call':expiration_pnl(p,scenarios)}), 'covered_call_scenarios')
assert np.isclose(expiration_pnl(p,2*SPOT),expiration_pnl(p,3*SPOT))
<!-- /code -->

## Assignment, dividends, and opportunity cost

The call may be assigned early, particularly around dividends when exercising is attractive to its holder. You may lose the shares before a dividend you expected to receive. Selling the covering stock while leaving the short call open turns a covered position into an uncovered one. Buying back the call costs money and may realize a loss even when the combined stock-plus-call position is profitable.

The simple chart excludes dividends, taxes, stock financing, and actual assignment charges. Those can change the economic comparison. Income received per month is not a stable annual return: future premiums and the stock's value change, and a repeated program can include large stock losses.

## Exercise · Is a higher strike better?

Choose a higher available call strike and compare its covered-call position with the initial one. Describe the premium buffer and upside cap using numbers. Then calculate the profit from a price far above both strikes. Which decision depends on your willingness to sell the shares?
<!-- code -->
expiry=l.expiry
higher = chain[(chain.expiry==expiry)&(chain.type=='call')& (chain.strike>l.strike)]
if len(higher):
    q=Position('Higher-strike covered call',(from_row(higher.iloc[0],-1,SLIPPAGE),),100,p.stock_entry,FEE)
    table(comparison([p,q]),'covered_call_exercise')
    print('Large-rally P/L:',expiration_pnl(p,3*SPOT),expiration_pnl(q,3*SPOT))
else:
    print('No higher observed strike in sample: compare a lower strike and reverse the question.')
<!-- /code -->

<details><summary>Worked solution</summary>

A higher strike usually sacrifices premium in exchange for retaining more upside. Compare actual observed inputs because asynchronous trades can distort expected premium ordering. Both positions can suffer a large stock decline. The strategy fits a willingness to sell at the selected strike; it is not a way to earn premium while guaranteeing that you keep all future stock gains.

</details>
