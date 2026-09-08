import argparse
import json
from dataclasses import fields
from datetime import datetime, timezone
from pathlib import Path

from .data import audit, collect, demo_snapshot, load_env, tiingo_history, DataError
from .engine import Policy, analyze
from .reporting import export_report, write_json
from .validation import evaluate_reports, load_settlements


def policy_arguments(parser):
    parser.add_argument("--capital", type=float, required=True, help="Total new USD cash allocation (required)")
    defaults = Policy(1)
    for field in fields(Policy):
        if field.name in ("capital", "strategies"):
            continue
        value = getattr(defaults, field.name)
        numeric_type = int if field.name in ("min_dte", "max_dte", "min_open_interest") else float
        parser.add_argument("--" + field.name.replace("_", "-"), type=numeric_type, default=value, help=f"See README parameter table; default {value}")
    parser.add_argument("--strategies", nargs="+", default=list(defaults.strategies), choices=defaults.strategies)


def make_policy(args):
    return Policy(**{f.name: getattr(args, f.name) for f in fields(Policy)})


def main(argv=None):
    parser = argparse.ArgumentParser(description="Fully funded options research. GET data and produce reports; no orders.")
    parser.add_argument("--env", default=".env", help="Credential file, never printed")
    commands = parser.add_subparsers(dest="command", required=True)
    a = commands.add_parser("audit", help="Read-only credential, subscription and connectivity checks")
    a.add_argument("--output", default="reports/data_audit.json")
    for command in ("scan", "analyze", "demo"):
        p = commands.add_parser(command)
        policy_arguments(p)
        p.add_argument("--output", default=f"reports/{command}", help="Output prefix for JSON, Markdown and CSV")
        if command == "scan":
            p.add_argument("--symbols", nargs="+", default=["SPY", "IWM"])
            p.add_argument("--provider", choices=["massive", "alpaca", "ibkr"], default="massive")
            p.add_argument("--option-feed", choices=["opra", "indicative"], default="opra")
            p.add_argument("--stock-feed", choices=["sip", "iex", "delayed_sip"], default=None)
            p.add_argument("--universe", default="config/universe.json")
            p.add_argument("--snapshot-output", help="Optional snapshot filename; defaults to timestamped archive")
        if command == "analyze":
            p.add_argument("--snapshot", required=True, help="Saved normalized snapshot; freshness still checked")
    h = commands.add_parser("history", help="Download Tiingo underlying bars (not option quotes)")
    h.add_argument("--symbol", required=True)
    h.add_argument("--start", required=True)
    h.add_argument("--end", required=True)
    h.add_argument("--output", default="data/underlying_history.json")
    v = commands.add_parser("evaluate", help="Evaluate archived paper selections at expiration")
    v.add_argument("--reports", nargs="+", required=True)
    v.add_argument("--settlements", required=True, help="CSV: symbol,expiry,underlying_close")
    v.add_argument("--output", default="reports/expiry_evaluation.json")
    args = parser.parse_args(argv)
    load_env(args.env)
    try:
        if args.command == "audit":
            result = audit()
            write_json(args.output, result)
            print(json.dumps(result, indent=2))
        elif args.command == "history":
            result = tiingo_history(args.symbol, args.start, args.end)
            write_json(args.output, result)
            print(f"Saved {len(result)} underlying observations to {args.output}")
        elif args.command == "evaluate":
            result = evaluate_reports([json.loads(Path(p).read_text()) for p in args.reports], load_settlements(args.settlements))
            write_json(args.output, result)
            print(json.dumps(result, indent=2))
        else:
            policy = make_policy(args)
            if args.command == "demo":
                snapshot = demo_snapshot()
            elif args.command == "analyze":
                snapshot = json.loads(Path(args.snapshot).read_text())
            else:
                universe = json.loads(Path(args.universe).read_text())
                snapshot = collect(args.symbols, policy, universe, args.provider, args.option_feed, args.stock_feed)
                stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
                write_json(args.snapshot_output or f"data/snapshots/{stamp}.json", snapshot)
            result = analyze(snapshot, policy)
            export_report(result, args.output)
            if args.command == "scan":
                write_json(f"data/paper_reports/{stamp}.json", result)
            print(json.dumps({"decision": result["decision"], "reasons": result["reasons"], "portfolio": result["portfolio"],
                              "candidate_count": len(result["candidates"]), "rejected_contract_count": len(result["rejected_contracts"]), "report": args.output + ".md"}, indent=2))
    except (DataError, ValueError, OSError, KeyError, TypeError) as e:
        # Provider exceptions are deliberately sanitized in data.py.
        print(json.dumps({"decision": "DO_NOT_INVEST", "error": str(e)}))
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
