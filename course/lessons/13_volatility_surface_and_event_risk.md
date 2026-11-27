# 13 · Implied volatility, term structure, and an earnings-style stress

**Prerequisites:** lessons 09 and 12. **Time:** 90 minutes. **Objectives:** invert observed premiums into model-equivalent volatility, distinguish IV from historical volatility, and stress an event without inventing an earnings forecast.

**Implied volatility (IV)** is the volatility input that makes a chosen pricing model match a supplied option price. It is inferred, not directly observed. Changing the model or the input price can change IV. **Realized volatility** summarizes historical stock returns. A difference between IV and past realized volatility does not by itself establish mispricing or expected profit.

At a single expiry, plotting IV against strike shows a smile or skew. Across expiries, it shows term structure. Our chart uses BSM-equivalent IV inferred from observed NVDA references. Because NVDA options are American and historical last trades can be asynchronous, the inferred values are diagnostic approximations. We leave failures missing; no forward-fill or clipping invents an IV observation.

We assume a rate and a continuous dividend yield to isolate the calculation. They are not current market facts. A realistic event analysis also needs verified earnings and ex-dividend dates. We do not infer a future event calendar from old prices or pretend the hypothetical event below is NVIDIA's next earnings release.

## Invert the observed option prices

For inference only, this cell uses the unmodified observed reference premium, not the strategy's added slippage. Values outside the pricing model's attainable range return missing. Counts of successful and failed inversions remain visible.
<!-- code -->
RATE=.04; DIVIDEND_YIELD=0.0
iv_rows=[]
for _,row in chain.iterrows():
    l=Leg(row.symbol,row.type,float(row.strike),row.expiry,1,float(row.reference_price),'observed reference for IV inversion')
    iv=implied_vol(l,SPOT,row.dte/365,RATE,DIVIDEND_YIELD)
    iv_rows.append({'expiry':row.expiry,'type':row.type,'strike':row.strike,'dte':row.dte,'model_equivalent_iv':iv})
iv=pd.DataFrame(iv_rows)
table(iv.groupby(['expiry','type']).agg(valid_IV=('model_equivalent_iv','count'),total=('strike','count')),'iv_coverage')
fig,ax=plt.subplots(figsize=(10,5))
for (e,kind),rows in iv.groupby(['expiry','type']):
    ax.plot(rows.strike,rows.model_equivalent_iv*100,marker='.',label=f'{e} {kind}')
ax.set(xlabel='Strike (USD)',ylabel='BSM-equivalent IV (%)',title='Inferred from observed references; not provider-reported IV')
ax.legend(fontsize=7,ncol=2); show(fig,'implied_volatility_skew')
<!-- /code -->

## Compare maturities and historical variation

ATM is defined here as the nearest available strike, not an exact delta convention. The observed price date and model assumptions remain fixed across the comparison. The historical volatility uses trailing daily log returns; IV uses an option model over remaining calendar time. Their horizons and probability meanings differ.
<!-- code -->
atm=iv.assign(distance=(iv.strike-SPOT).abs()).sort_values('distance').groupby(['expiry','type']).first().reset_index()
h=pd.DataFrame(bundle['stock_history'])
rv=np.log(h.adjusted_close.astype(float)).diff().tail(20).std()*np.sqrt(252)
fig,ax=plt.subplots(figsize=(9,4))
for kind,rows in atm.groupby('type'):
    rows=rows.sort_values('dte'); ax.plot(rows.dte,rows.model_equivalent_iv*100,'o-',label=kind+' near ATM')
ax.axhline(rv*100,color='gray',ls='--',label='Observed trailing 20-session realized vol')
ax.set(xlabel='Days to expiration from observation',ylabel='Annualized volatility (%)',title='Different horizons, different measurements')
ax.legend(); show(fig,'term_structure')
<!-- /code -->

## A hypothetical event: movement plus volatility contraction

A long straddle can gain from a stock move and lose from lower IV and elapsed time. To separate those effects, hold the observed entry fixed and value its remaining life under several assumed post-event volatilities. This is a model stress anchored to a real entry reference. It is not an event backtest, a forecast, or a claim of executable exit prices.

The heatmap's columns vary the stock move; rows vary the assumed volatility after five calendar days. A profitable cell means model liquidation value exceeds the observed-reference entry plus fee reserve. It omits exit spreads and early exercise; add a larger reserve when exploring their effect.
<!-- code -->
from datetime import timedelta
p=book['straddle']
expiry=date.fromisoformat(p.legs[0].expiry)
horizon=min(AS_OF+timedelta(days=5),expiry).isoformat()
moves=np.linspace(-.15,.15,13)
vols=np.array([.20,.35,.50,.65,.80])
values=np.vstack([horizon_pnl(p,SPOT*(1+moves),horizon,RATE,v,DIVIDEND_YIELD) for v in vols])
fig,ax=plt.subplots(figsize=(11,4))
scale=max(1,float(np.max(np.abs(values))))
im=ax.imshow(values,aspect='auto',cmap='RdYlGn',vmin=-scale,vmax=scale)
ax.set_xticks(range(len(moves)),[f'{m:+.0%}' for m in moves]); ax.set_yticks(range(len(vols)),[f'{v:.0%}' for v in vols])
ax.set(xlabel='Hypothetical stock move',ylabel='Assumed post-event volatility',title='Straddle interim MODEL P/L (USD)')
fig.colorbar(im,ax=ax,label='P/L (USD)'); show(fig,'event_volatility_stress')
<!-- /code -->

## Exercise · Write a falsifiable event thesis

Compare a +5% move under 30% versus 70% post-event volatility. Explain why “the stock moved” is an incomplete rationale. Write down what data you would require before evaluating a real earnings trade: announcement time, an entry quote before the event, exit quotes afterward, and handling of shares/dividends.
<!-- code -->
MOVE=.05
results={f'post_event_vol_{v:.0%}':float(horizon_pnl(p,[SPOT*(1+MOVE)],horizon,RATE,v)[0]) for v in [.30,.70]}
print(results)
print('Historical observations used:',AS_OF,'| modeled horizon:',horizon)
<!-- /code -->

<details><summary>Worked solution</summary>

The higher post-event volatility generally leaves greater time value for the long options. The size of that effect depends on moneyness and remaining time. A real event study must use observations that existed before the event, respect announcement timing, and account for actual trading costs. High IV can reflect event risk rather than a free opportunity to sell expensive options.

</details>
