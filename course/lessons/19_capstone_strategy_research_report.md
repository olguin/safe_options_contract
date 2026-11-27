# 19 · Capstone: explain and defend a complete NVDA options study

**Prerequisites:** lessons 00–18. **Time:** 2–3 hours. **Objectives:** define an investment question, compare appropriate structures, budget exposure, and produce a reproducible report with limits and a management plan.

The final task is not “find the highest return.” It is to state a stock view, time horizon, available cash, and acceptable modeled loss, then choose which structures deserve further study. Your report must explain the opportunity cost of each choice. Staying in cash or taking no position is a valid conclusion.

Choose one objective: bounded-loss bullish exposure, temporary protection of owned shares, or a defined-risk range position. A strategy suitable for one objective may be inappropriate for another. A covered call exchanges upside for premium while retaining stock downside; a collar purchases a floor by paying premium and/or selling upside; a debit spread defines a directional target; an iron condor relies on a range thesis.

All proposed structures below use actual observed NVDA reference premiums with explicit entry assumptions. They are research alternatives, not a portfolio to buy simultaneously. Current earnings/dividend review, broker permissions, executable quotes and sizes, and assignment handling remain necessary for an actionable decision. The report deliberately distinguishes a completed educational analysis from a validated trading opportunity.

## Write the question before looking at the comparison

Fill in the thesis in plain English. State what observation would make you change your mind. Leave the default incomplete to remind yourself that running code is not the same as defending a trade. No order is submitted by any course cell.
<!-- code -->
OBJECTIVE='bounded_loss_bullish'  # bounded_loss_bullish | protect_shares | defined_risk_range
CAPITAL=50000; RISK_FRACTION=.02; ALLOCATION_FRACTION=.25
THESIS='TODO: explain expected direction/range, horizon, and evidence; state what would invalidate it.'
MANAGEMENT_PLAN='TODO: define exit/reassessment and handle early assignment, exercise cash, and expiration.'
keys={'bounded_loss_bullish':['long_call','bull_call','bull_put'],
      'protect_shares':['stock','protective_put','collar'],
      'defined_risk_range':['condor','iron_butterfly','call_butterfly']}[OBJECTIVE]
positions=[book[k] for k in keys]
comparison_table=comparison(positions)
comparison_table['cash_reservation']= [funding(p) for p in positions]
comparison_table['standalone_package_limit']=[size_position(p,CAPITAL,RISK_FRACTION,ALLOCATION_FRACTION) for p in positions]
table(comparison_table,'capstone_comparison')
<!-- /code -->

## Explain the tradeoffs with a chart and stress table

The chart displays one package of each alternative. The sizing table may permit more than one or none, so a final chosen position must multiply all its cash flows and risks by the selected count. For stock protection, specify whether capital is new cash or includes the existing stock's current value. The notebook's arithmetic assumes a new allocation at the observed stock reference.

The stress table uses the same terminal NVDA price for every alternative. It includes a total stock failure scenario. Neither chart nor table estimates how likely a scenario is. That requires separate assumptions or evidence, as lesson 17 explained.
<!-- code -->
show(payoff_plot(positions,SPOT),'capstone_payoffs')
scenarios=SPOT*np.array([0,.5,.8,.9,1.,1.1,1.2,1.5,2.])
stress=pd.DataFrame({p.name:expiration_pnl(p,scenarios) for p in positions},index=scenarios)
stress.index.name='terminal_NVDA_USD'
table(stress,'capstone_stress')
<!-- /code -->

## Audit the evidence and management gaps

A historical close is sufficient to work a lesson, but it is insufficient for a live limit-price decision. A tight model risk limit does not supply assignment cash. Unknown earnings or dividend dates should be recorded as unknown. A replayed capture remains dated even if the notebook was run a minute ago.

The checklist here is part of the investment reasoning, not a substitute for it. Complete the text-based thesis and management plan, inspect the cost basis, review the data age, and verify current issuer/broker information before interpreting a researched idea as actionable. The existing repository scanner applies stricter live gates for its four supported funded strategies; this course does not relax those gates.
<!-- code -->
review=pd.DataFrame([
    ['Thesis written',not THESIS.startswith('TODO')],
    ['Management plan written',not MANAGEMENT_PLAN.startswith('TODO')],
    ['Underlying/option source and hash saved',bool(bundle['bundle_sha256'])],
    ['Current event review supplied',False],
    ['Executable quotes and sizes independently verified',False],
    ['Future realized strategy outcomes available',False],
],columns=['item','complete'])
table(review,'capstone_evidence_review')
print('Report status: EDUCATIONAL_RESEARCH_ONLY')
<!-- /code -->

## Produce a reviewable report

The export contains the comparison, exact legs, stress scenarios, data provenance, and your written reasoning. It intentionally does not rank expected returns from an unstated forecast. Read the exported Markdown as if you were reviewing another student's work: could you reproduce it and identify why its conclusion might fail?
<!-- code -->
from dataclasses import asdict
report={'status':'EDUCATIONAL_RESEARCH_ONLY','objective':OBJECTIVE,'thesis':THESIS,'management_plan':MANAGEMENT_PLAN,
        'capital':CAPITAL,'risk_fraction':RISK_FRACTION,'allocation_fraction':ALLOCATION_FRACTION,
        'provenance':provenance,'positions':[asdict(p) for p in positions],
        'data_limitations':bundle['limitations'],'outcomes':'No validated historical strategy performance claimed.'}
(RUN_DIR/'capstone.json').write_text(json.dumps(report,indent=2))
lines=['# NVDA options course — capstone research', '', 'Status: EDUCATIONAL_RESEARCH_ONLY', '',
       'Objective: '+OBJECTIVE, '', 'Thesis: '+THESIS, '', 'Management plan: '+MANAGEMENT_PLAN, '',
       'Observation date: '+str(AS_OF), 'Source: '+bundle['basis'], 'Bundle SHA256: '+bundle['bundle_sha256'], '',
       f'Capital: ${CAPITAL:,.2f}; loss allowance: {RISK_FRACTION:.1%}; allocation allowance: {ALLOCATION_FRACTION:.1%}.', '',
       '## Comparison', '', '```text', comparison_table.to_string(), '```', '', '## Stress scenarios', '',
       '```text',stress.to_string(),'```','', '## Limitations','']
lines.extend('- '+x for x in bundle['limitations'])
for p in positions:
    lines.extend(['','## '+p.name,'','```text',leg_table(p).to_string(index=False),'```'])
(RUN_DIR/'capstone.md').write_text('\n'.join(lines)+'\n')
print('Your exported report:',RUN_DIR/'capstone.md')
<!-- /code -->

## Final exercise · Present the study in five minutes

Use the real-data charts to explain: (1) what the contract obligates each party to do, (2) why the strategy addresses your objective, (3) its premium, funding, and loss in dollars, (4) what can go wrong before expiration, and (5) which evidence is still missing. Include an alternative you rejected and a concrete reason. Rerun one material sensitivity rather than claiming your first assumptions were correct.

<details><summary>Assessment rubric · 20 points</summary>

Award up to four points each for: correct contract/position mechanics; correct units, costs, and payoff bounds; honest data provenance and model labels; defensible capital and assignment planning; and a falsifiable thesis with limitations and alternatives. A polished plot with incorrect units or mislabeled synthetic/model data cannot receive full credit. A thoughtful “no position; insufficient evidence” can.

You have completed the core course when you can explain these choices without confusing premium with profit, collateral with maximum loss, or a model simulation with a historical trading result. Advanced extensions include American-option numerical models, point-in-time quote backtests, and dividend/corporate-action accounting, all within stock options.

</details>
