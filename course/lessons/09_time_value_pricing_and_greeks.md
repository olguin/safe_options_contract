# 09 · Before expiration: time value, pricing models, and Greeks

**Prerequisites:** lessons 03–08, basic algebra. **Time:** 90 minutes. **Objectives:** distinguish expiration payoff from interim value, interpret delta/gamma/theta/vega, and test a pricing model's assumptions.

The previous charts varied the stock price **at expiration**. An option sold tomorrow still has remaining time. Its value also depends on expected variability, interest, dividends, and exercise rights. To reason about these effects we introduce the Black–Scholes–Merton (BSM) European-option benchmark. We use it as a teaching model, not as an executable quote or a complete American-option valuation.

Let `T` be remaining years, `sigma` annual volatility, `r` a continuously compounded interest rate, and `q` a continuous dividend yield. The model assumes constant parameters, continuous stock paths with lognormal terminal prices, and frictionless hedging. Its call formula is

$$C=S e^{-qT}N(d_1)-K e^{-rT}N(d_2),\quad d_1=\frac{\log(S/K)+(r-q+\sigma^2/2)T}{\sigma\sqrt T},\quad d_2=d_1-\sigma\sqrt T.$$

`N` is the standard normal cumulative distribution. You need not memorize the formula: understand which inputs are observations and which are assumptions. US stock options permit early exercise; earnings jumps, discrete dividends, spreads, and changing volatility break parts of this simplified picture.

## Compare modeled value with intrinsic value

The strike and expiration below come from the observed NVDA contract; the rate, dividend yield, and volatility are deliberately editable assumptions. The observed premium is printed beside the model value, not overwritten by it.
<!-- code -->
l=book['long_call'].legs[0]
T=(date.fromisoformat(l.expiry)-AS_OF).days/365
RATE=.04; VOLATILITY=.50; DIVIDEND_YIELD=0.0
print({'observed_entry_reference_with_slippage':l.premium,
       'BSM_model_per_share':bsm(l.kind,SPOT,l.strike,T,RATE,VOLATILITY,DIVIDEND_YIELD),
       'intrinsic_per_share':float(intrinsic(l.kind,l.strike,SPOT))})
grid=np.linspace(.65*SPOT,1.35*SPOT,180)
fig,ax=plt.subplots(figsize=(10,5))
for remaining in [T,T/2,1/365,0]:
    ax.plot(grid,[bsm('call',s,l.strike,remaining,RATE,VOLATILITY,DIVIDEND_YIELD) for s in grid],label=f'{remaining*365:.1f} days remaining')
ax.set(xlabel='Hypothetical stock price (USD)',ylabel='Model call value (USD/share)',title='Time value above the expiration kink')
ax.legend(); show(fig,'time_value_curves')
<!-- /code -->

## Greeks are local sensitivities with units

**Delta** estimates option-price change for a $1 stock move. One standard long call with delta 0.60 has about +60 share-equivalents of instantaneous directional exposure. **Gamma** measures how delta changes with a $1 stock move. **Theta** estimates value change as one calendar day passes with other inputs fixed. **Vega** measures value change for a one-percentage-point increase in volatility, e.g. 50% to 51%, not a relative 1% increase.

Multiply per-share Greeks by 100 and by signed contract quantity to aggregate a position. Delta is not a guaranteed profit probability. Even the model's risk-neutral exercise probability differs from delta, and neither is an empirical frequency of profitable trades after premium and costs. Local approximations degrade for large moves or near expiration.
<!-- code -->
g=greeks(l,SPOT,T,RATE,VOLATILITY,DIVIDEND_YIELD)
table(pd.DataFrame({'per_option_share':g,'one_contract':{k:100*v for k,v in g.items()}}),'greeks_units')
fig,axes=plt.subplots(1,2,figsize=(11,4))
axes[0].plot(grid,[greeks(l,s,T,RATE,VOLATILITY)['delta_per_share'] for s in grid]); axes[0].set(title='Delta',xlabel='Stock scenario (USD)')
axes[1].plot(grid,[greeks(l,s,T,RATE,VOLATILITY)['gamma_per_USD'] for s in grid]); axes[1].set(title='Gamma',xlabel='Stock scenario (USD)')
fig.tight_layout(); show(fig,'delta_gamma')
<!-- /code -->

## Put-call parity is a model consistency check

For European options at the same strike and expiration, `C-P=S*exp(-q*T)-K*exp(-r*T)`. This relates calls, puts, stock, and the financing of the strike payment. It helps explain related payoff shapes. Applying exact European parity to American options, mismatched strikes, asynchronous trade closes, or unaccounted dividends can produce false conclusions. We verify the formula using model prices rather than claim observed arbitrage.
<!-- code -->
c=bsm('call',SPOT,l.strike,T,RATE,VOLATILITY,DIVIDEND_YIELD)
p=bsm('put',SPOT,l.strike,T,RATE,VOLATILITY,DIVIDEND_YIELD)
rhs=SPOT*np.exp(-DIVIDEND_YIELD*T)-l.strike*np.exp(-RATE*T)
print('Model parity residual:',c-p-rhs)
assert np.isclose(c-p,rhs)
<!-- /code -->

## Exercise · Approximate, then reprice

Predict the one-contract change for a +$1 stock move with delta alone and then with the gamma correction: `100*(delta*dS + 0.5*gamma*dS**2)`. Compare with exact model repricing. Repeat for a +$20 move. Why does the approximation deteriorate? Then change volatility by one point and compare with vega.
<!-- code -->
MOVE=1.0  # repeat with 20.0
exact=100*(bsm('call',SPOT+MOVE,l.strike,T,RATE,VOLATILITY)-c)
approx=100*(g['delta_per_share']*MOVE+.5*g['gamma_per_USD']*MOVE**2)
vol_change=100*(bsm('call',SPOT,l.strike,T,RATE,VOLATILITY+.01)-c)
print({'delta_gamma_estimate':approx,'model_reprice':exact,'vega_estimate':100*g['vega_per_vol_point'],'vol_model_reprice':vol_change})
<!-- /code -->

<details><summary>Worked solution</summary>

Delta and gamma describe derivatives at the starting point. As the stock moves, the derivatives themselves change; neglected higher-order terms matter. Vega uses a one-point volatility change in the displayed units. The repricing is exact only within the chosen BSM model, not an exact forecast of a future option quote. A sound explanation includes this limit as well as the numeric comparison.

</details>
