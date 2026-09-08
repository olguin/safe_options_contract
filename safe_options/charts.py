"""Explanatory research charts. Optional matplotlib/pandas dependencies only."""

from math import exp, sqrt
from pathlib import Path
from statistics import NormalDist

import matplotlib.pyplot as plt
from matplotlib.colors import TwoSlopeNorm
from matplotlib.ticker import PercentFormatter, StrMethodFormatter
import numpy as np
import pandas as pd

from .engine import distribution_metrics, market_date, number, payoff, timestamp


COLORS = {"collar": "#7c3aed", "cash_secured_put": "#2563eb", "covered_call": "#d97706", "protective_put": "#08916f"}
GREEN, RED, GRAY = "#17845b", "#c43c45", "#64748b"


def label(c):
    legs = "/".join(f"{l['type'][0].upper()}{l['strike']:g}" for l in c["legs"])
    return f"{c['symbol']} {c['strategy'].replace('_', ' ')} {legs}\n{c['expiry']}"


def source_label(snapshot):
    mode = snapshot.get("mode", "unknown").upper()
    feeds = sorted({q.get("feed", "unknown") for a in snapshot.get("assets", {}).values() for q in a.get("options", [])})
    return f"{mode} input • feeds: {', '.join(feeds) or 'none'} • captured {snapshot.get('as_of', 'unknown')}"


def finish(fig, title, note):
    fig.suptitle(title, fontsize=14, fontweight="bold", x=.07, ha="left")
    fig.text(.07, .015, note, fontsize=8, color=GRAY, va="bottom", wrap=True)
    fig.tight_layout(rect=(0, .08, 1, .92))
    return fig


def save_chart(fig, directory, name):
    """Standalone PNG and SVG exports; notebook also displays the same figure."""
    if fig is None:
        return []
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    paths = []
    for extension in ("png", "svg"):
        path = directory / f"{name}.{extension}"
        fig.savefig(path, dpi=160, bbox_inches="tight", facecolor="white")
        paths.append(path)
    return paths


def representatives(candidates):
    """One per symbol/strategy; deterministic illustration, not a recommendation."""
    result = {}
    for c in candidates:
        result.setdefault((c["symbol"], c["strategy"]), c)
    return list(result.values())


def position_payoff(c, lots=1, context="Research illustration"):
    """Exact piecewise payoff with intervals, strikes, breakeven and loss bound."""
    if not isinstance(lots, int) or lots < 1:
        raise ValueError("lots must be a positive integer")
    ceiling = max(c["spot"] * 1.5, max(l["strike"] for l in c["legs"]) * 1.25)
    prices = sorted(set(np.linspace(0, ceiling, 500).tolist() + [l["strike"] for l in c["legs"]] + ([c["breakeven"]] if c["breakeven"] is not None and 0 <= c["breakeven"] <= ceiling else [])))
    pnl = np.array([lots * payoff(c, s) for s in prices])
    fig, ax = plt.subplots(figsize=(11, 6.3))
    ax.plot(prices, pnl, color=COLORS[c["strategy"]], lw=2.4, label="Expiration P/L after modeled costs")
    ax.fill_between(prices, 0, pnl, where=pnl >= 0, interpolate=True, color=GREEN, alpha=.15, label="Profit range")
    ax.fill_between(prices, 0, pnl, where=pnl < 0, interpolate=True, color=RED, alpha=.13, label="Loss range")
    ax.axhline(0, color=GRAY, lw=.8)
    ax.axvline(c["spot"], color=GRAY, lw=1, ls="--", label=f"Input spot ${c['spot']:.2f}")
    for leg in c["legs"]:
        ax.axvline(leg["strike"], color=COLORS[c["strategy"]], alpha=.45, ls=":", label=f"{'Long' if leg['quantity']>0 else 'Short'} {leg['type']} ${leg['strike']:g}")
    if c["breakeven"] is not None and 0 <= c["breakeven"] <= ceiling:
        be = c["breakeven"]
        ax.scatter([be], [0], color="black", zorder=5, s=35)
        ax.annotate(f"Breakeven ${be:.2f}", (be, 0), xytext=(8, 18), textcoords="offset points", fontsize=9)
    max_profit = "uncapped" if c["max_profit"] is None else f"${lots*c['max_profit']:,.2f}"
    ax.text(.02, .98, f"{lots} lot(s) • {100*lots} underlying shares per option leg\nFunding ${lots*c['capital_required']:,.2f}\nMaximum loss ${lots*c['max_loss']:,.2f}\nMaximum profit {max_profit}\nCost reserve ${lots*c['cost_reserve']:,.2f}",
            transform=ax.transAxes, va="top", fontsize=9, bbox={"facecolor": "white", "alpha": .92, "edgecolor": "#cbd5e1"})
    ax.set(xlabel="Underlying price at expiration (USD)", ylabel=f"Expiration profit / loss, {lots} lot(s) (USD)", xlim=(0, ceiling))
    ax.yaxis.set_major_formatter(StrMethodFormatter('${x:,.0f}'))
    ax.grid(alpha=.15)
    ax.legend(loc="lower right", fontsize=8)
    return finish(fig, label(c).replace("\n", " • "), f"{context}. Exact expiration structure under intact contracts; not an interim mark or a forecast. Protection ends at expiry.")


def budget_chart(candidates, policy):
    sample = representatives(candidates)[:12]
    if not sample:
        print("No eligible positions for a funding comparison. Review data rejections first.")
        return None
    fig, axes = plt.subplots(1, 2, figsize=(12, max(4.5, len(sample)*.6)))
    names = [label(c) for c in sample]
    y = np.arange(len(sample))
    for ax, field, limit, title in [(axes[0], "capital_required", policy.capital * min(policy.max_symbol_allocation, policy.max_group_allocation, 1-policy.cash_reserve), "Fully reserved funding"),
                                    (axes[1], "max_loss", policy.capital*policy.max_portfolio_loss, "Worst expiration loss")]:
        ax.barh(y, [c[field] for c in sample], color=[COLORS[c["strategy"]] for c in sample], alpha=.85)
        ax.axvline(limit, color=RED, ls="--", label=f"Standalone budget ${limit:,.0f}")
        ax.set(yticks=y, yticklabels=names if ax is axes[0] else [], xlabel="USD per lot", title=title)
        ax.invert_yaxis()
        ax.xaxis.set_major_formatter(StrMethodFormatter('${x:,.0f}'))
        ax.legend(fontsize=8)
        ax.grid(axis="x", alpha=.15)
    return finish(fig, "Does one fully funded lot fit?", "Standalone comparisons, not additive positions. The allocator must also share cash, loss and correlation-group budgets across selected trades.")


def quote_quality(snapshot, policy, now):
    rows=[]
    for symbol, asset in snapshot.get("assets", {}).items():
        quotes = [asset.get("underlying", {})] + asset.get("options", [])
        ages=[]
        for q in quotes:
            try:
                ages.append((now-timestamp(q["timestamp"])).total_seconds())
            except (KeyError, TypeError, ValueError):
                pass
        counts={"real-time labeled": 0, "delayed/indicative/unknown": 0, "missing timestamp": 0}
        for q in quotes:
            if not q.get("timestamp"):
                counts["missing timestamp"] += 1
            elif q.get("feed") in ("opra", "sip", "real-time"):
                counts["real-time labeled"] += 1
            else:
                counts["delayed/indicative/unknown"] += 1
        rows.append((symbol, ages, counts))
    if not rows:
        print("No quote records to chart. Collection errors:", snapshot.get("errors", []))
        return None
    fig, axes=plt.subplots(1,2,figsize=(12,4.8))
    for i,(symbol,ages,counts) in enumerate(rows):
        left=0
        for category,color in zip(counts,(GREEN,"#d97706",GRAY)):
            count=counts[category]
            axes[0].barh(i,count,left=left,color=color,label=category if i==0 else None)
            left+=count
        if ages:
            axes[1].plot([min(ages),max(ages)],[i,i],color=GRAY,lw=5)
            extrema=[min(ages),max(ages)]
            axes[1].scatter(extrema,[i,i],color=[GREEN if -5 <= age <= policy.max_quote_age else RED for age in extrema],s=40,zorder=3)
    axes[0].set(yticks=range(len(rows)),yticklabels=[r[0] for r in rows],xlabel="Quote records",title="Feed and timestamp coverage")
    axes[0].legend(fontsize=8)
    axes[1].axvline(policy.max_quote_age,color=RED,ls="--",label=f"Maximum age {policy.max_quote_age:g}s")
    axes[1].set_xscale('symlog',linthresh=1)
    axes[1].set(yticks=range(len(rows)),yticklabels=[r[0] for r in rows],xlabel="Quote age in seconds (symlog scale)",title="Freshest → oldest timestamp")
    axes[1].legend(fontsize=8)
    return finish(fig,"Data quality comes before strategy ranking",source_label(snapshot)+"\nReal-time label alone is insufficient: age, events, sizes and market status are checked separately.")


def chain_scope(snapshot, policy, now):
    records=[]
    for symbol, asset in snapshot.get("assets", {}).items():
        u=asset.get("underlying",{})
        spot=(u['bid']+u['ask'])/2 if number(u.get('bid')) and number(u.get('ask')) and u['bid']>0 and u['ask']>0 else None
        if not spot:
            continue
        for q in asset.get("options",[]):
            try:
                dte=(pd.Timestamp(q['expiry']).date()-market_date(now)).days
                if not number(q.get('strike')):
                    continue
                oi=q.get('open_interest')
                records.append({'symbol':symbol,'type':q.get('type'),'dte':dte,'moneyness':q['strike']/spot-1,'oi':oi if number(oi) else 0})
            except (KeyError,TypeError,ValueError):
                continue
    if not records:
        print("No usable underlying/strike pairs for the chain-scope chart.")
        return None
    frame=pd.DataFrame(records)
    symbols=sorted(frame.symbol.unique())
    fig,axes=plt.subplots(1,len(symbols),figsize=(6*len(symbols),5),squeeze=False)
    for symbol,ax in zip(symbols,axes[0]):
        rows=frame[frame.symbol==symbol]
        for kind,marker,color in [('put','v','#2563eb'),('call','^','#d97706')]:
            r=rows[rows.type==kind]
            ax.scatter(r.dte,r.moneyness,s=20+np.minimum(np.sqrt(r.oi.clip(lower=0)),40)*4,marker=marker,color=color,alpha=.6,label=kind)
        ax.axhline(0,color=GRAY,ls='--',lw=1,label='Strike = input spot')
        ax.axvspan(policy.min_dte,policy.max_dte,color='#e2e8f0',alpha=.35,zorder=0)
        ax.set(title=symbol,xlabel='Calendar days to expiration',ylabel='Strike relative to input spot')
        ax.yaxis.set_major_formatter(PercentFormatter(1))
        ax.legend(fontsize=8)
    return finish(fig,'Search scope: expiration, strike and open interest',source_label(snapshot)+'\nBubble area increases with open interest (capped); shaded x-range is the configured DTE window. Raw records are not trade approvals.')


def liquidity_chart(snapshot, policy):
    fig,ax=plt.subplots(figsize=(10,5))
    plotted=0
    for symbol,asset in snapshot.get('assets',{}).items():
        x,y=[],[]
        for q in asset.get('options',[]):
            b,a,oi=q.get('bid'),q.get('ask'),q.get('open_interest')
            if all(number(v) for v in (b,a,oi)) and 0<b<=a and oi>=0:
                x.append(oi);y.append((a-b)/((a+b)/2))
        if x:
            ax.scatter(x,y,alpha=.5,s=30,label=symbol)
            plotted+=len(x)
    if not plotted:
        plt.close(fig)
        print('No non-crossed, positive quotes with open interest for a liquidity chart.')
        return None
    ax.axvline(policy.min_open_interest,color=RED,ls='--',label='Minimum open interest')
    ax.axhline(policy.max_spread_pct,color=RED,ls=':',label='Maximum relative spread')
    ax.set_xscale('symlog',linthresh=10)
    ax.yaxis.set_major_formatter(PercentFormatter(1))
    ax.set(xlabel='Open interest (symlog scale)',ylabel='Bid/ask spread ÷ midpoint',title='Prefer the lower-right region, subject to all other gates')
    ax.legend(fontsize=8)
    return finish(fig,'Liquidity: narrow spreads and sufficient open interest',source_label(snapshot)+'\nLiquidity is necessary, not sufficient. Indicative, stale or unreviewed records remain ineligible even in the favorable region.')


def stress_heatmap(candidates, capital):
    sample=representatives(candidates)[:12]
    if not sample:
        print('No valid positions for a stress matrix.')
        return None
    shocks=[-1,-.5,-.3,-.2,-.1,0,.1,.2,.5]
    values=np.array([[payoff(c,c['spot']*(1+s))/capital for s in shocks] for c in sample])
    bound=max(float(abs(values).max()),.001)
    fig,ax=plt.subplots(figsize=(12,max(4,len(sample)*.7)))
    grid=ax.imshow(values,cmap='RdYlGn',norm=TwoSlopeNorm(vmin=-bound,vcenter=0,vmax=bound),aspect='auto')
    ax.set(xticks=range(len(shocks)),xticklabels=[f'{s:+.0%}' for s in shocks],yticks=range(len(sample)),yticklabels=[label(c) for c in sample],xlabel='Underlying move by expiration')
    for i in range(len(sample)):
        for j in range(len(shocks)):
            ax.text(j,i,f'{values[i,j]:+.1%}',ha='center',va='center',fontsize=8,color='black' if abs(values[i,j])<bound*.75 else 'white')
    fig.colorbar(grid,ax=ax,format=PercentFormatter(1),label='One-lot P/L ÷ total allocated capital')
    return finish(fig,'Downside stress measured against your allocation','One lot per row; alternatives, not an additive portfolio. Exact expiration shocks, not tomorrow’s mark-to-market or probabilities.')


def assumption_heatmap(c, policy):
    drifts=[-.20,-.10,0,.05,.10,.20]
    vols=[.10,.20,.30,.40,.60]
    values=np.array([[distribution_metrics(c,policy,drift=d,volatility=v)['model_edge']/c['capital_required'] for d in drifts] for v in vols])
    bound=max(float(abs(values).max()),.001)
    fig,ax=plt.subplots(figsize=(9,5))
    grid=ax.imshow(values,cmap='RdYlGn',norm=TwoSlopeNorm(vmin=-bound,vcenter=0,vmax=bound),aspect='auto',origin='lower')
    ax.set(xticks=range(len(drifts)),xticklabels=[f'{d:.0%}' for d in drifts],yticks=range(len(vols)),yticklabels=[f'{v:.0%}' for v in vols],xlabel='Assumed annual underlying drift',ylabel='Assumed annual volatility')
    for i in range(len(vols)):
        for j in range(len(drifts)):
            text=f'{values[i,j]:+.1%}'+ (' *' if values[i,j]>policy.min_edge else '')
            ax.text(j,i,text,ha='center',va='center',fontsize=9,color='black' if abs(values[i,j])<bound*.75 else 'white')
    fig.colorbar(grid,ax=ax,format=PercentFormatter(1),label='Model excess expected P/L ÷ funding')
    return finish(fig,'Assumption sensitivity • '+label(c).replace('\n',' • '),'Lognormal model only. * clears the configured minimum edge; other trade gates still apply. Returns are per holding period, not annualized.')


def outcome_distribution(c, policy):
    t=c['dte']/365
    outcomes=np.array([payoff(c,c['spot']*exp((policy.expected_return-policy.volatility**2/2)*t+policy.volatility*sqrt(t)*NormalDist().inv_cdf((i+.5)/401))) for i in range(401)])
    metrics=distribution_metrics(c,policy)
    fig,ax=plt.subplots(figsize=(10,5))
    n,bins,patches=ax.hist(outcomes,bins=35,weights=np.full(len(outcomes),1/len(outcomes)),edgecolor='white')
    for rect,left,right in zip(patches,bins[:-1],bins[1:]):
        rect.set_facecolor(RED if (left+right)/2<0 else GREEN)
    ax.axvline(0,color=GRAY,lw=1)
    ax.axvline(metrics['model_expected_pnl'],color='#2563eb',ls='--',label=f"Model mean ${metrics['model_expected_pnl']:.0f}")
    ax.set(xlabel='Expiration P/L for one lot (USD)',ylabel='Share of model scenarios in bin')
    ax.yaxis.set_major_formatter(PercentFormatter(1))
    ax.text(.02,.95,f"Model P(profit): {metrics['model_probability_profit']:.1%}\nWorst ~5% average modeled loss: ${metrics['model_cvar_95_loss']:,.0f}\nContractual expiration maximum loss: ${c['max_loss']:,.0f}",transform=ax.transAxes,va='top',fontsize=9,bbox={'facecolor':'white','alpha':.9,'edgecolor':'#cbd5e1'})
    ax.legend(loc='upper right',fontsize=8)
    return finish(fig,'Probability is model dependent • '+label(c).replace('\n',' • '),f'401 deterministic lognormal scenarios; annual drift {policy.expected_return:.1%}, volatility {policy.volatility:.1%}. Not observed frequencies. Extreme losses can lie outside the grid.')


def price_intervals(c, policy):
    days=np.linspace(0,c['dte'],120)
    t=days/365
    def quantile(p):
        return c['spot']*np.exp((policy.expected_return-policy.volatility**2/2)*t+policy.volatility*np.sqrt(t)*NormalDist().inv_cdf(p))
    fig,ax=plt.subplots(figsize=(10,5.5))
    ax.fill_between(days,quantile(.05),quantile(.95),color='#2563eb',alpha=.13,label='Central 90% model terminal-price interval')
    ax.fill_between(days,quantile(.25),quantile(.75),color='#2563eb',alpha=.23,label='Central 50% model terminal-price interval')
    ax.plot(days,quantile(.5),color='#2563eb',lw=2,label='Model median')
    for leg in c['legs']:
        ax.axhline(leg['strike'],color=COLORS[c['strategy']],ls=':',label=f"{leg['type'].title()} strike ${leg['strike']:g}")
    if c['breakeven'] is not None:
        ax.axhline(c['breakeven'],color=GRAY,ls='--',label=f"Expiration breakeven ${c['breakeven']:.2f}")
    ax.set(xlabel='Calendar days from entry',ylabel='Modeled underlying price (USD)',xlim=(0,c['dte']))
    ax.legend(fontsize=8,loc='upper left')
    ax.grid(alpha=.15)
    return finish(fig,'Time and price intervals • '+label(c).replace('\n',' • '),f'Lognormal assumptions: annual drift {policy.expected_return:.1%}, volatility {policy.volatility:.1%}. Intervals are pointwise model quantiles, not reliable forecasts or whole-path bounds.\nBreakeven applies only at expiration; being above it earlier does not guarantee a profitable exit.')


def trend_dashboard(history, symbol='Underlying'):
    frame=pd.DataFrame(history)
    if len(frame)<21 or not {'date','adjClose'}.issubset(frame):
        print('At least 21 real adjusted-close observations are needed for trend charts. Use the documented history command.')
        return None
    frame['date']=pd.to_datetime(frame['date'],utc=True)
    frame=frame.sort_values('date').drop_duplicates('date').set_index('date')
    prices=pd.to_numeric(frame['adjClose'],errors='coerce').dropna()
    prices=prices[prices>0]
    if len(prices)<21:
        print('Not enough valid positive historical prices.')
        return None
    returns=prices.pct_change()
    drawdown=prices/prices.cummax()-1
    vol=returns.rolling(20).std()*sqrt(252)
    fig,axes=plt.subplots(3,1,figsize=(12,9),sharex=True,gridspec_kw={'height_ratios':[2,1,1]})
    axes[0].plot(prices.index,prices,color='#1e293b',label='Adjusted close',lw=1.5)
    for window,color in [(20,'#2563eb'),(50,'#d97706')]:
        axes[0].plot(prices.index,prices.rolling(window).mean(),color=color,label=f'{window}-session moving average')
    axes[0].set(ylabel='Adjusted USD',title='Observed price direction and trailing averages')
    axes[0].legend(fontsize=9)
    axes[1].fill_between(drawdown.index,drawdown.to_numpy(),0,color=RED,alpha=.3)
    axes[1].plot(drawdown.index,drawdown,color=RED,lw=1)
    trough=drawdown.idxmin()
    axes[1].scatter([trough],[drawdown.loc[trough]],color=RED)
    axes[1].set(ylabel='Drawdown',title=f'Observed drawdown from prior sample peak; worst {drawdown.min():.1%}')
    axes[1].yaxis.set_major_formatter(PercentFormatter(1))
    axes[2].plot(vol.index,vol,color='#7c3aed',lw=1.5)
    axes[2].set(ylabel='Annualized volatility',xlabel='Observation date',title='Trailing 20-session realized volatility; not implied volatility')
    axes[2].yaxis.set_major_formatter(PercentFormatter(1))
    for ax in axes:
        ax.grid(alpha=.15)
    return finish(fig,f'{symbol}: trend, drawdown and volatility',f'REAL historical observations • {prices.index[0].date()} to {prices.index[-1].date()} • {len(prices)} sessions.\nAdjusted prices are for historical analysis, not raw option settlement. A trend does not establish an options-trading edge.')


def decision_chart(report):
    p=report['portfolio'];policy=report['policy']
    fig,axes=plt.subplots(1,2,figsize=(11,5))
    axes[0].barh(['Capital'],[p['capital_committed']],color='#2563eb',label='Committed')
    axes[0].barh(['Capital'],[p['uncommitted_cash']],left=[p['capital_committed']],color='#cbd5e1',label='Uncommitted cash')
    axes[0].set(xlim=(0,policy['capital']),xlabel='USD',title='Proposed allocation')
    axes[0].legend(fontsize=8)
    axes[1].barh(['Loss budget'],[p['aggregate_max_loss']],color=RED,label='Selected expiration maximum loss')
    axes[1].barh(['Loss budget'],[max(0,p['loss_budget']-p['aggregate_max_loss'])],left=[p['aggregate_max_loss']],color='#f1d4d7',label='Unused risk budget')
    axes[1].set(xlim=(0,p['loss_budget']),xlabel='USD',title=f"Loss constraint ({policy['max_portfolio_loss']:.0%} of capital)")
    axes[1].legend(fontsize=8)
    for ax in axes:
        ax.xaxis.set_major_formatter(StrMethodFormatter('${x:,.0f}'))
    note='No positions selected; uncommitted capital does not imply a profitable cash investment.' if not p['selected'] else 'Selected positions share one funding and loss budget. This is an expiration bound, not a running drawdown guarantee.'
    return finish(fig,report['decision'].replace('_',' '),note)


def paper_results_chart(evaluation):
    rows=evaluation.get('cycles',[])
    if not rows:
        print('INSUFFICIENT_DATA: no settled paper cohorts. A performance chart would be misleading.')
        return None
    frame=pd.DataFrame(rows)
    x=np.arange(len(frame));width=.25
    fig,ax=plt.subplots(figsize=(max(9,len(frame)*.8),5))
    for offset,field,title,color in [(-width,'paper_expiration_pnl','Paper option strategy','#7c3aed'),(0,'cash_benchmark_pnl','Cash benchmark',GRAY),(width,'matched_allocation_stock_price_pnl','Matched-allocation stock','#d97706')]:
        ax.bar(x+offset,frame[field]/frame.capital,width,label=title,color=color)
    ax.set(xticks=x,xticklabels=frame.entry,xlabel='Frozen cohort entry date',ylabel='P/L ÷ total starting capital')
    ax.yaxis.set_major_formatter(PercentFormatter(1))
    ax.axhline(0,color=GRAY,lw=.8)
    ax.legend(fontsize=8)
    return finish(fig,'Paper expiration results against comparison allocations','Non-overlapping cohorts; each has its own starting capital. Not actual fills, an intra-period equity curve, or a full American-option backtest.')
