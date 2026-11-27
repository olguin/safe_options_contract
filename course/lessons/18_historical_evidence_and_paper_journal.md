# 18 · Historical evidence: observe first, freeze rules, evaluate later

**Prerequisites:** lessons 01–17. **Time:** 90 minutes. **Objectives:** inspect genuine option history, recognize selection and execution biases, and create an auditable paper research entry.

A stock price history cannot reconstruct the premiums you could have paid for options in the past. A BSM curve fitted to old stock prices is a model study, not a historical options backtest. A credible strategy test needs point-in-time contracts and quotes, corporate actions, fill assumptions, costs, cash/share accounting, and rules fixed before the outcomes.

We retrieved real option daily transaction bars for the currently sampled contracts. Their closes describe observed transactions, not executable bid/ask prices. The contracts were selected using today's metadata and availability, so this sample has **selection bias** for historical strategy research. We can inspect how observed prices changed; we cannot use that convenience sample to claim an unbiased trading edge.

The dataset includes missing bars where a contract may not have traded or data is unavailable. Never forward-fill an absent option transaction and call it a new executable quote. Daily bar timestamps identify the session, not necessarily the time of the final transaction.

## Plot actual option transaction history

Choose the long-call example and align its option bars with raw stock closes on shared dates. The two axes use different units: dollars per option share versus dollars per stock share. A rise in the stock need not correspond to an equal option gain because time, volatility, moneyness, and quote timing differ.
<!-- code -->
l=book['long_call'].legs[0]
rows=bundle['option_bars'].get(l.symbol,[])
if rows:
    observed=pd.DataFrame(rows).sort_values('t')
    observed['session']=observed.t.str[:10]
    stock=pd.DataFrame(bundle['stock_history']).set_index('date')
    observed=observed[observed.session.isin(stock.index)].copy()
    observed['stock_raw_close']=observed.session.map(stock.close)
    observed=observed.drop_duplicates('session')
    table(observed[['session','o','h','l','c','v','stock_raw_close']],'observed_option_history')
    fig,axes=plt.subplots(2,1,figsize=(10,7),sharex=True)
    times=pd.to_datetime(observed.session)
    axes[0].plot(times,observed.c,'o-',label='Actual option bar close'); axes[0].set(ylabel='Option USD/share',title=f'NVDA call · strike ${l.strike:g} · expires {l.expiry}')
    axes[0].legend()
    axes[1].plot(times,observed.stock_raw_close,'o-',color='gray'); axes[1].set(ylabel='Raw NVDA USD/share')
    fig.tight_layout(); show(fig,'actual_option_and_stock_history')
else:
    print('No transaction bars for this live-selected contract. Refresh historical data before completing the evidence exercise.')
<!-- /code -->

## Separate descriptive history from a trading result

The following comparison holds a selected bull-call spread's two current contract identifiers fixed and joins their historical transaction dates. The close-to-close difference is a descriptive series. It ignores the spread at both entry and exit and uses contracts selected with later information. We label it explicitly rather than publish it as a return backtest.

Missing dates are omitted by an inner join, not imputed. A large apparent change may reflect asynchronous trades. Before a historical strategy claim, you would need actual point-in-time eligible chains, quote freshness and size, entry rules, and an execution/assignment model.
<!-- code -->
p=book['bull_call']
series=[]
for leg in p.legs:
    bars=bundle['option_bars'].get(leg.symbol,[])
    if bars:
        s=pd.DataFrame(bars)
        series.append(pd.Series(s.c.to_numpy(),index=s.t.str[:10],name=leg.symbol).groupby(level=0).last())
if len(series)==2:
    paired=pd.concat(series,axis=1,join='inner').dropna()
    signed_value=sum(100*leg.quantity*paired[leg.symbol] for leg in p.legs)
    table(signed_value.to_frame('descriptive_spread_transaction_reference_USD'),'spread_history_reference')
    fig,ax=plt.subplots(figsize=(10,4)); ax.plot(pd.to_datetime(signed_value.index),signed_value,'o-')
    ax.set(ylabel='Signed transaction reference (USD)',title='Observed components; asynchronous, selected retrospectively; NOT strategy returns')
    show(fig,'actual_spread_reference_history')
else:
    print('Insufficient observed bars for this paired-history exercise. No synthetic history substituted.')
<!-- /code -->

## Freeze a paper entry and its provenance

A paper entry records a thesis, rules, exact legs, quantity, source hash, observation time, actual recording time, cost assumptions, and planned evaluation. If the entry references an old capture, that is retrospective exploration. Merely saving it today does not prove it was observed before the historical outcome. An honest journal preserves both dates.

This notebook writes an educational journal entry, not an order. A future evaluation can use verified raw expiration stock values for a simplified expiration study, or actual option exit quotes for an interim study. It must preserve cash/share events, prevent overlapping cohorts from reusing the same capital, and report missing outcomes as insufficient data.
<!-- code -->
from dataclasses import asdict
journal={'status':'EDUCATIONAL_PAPER_ENTRY_NOT_A_FILL','recorded_at':datetime.now(timezone.utc).isoformat(),
         'observed_at':bundle['observation_date'],'bundle_sha256':bundle['bundle_sha256'],
         'thesis':'Editable: moderate upside over this expiration horizon',
         'position':asdict(p),'units':1,'cost_assumptions':{'fee_per_side':FEE,'slippage_per_share':SLIPPAGE},
         'evaluation_plan':'Freeze now; later obtain exact raw expiry close and verified exercise/cash flows.',
         'outcome':None,'limitations':bundle['limitations']}
path=RUN_DIR/'paper_entry.json'; path.write_text(json.dumps(journal,indent=2))
print('Saved:',path)
print('Evaluation status: INSUFFICIENT_DATA — no independent future settlement supplied.')
<!-- /code -->

## Exercise · Design a test that could disprove your idea

Write a rule for entry, selection, exit, sizing, costs, and a holdout period. Include a stock and a cash comparison over the same horizon and budget. Explain how you would handle a missing quote, early assignment, a split, and a losing result. Do not choose the best strike after observing the ending price.
<!-- code -->
MY_RESEARCH_RULE={
    'entry_rule':'TODO: precise time and information available then',
    'contract_selection':'TODO: expiry/strike/liquidity rules fixed before outcomes',
    'exit_rule':'TODO: time, price, or event rule and execution assumptions',
    'capital_and_overlaps':'TODO: reserve cash once; define reuse after exit',
    'holdout':'TODO: untouched future interval',
    'failure_criterion':'TODO: what evidence would reject this idea?'}
(RUN_DIR/'research_rule_exercise.json').write_text(json.dumps(MY_RESEARCH_RULE,indent=2))
display(MY_RESEARCH_RULE)
<!-- /code -->

<details><summary>Worked solution criteria</summary>

A good answer makes the information set and decision times explicit, includes realistic spreads/fees, prevents look-ahead and double-use of cash, and specifies how bad or missing observations affect the result. It compares against reasonable alternatives and keeps the holdout untouched. It is acceptable to conclude that the available evidence is insufficient. A generated equity curve would not fix missing historical option quotes.

</details>
