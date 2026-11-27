# 14 · Iron condors and butterflies: define the range and the tails

**Prerequisites:** lessons 10–12. **Time:** 90 minutes. **Objectives:** combine spreads, distinguish a broad profit region from a narrow peak, and calculate multi-leg risk exactly.

An **iron condor** combines a bull put credit spread below the stock with a bear call credit spread above it, sharing one expiration. From low to high strikes: buy put, sell put, sell call, buy call. It can retain its credit if the stock finishes between the short strikes, while the purchased wings limit expiration loss outside the range.

An **iron butterfly** brings the two short strikes together, usually near the stock, while keeping a long put below and a long call above. Its maximum-profit point becomes a narrow peak. A **long call butterfly** buys a low call, sells two middle calls, and buys a high call. With equally spaced strikes it has a similarly peaked intrinsic profile but different upfront cash flow and fees.

A symmetric condor has maximum loss equal to one wing width × 100 minus credit plus fees. For unequal wings use the larger wing width. Do not add both wing maximum losses: at a single terminal stock price the stock cannot finish beyond both tails at once. That observation does not eliminate temporary assignment or legging risk. Ratio positions, missing wings, or mismatched quantities require fresh analysis.

## Inspect all four legs

A quantity of −2 is two short contracts, so commissions and delta aggregation count both. The generic bound calculation evaluates every strike breakpoint and the high-stock-price slope. A sampled grid could miss a narrow peak or fail to reveal an unbounded tail; exact piecewise-linear analysis avoids those errors.
<!-- code -->
positions=[book['condor'],book['iron_butterfly'],book['call_butterfly']]
for p in positions:
    table(leg_table(p),p.name.replace(' ','_')+'_legs')
table(comparison(positions),'range_strategy_bounds')
show(payoff_plot(positions,SPOT),'condor_and_butterflies')
<!-- /code -->

## Zoom in without hiding the full tail

The first chart included stock-to-zero risk. This second view zooms around the strikes to make the profit region legible. Always keep the exact risk table alongside a zoomed plot: a narrow axis can make losses appear artificially mild.

Symmetry is a property of the chosen strikes, not the name alone. The sampled chain may have irregular spacing. We print the actual wing widths and flag whether the call butterfly is symmetric; a broken-wing butterfly needs its own asymmetric interpretation.
<!-- code -->
p=book['condor']
ks=sorted(l.strike for l in p.legs)
print('Condor put/call widths:',ks[1]-ks[0],ks[3]-ks[2])
bfly=book['call_butterfly']; bks=sorted(l.strike for l in bfly.legs)
print('Call butterfly symmetric:',np.isclose(bks[1]-bks[0],bks[2]-bks[1]))
grid=np.unique(np.r_[np.linspace(ks[0]-.03*SPOT,ks[-1]+.03*SPOT,450),ks,bks])
fig,ax=plt.subplots(figsize=(10,5))
for p in positions: ax.plot(grid,expiration_pnl(p,grid),label=p.name)
ax.axhline(0,color='black',lw=.8); ax.axvline(SPOT,color='gray',ls=':')
ax.set(xlabel='Terminal NVDA stock price (USD)',ylabel='P/L (USD)',title='Zoom near strikes — see full-range risk table above')
ax.legend(); show(fig,'range_strategy_zoom')
<!-- /code -->

## Many legs make friction matter

Each leg may carry a spread, slippage, fees, and incomplete fills. A visually attractive narrow butterfly can have little profit left after transaction costs. The short options can be assigned independently. Calling a position “market neutral” means limited directional exposure at a selected point, not immunity to price or volatility changes.

These structures usually depend on a range view and on what option prices already imply. Earnings or a sudden volatility regime change can make a range assumption poor. The next lesson studies maturity combinations, whose risk cannot be summarized with one shared-expiration intrinsic payoff.

## Exercise · Check the worst wing

Compute the iron condor's maximum loss from its larger wing and net credit. Compare it with the helper, then double the assumed per-contract fee and inspect the change. How many option contracts incur fees in the four-leg condor and the 1:-2:1 call butterfly?
<!-- code -->
from dataclasses import replace
p=book['condor']; ks=sorted(l.strike for l in p.legs)
manual=max(ks[1]-ks[0],ks[3]-ks[2])*100+p.debit+p.costs
print({'manual_loss':max(0,manual),'computed_loss':bounds(p)['max_loss']})
assert np.isclose(max(0,manual),bounds(p)['max_loss'])
q=replace(p,name='Condor with doubled fees',fee=2*FEE)
table(comparison([p,q]),'condor_friction_exercise')
print('Contract counts:',{p.name:sum(abs(l.quantity) for l in p.legs) for p in positions})
<!-- /code -->

<details><summary>Worked solution</summary>

The larger width controls the worst terminal tail. Both the condor and the call butterfly have four option contracts, even though the butterfly has only three distinct contract identifiers. Doubling the per-side fee adds the original fee reserve again, lowering every P/L scenario by that amount. Neither more legs nor a wide winning region establishes a profitable strategy.

</details>
