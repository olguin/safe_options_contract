import csv
import json
from collections import Counter
from pathlib import Path


def write_json(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, allow_nan=False) + "\n")


def markdown(report):
    p = report["portfolio"]
    lines = ["# Options decision report", "", f"**{report['decision']}** — {report['generated_at']}", "",
             "This report evaluates a new, fully funded USD cash allocation. It does not submit orders.", "",
             *["- " + r for r in report["reasons"]], "",
             f"Capital: ${report['policy']['capital']:,.2f}; committed: ${p['capital_committed']:,.2f}; cash left: ${p['uncommitted_cash']:,.2f}.",
             f"Aggregate expiration loss bound: ${p['aggregate_max_loss']:,.2f}; configured loss budget: ${p['loss_budget']:,.2f}.", "",
             "## Proposed positions for review", ""]
    by_id = {c["id"]: c for c in report["candidates"]}
    for selection in p["selected"]:
        c, lots = by_id[selection["candidate_id"]], selection["lots"]
        lines.extend([f"### {c['symbol']} — {c['strategy']} — {lots} lot(s)", "",
                      f"Expiration: {c['expiry']}; funding: ${selection['capital_required']:,.2f}; maximum loss: ${selection['max_loss']:,.2f}.", ""])
        if c["shares"]:
            lines.append(f"- Buy {100 * lots} shares; modeled entry ${c['stock_entry_price']:.4f}/share.")
        for leg in c["legs"]:
            lines.append(f"- {'Buy' if leg['quantity'] > 0 else 'Sell'} {lots} {leg['symbol']} ({leg['type']}, strike ${leg['strike']:.2f}); modeled entry ${leg['entry_price']:.4f}/share; quote {leg['bid']}/{leg['ask']} at {leg['timestamp']}.")
        lines.extend(["", f"Assignment cash reserved: ${c['assignment_cash_required'] * lots:,.2f}. Costs reserved: ${c['cost_reserve'] * lots:,.2f}.",
                      "Recheck live quotes, deliverables, broker fees, event calendar and exercise deadlines before any manual trade. Use a broker-supported combined order where appropriate and preserve coverage during entry/exit.", ""])
    if not p["selected"]:
        lines += ["No positions proposed.", ""]
    lines += ["## Candidate comparison (one lot each; alternatives, not additive)", "",
              "Probability and expected P/L below are lognormal scenario outputs, not verified forecasts. Maximum profit excludes interest and taxes. Protective puts have uncapped upside.", "",
              "| Symbol | Strategy | Expiry | Funding | Max loss | Max profit | Model expected P/L | Model P(profit) | Result |",
              "|---|---|---|---:|---:|---:|---:|---:|---|"]
    for c in report["candidates"][:50]:
        max_profit = "Uncapped" if c["max_profit"] is None else f"${c['max_profit']:,.2f}"
        lines.append(f"| {c['symbol']} | {c['strategy']} | {c['expiry']} | ${c['capital_required']:,.2f} | ${c['max_loss']:,.2f} | {max_profit} | ${c['model_expected_pnl']:,.2f} | {c['model_probability_profit']:.1%} | {'; '.join(c['reasons']) or 'Passes standalone filters'} |")
    lines += ["", "Full candidates, per-leg prices, breakevens and expiration stress P/L are in the companion JSON. CSV includes every candidate.", "", "## Rejected data", ""]
    counts = Counter(r for item in report["rejected_contracts"] for r in item["reasons"])
    lines += [f"- {reason}: {n} contract(s)" for reason, n in counts.most_common(30)] or ["No contract-level rejections."]
    lines += ["", "## Assumptions", "", "```json", json.dumps(report["policy"], indent=2), "```", "", "## Interpretation limits", ""]
    lines += ["- " + item for item in report["limitations"]]
    return "\n".join(lines) + "\n"


def export_report(report, prefix):
    prefix = Path(prefix)
    prefix.parent.mkdir(parents=True, exist_ok=True)
    write_json(str(prefix) + ".json", report)
    Path(str(prefix) + ".md").write_text(markdown(report))
    fields = ["id", "symbol", "strategy", "expiry", "dte", "capital_required", "max_loss", "max_profit", "breakeven", "model_expected_pnl", "model_probability_profit", "model_cvar_95_loss", "cash_benchmark", "model_edge", "max_lots_standalone", "reasons"]
    with Path(str(prefix) + ".csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        for c in report["candidates"]:
            writer.writerow({**c, "reasons": "; ".join(c["reasons"])})
