"""Out-of-sample paper expiry evaluation, explicitly not an execution backtest."""

import csv
from datetime import date, datetime, timezone
from .engine import payoff, timestamp, number, market_date


def load_settlements(path):
    prices = {}
    with open(path, newline="") as f:
        for row in csv.DictReader(f):
            key = (row["symbol"], date.fromisoformat(row["expiry"]).isoformat())
            price = float(row["underlying_close"])
            if not number(price) or price < 0 or key in prices:
                raise ValueError("Invalid or duplicate settlement")
            prices[key] = price
    return prices


def evaluate_reports(reports, settlements, as_of=None):
    """Freeze reports before outcomes; skip overlapping cohorts to avoid reusing cash."""
    as_of = as_of or market_date(datetime.now(timezone.utc))
    cycles, skipped = [], []
    last_expiry = None
    for report in sorted(reports, key=lambda r: timestamp(r["generated_at"])):
        start = market_date(timestamp(report["generated_at"]))
        positions = report["portfolio"]["selected"]
        if not positions:
            skipped.append({"date": start.isoformat(), "reason": "No paper positions"})
            continue
        if last_expiry and start <= last_expiry:
            skipped.append({"date": start.isoformat(), "reason": "Overlaps previous cohort; cash cannot be reused"})
            continue
        by_id = {c["id"]: c for c in report["candidates"]}
        selected = [(by_id[p["candidate_id"]], p["lots"]) for p in positions]
        end = max(date.fromisoformat(c["expiry"]) for c, _ in selected)
        if end >= as_of or any(date.fromisoformat(c["expiry"]) <= start for c, _ in selected):
            skipped.append({"date": start.isoformat(), "reason": "Not fully settled or report was not recorded before expiration"})
            continue
        if any((c["symbol"], c["expiry"]) not in settlements for c, _ in selected):
            skipped.append({"date": start.isoformat(), "reason": "Missing exact expiration underlying price"})
            continue
        pnl = sum(lots * payoff(c, settlements[c["symbol"], c["expiry"]]) for c, lots in selected)
        capital = report["policy"]["capital"]
        # Same dollar allocation to underlying, with remaining portfolio cash earning zero.
        stock = sum(lots * c["capital_required"] * (settlements[c["symbol"], c["expiry"]] / c["spot"] - 1) for c, lots in selected)
        benchmark = capital * report["policy"]["cash_rate"] * (end - start).days / 365
        cycles.append({"entry": start.isoformat(), "last_expiry": end.isoformat(), "capital": capital, "paper_expiration_pnl": pnl,
                       "return_on_total_capital": pnl / capital, "cash_benchmark_pnl": benchmark,
                       "matched_allocation_stock_price_pnl": stock})
        last_expiry = end
    return {"status": "PAPER_EXPIRATION_EVALUATION" if cycles else "INSUFFICIENT_DATA", "cycles": cycles, "skipped": skipped,
            "limitations": ["Not actual fills or a full American-option backtest; assumes expiration liquidation, no early assignment or interim trading.",
                            "No intra-period drawdown, mark-to-market VaR, taxes, dividends or realized broker fees inferred.",
                            "Stock benchmark is price-only on matched funding; cash benchmark uses the entire starting allocation.",
                            "Reports must be archived before outcomes; this tool cannot independently certify their provenance.",
                            "Each cycle uses its stated starting capital, without compounding. No historical profitability claim is established."]}
