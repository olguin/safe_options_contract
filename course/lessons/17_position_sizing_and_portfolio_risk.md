# 17 · Position sizing: a strategy is only as small as its total exposure

**Prerequisites:** lessons 08–16. **Time:** 90 minutes. **Objectives:** size whole contracts under cash and loss limits, stress correlated positions, and separate scenario probabilities from evidence.

A strategy's name does not determine portfolio risk. One protected spread and fifty protected spreads have very different dollar losses. A high loss relative to premium can coexist with a small loss relative to total capital; the denominator matters. We size in whole packages because a standard listed contract cannot be divided into fractional options.

For capital $A$, loss fraction $r$, allocation fraction $a$, one-package maximum loss $L$, and cash reservation $C$, the standalone teaching count is

$$n=\left\lfloor\min\left(\frac{Ar}{L},\frac{Aa}{C}\right)\right\rfloor.$$

This is a scenario-based budget, not a broker margin calculator or an optimizer. It excludes liquidity caps, existing holdings, correlations outside NVDA, and operational cash shocks. If an input has unbounded loss, no positive loss, or an invalid funding requirement, the sizing helper returns zero rather than suggesting unlimited size.

The example 2% risk fraction is an editable teaching parameter, not a recommended allocation. A maximum expiration loss constraint does not guarantee a maximum intra-period drawdown. Calendar positions require additional modeling and are excluded from this exact common-expiration sizing table.

## Compare funding and loss on the same scale

The cash-secured put reserves full assignment cash. Stock hedges reserve shares plus purchased option premiums and fees without reusing short premium. Defined-risk verticals use modeled loss reservation, which can be smaller than temporary assignment cash. Those policies are deliberately displayed as teaching conventions.
<!-- code -->
CAPITAL=50000; RISK_FRACTION=.02; ALLOCATION_FRACTION=.25
keys=['long_call','cash_put','covered_call','protective_put','collar','bull_call','bull_put','condor']
positions=[book[k] for k in keys]
rows=[]
for p in positions:
    rows.append({'strategy':p.name,'one_package_loss':bounds(p)['max_loss'],'cash_reservation':funding(p),
                 'standalone_packages':size_position(p,CAPITAL,RISK_FRACTION,ALLOCATION_FRACTION)})
sizing=pd.DataFrame(rows).set_index('strategy')
table(sizing,'position_sizing')
fig,axes=plt.subplots(1,2,figsize=(12,5))
sizing.one_package_loss.plot.barh(ax=axes[0]); axes[0].axvline(CAPITAL*RISK_FRACTION,color='red',ls='--'); axes[0].set(title='One-package loss vs budget',xlabel='USD')
sizing.cash_reservation.plot.barh(ax=axes[1]); axes[1].axvline(CAPITAL*ALLOCATION_FRACTION,color='red',ls='--'); axes[1].set(title='Cash reservation vs allocation',xlabel='USD')
fig.tight_layout(); show(fig,'sizing_constraints')
<!-- /code -->

## Standalone counts cannot all be added

Each row above independently uses the same dollars. Buying every row at its standalone maximum would reuse capital and risk capacity. For a combined portfolio, add actual chosen counts and recompute the constraints. Positions on the same stock share the same terminal price scenario; do not sample an independent NVDA return for each option package.

The conservative sum of each position's maximum loss is an upper bound on their combined expiration loss for intact same-expiration positions. The exact portfolio worst case may be smaller because different structures lose in different regions. We show both a common-stock stress and the conservative budget. This does not justify ignoring assignment funding or correlation with your other holdings.
<!-- code -->
COUNTS={'collar':1,'bull_put':2,'condor':1}  # a trial basket, not a recommendation
basket=[(book[k],n) for k,n in COUNTS.items()]
loss_sum=sum(n*bounds(p)['max_loss'] for p,n in basket)
cash_sum=sum(n*funding(p) for p,n in basket)
print({'conservative_loss_sum':loss_sum,'cash_reservation_sum':cash_sum,
       'passes_2pct_loss_budget':loss_sum<=CAPITAL*RISK_FRACTION,
       'passes_25pct_cash_allocation':cash_sum<=CAPITAL*ALLOCATION_FRACTION})
moves=np.array([-.75,-.5,-.3,-.15,0,.15,.3,.5,1.])
stress=pd.DataFrame({p.name:n*expiration_pnl(p,SPOT*(1+moves)) for p,n in basket},index=moves)
stress['Combined']=stress.sum(axis=1)
table(stress,'shared_NVDA_stress')
fig,ax=plt.subplots(figsize=(10,5)); stress.plot(ax=ax,marker='o'); ax.axhline(0,color='black',lw=.7)
ax.set(xlabel='Shared stock return at expiration',ylabel='Basket P/L (USD)',title='One stock scenario drives every NVDA leg')
show(fig,'portfolio_stress')
<!-- /code -->

## Monte Carlo is an assumption engine

A lognormal scenario model uses `S_T=S0*exp((mu-sigma²/2)*T+sigma*sqrt(T)*Z)`. Here `mu` is an assumed physical expected-return parameter, not the BSM risk-free rate. We sample `Z` from a standard normal with a fixed random seed. More samples reduce sampling noise; they do not repair a wrong distribution, missing jumps, or poor drift assumptions.

The histogram displays hypothetical P/L. Its profit fraction and worst-tail mean are **model outputs**, never historical strategy win rates. Stress scenarios such as stock-to-zero remain necessary even if a finite random sample never draws them.
<!-- code -->
p=book['bull_put']; T=(date.fromisoformat(p.legs[0].expiry)-AS_OF).days/365
MU=0.0; SIGMA=.50
rng=np.random.default_rng(2026)
terminal=SPOT*np.exp((MU-SIGMA**2/2)*T+SIGMA*np.sqrt(T)*rng.standard_normal(20000))
pnls=expiration_pnl(p,terminal)
fig,ax=plt.subplots(figsize=(10,4)); ax.hist(pnls,bins=55)
ax.set(xlabel='Scenario P/L (USD)',ylabel='Simulated count',title='Assumed lognormal outcomes — not a backtest')
show(fig,'model_outcome_distribution')
print({'assumed_mu':MU,'assumed_sigma':SIGMA,'model_profit_fraction':float((pnls>0).mean()),
       'model_mean_PnL':float(pnls.mean()),'model_worst_5pct_mean_PnL':float(np.sort(pnls)[:1000].mean())})
<!-- /code -->

## Exercise · Find the binding constraint

Reduce capital to $10,000 while keeping the fractions unchanged. Identify which strategies no longer fit one package. Then repeat the scenario simulation with `MU=-0.20` and `SIGMA=0.80`. Which conclusions were contractual arithmetic and which depended on model assumptions?
<!-- code -->
SMALL_CAPITAL=10000
table(pd.Series({p.name:size_position(p,SMALL_CAPITAL,RISK_FRACTION,ALLOCATION_FRACTION) for p in positions},name='whole_packages').to_frame(),'small_account_exercise')
<!-- /code -->

<details><summary>Worked solution</summary>

Whole-contract granularity can eliminate otherwise attractive-looking structures. Contractual expiration payoffs and bounds are unchanged by the assumed drift or volatility; scenario frequencies and expected P/L change. A budget can require taking no position. Never increase contract count merely because the preceding simulation produced a high win rate.

</details>
