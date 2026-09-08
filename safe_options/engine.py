"""USD, standard 100-share US equity/ETF options; fully funded new positions."""

from dataclasses import asdict, dataclass
from datetime import date, datetime, timezone
from math import exp, floor, isfinite, sqrt
from statistics import NormalDist, mean
from zoneinfo import ZoneInfo


def market_date(dt):
    return dt.astimezone(ZoneInfo("America/New_York")).date()


def timestamp(value):
    dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    if dt.tzinfo is None:
        raise ValueError("Timestamps must include a timezone")
    return dt.astimezone(timezone.utc)


@dataclass(frozen=True)
class Policy:
    capital: float
    max_portfolio_loss: float = 0.20
    max_symbol_allocation: float = 0.25
    max_group_allocation: float = 0.50
    cash_reserve: float = 0.10
    min_dte: int = 21
    max_dte: int = 60
    max_quote_age: float = 120
    max_quote_skew: float = 30
    max_spread_pct: float = 0.15
    min_open_interest: int = 100
    fee_per_contract: float = 0.65
    stock_slippage_bps: float = 2
    option_slippage: float = 0.01
    exit_cost_per_share: float = 0.02
    expected_return: float = 0.0
    volatility: float = 0.25
    cash_rate: float = 0.0
    min_edge: float = 0.001
    strategies: tuple = ("collar", "cash_secured_put", "covered_call", "protective_put")

    def __post_init__(self):
        for k, v in asdict(self).items():
            if isinstance(v, (int, float)) and (isinstance(v, bool) or not isfinite(v)):
                raise ValueError(f"{k} must be finite")
        if self.capital <= 0:
            raise ValueError("capital must be positive")
        for k in ("max_portfolio_loss", "max_symbol_allocation", "max_group_allocation"):
            if not 0 < getattr(self, k) <= 1:
                raise ValueError(f"{k} must be in (0, 1]")
        if not 0 <= self.cash_reserve < 1 or not 1 <= self.min_dte <= self.max_dte <= 730:
            raise ValueError("Invalid cash reserve or DTE range")
        for k in ("fee_per_contract", "stock_slippage_bps", "option_slippage", "exit_cost_per_share", "min_edge", "min_open_interest", "max_quote_skew"):
            if getattr(self, k) < 0:
                raise ValueError(f"{k} cannot be negative")
        if self.max_quote_age <= 0 or not 0 < self.max_spread_pct <= 1 or not 0 < self.volatility <= 3:
            raise ValueError("Invalid quote/volatility parameters")
        if not -1 <= self.expected_return <= 1 or not 0 <= self.cash_rate <= 1:
            raise ValueError("Return assumptions outside supported range")
        if not self.strategies or set(self.strategies) - {"collar", "cash_secured_put", "covered_call", "protective_put"}:
            raise ValueError("Unknown strategy")


def number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and isfinite(value)


def quote_reasons(q, now, policy, label):
    reasons = []
    bid, ask = q.get("bid"), q.get("ask")
    if not number(bid) or not number(ask) or not 0 < bid <= ask:
        reasons.append(f"{label}: missing, zero, negative or crossed quote")
    elif (ask - bid) / ((ask + bid) / 2) > policy.max_spread_pct:
        reasons.append(f"{label}: bid/ask spread exceeds limit")
    try:
        age = (now - timestamp(q["timestamp"])).total_seconds()
        if age < -5 or age > policy.max_quote_age:
            reasons.append(f"{label}: stale or future quote ({age:.0f}s)")
    except (ValueError, KeyError, TypeError):
        reasons.append(f"{label}: missing or invalid quote timestamp")
    if q.get("feed") not in ("opra", "sip", "real-time"):
        reasons.append(f"{label}: feed is not verified consolidated real-time")
    return reasons


def payoff(candidate, terminal_price):
    """Expiration P/L for ONE lot, including configured entry/exit reserves; no interest."""
    if not number(terminal_price) or terminal_price < 0:
        raise ValueError("Terminal price must be finite and nonnegative")
    value = candidate["shares"] * terminal_price
    for leg in candidate["legs"]:
        intrinsic = max(leg["strike"] - terminal_price, 0) if leg["type"] == "put" else max(terminal_price - leg["strike"], 0)
        value += 100 * leg["quantity"] * intrinsic
    return value - candidate["net_debit"] - candidate["cost_reserve"]


def make_candidate(symbol, underlying, legs, strategy, policy, now):
    shares = 0 if strategy == "cash_secured_put" else 100
    stock_price = underlying["ask"] * (1 + policy.stock_slippage_bps / 10000)
    debit = shares * stock_price + sum(100 * leg["quantity"] * leg["entry_price"] for leg in legs)
    # Reserve entry AND potential closing option commissions, plus stock disposal costs.
    costs = 2 * len(legs) * policy.fee_per_contract + 100 * policy.exit_cost_per_share
    funding = (100 * legs[0]["strike"] if shares == 0 else shares * stock_price + sum(100 * leg["entry_price"] for leg in legs if leg["quantity"] > 0)) + costs
    expiry = legs[0]["expiry"]
    c = {"id": strategy + ":" + ":".join(l["symbol"] for l in legs), "symbol": symbol,
         "strategy": strategy, "expiry": expiry, "dte": (date.fromisoformat(expiry) - market_date(now)).days,
         "shares": shares, "stock_entry_price": stock_price if shares else None,
         "spot": (underlying["bid"] + underlying["ask"]) / 2, "legs": legs,
         "net_debit": debit, "cost_reserve": costs, "capital_required": funding}
    c["max_loss"] = max(0, -payoff(c, 0))
    short_calls = [l for l in legs if l["type"] == "call" and l["quantity"] == -1]
    c["max_profit"] = None if strategy == "protective_put" else payoff(c, max([c["spot"]] + [l["strike"] for l in legs]) * 2)
    if strategy == "cash_secured_put":
        c["breakeven"] = legs[0]["strike"] + (debit + costs) / 100
        c["assignment_cash_required"] = 100 * legs[0]["strike"]
    else:
        c["breakeven"] = (debit + costs) / 100
        c["assignment_cash_required"] = 0
        if short_calls and c["breakeven"] > short_calls[0]["strike"]:
            c["breakeven"] = None
    c["quote_capacity"] = min([int(l["available_contracts"]) for l in legs] + ([int(underlying.get("ask_size_shares", 0) // 100)] if shares else []))
    c["stress_pnl"] = {f"{shock:+.0%}": round(payoff(c, c["spot"] * (1 + shock)), 2) for shock in (-1, -.5, -.3, -.2, -.1, 0, .1, .2, .5)}
    return c


def generate_candidates(snapshot, policy, now=None):
    now = now or datetime.now(timezone.utc)
    candidates, rejected = [], []
    for symbol, asset in sorted(snapshot.get("assets", {}).items()):
        base = quote_reasons(asset.get("underlying", {}), now, policy, symbol)
        if asset.get("eligible") is not True:
            base.append("Underlying eligibility not verified (unleveraged stock or diversified ETF required)")
        if not asset.get("risk_group"):
            base.append("Missing correlation/risk group")
        for contract in asset.get("options", []):
            r = base + quote_reasons(contract, now, policy, contract.get("symbol", "contract"))
            try:
                dte = (date.fromisoformat(contract["expiry"]) - market_date(now)).days
                if not policy.min_dte <= dte <= policy.max_dte:
                    r.append("Expiration outside DTE range")
                if date.fromisoformat(asset.get("events_reviewed_through", "")) < date.fromisoformat(contract["expiry"]):
                    r.append("Event review does not cover expiration")
            except (ValueError, KeyError, TypeError):
                r.append("Missing expiration or dated event review")
            if contract.get("standard") is not True or contract.get("multiplier") != 100:
                r.append("Standard 100-share deliverable not verified")
            if contract.get("type") not in ("put", "call") or not number(contract.get("strike")) or contract["strike"] <= 0:
                r.append("Invalid contract type or strike")
            oi = contract.get("open_interest")
            if not number(oi) or oi < policy.min_open_interest:
                r.append("Open interest missing or below minimum")
            if asset.get("earnings_date") and asset["earnings_date"] <= contract.get("expiry", "") and asset["earnings_date"] >= market_date(now).isoformat():
                r.append("Earnings before expiration")
            if asset.get("corporate_action_pending") is not False:
                r.append("Corporate-action status unknown or pending")
            if asset.get("ex_dividend_date") and market_date(now).isoformat() <= asset["ex_dividend_date"] <= contract.get("expiry", ""):
                r.append("Ex-dividend before expiration: excluded from simplified accounting")
            try:
                if abs((timestamp(contract["timestamp"]) - timestamp(asset["underlying"]["timestamp"])).total_seconds()) > policy.max_quote_skew:
                    r.append("Underlying and option timestamps too far apart")
            except (ValueError, KeyError, TypeError):
                pass  # Invalid timestamps already rejected by quote_reasons.
            if r:
                rejected.append({"symbol": symbol, "contract": contract.get("symbol"), "reasons": list(dict.fromkeys(r))})
                continue
            contract = dict(contract)
            contract["_valid"] = True
            # Do not mutate the input; assemble validated contracts separately below.
            candidates.append((symbol, asset, contract))
    valid = candidates
    candidates = []
    grouped = {}
    for symbol, asset, contract in valid:
        grouped.setdefault((symbol, contract["expiry"]), (asset, []))[1].append(contract)
    for (symbol, expiry), (asset, chain) in grouped.items():
        spot = (asset["underlying"]["bid"] + asset["underlying"]["ask"]) / 2
        puts = [c for c in chain if c["type"] == "put" and c["strike"] <= spot]
        calls = [c for c in chain if c["type"] == "call" and c["strike"] >= spot]
        def leg(c, qty):
            size = c.get("ask_size" if qty > 0 else "bid_size", 0)
            return {"symbol": c["symbol"], "type": c["type"], "strike": c["strike"], "expiry": expiry,
                    "quantity": qty, "entry_price": c["ask"] + policy.option_slippage if qty > 0 else max(0, c["bid"] - policy.option_slippage),
                    "bid": c["bid"], "ask": c["ask"], "timestamp": c["timestamp"], "feed": c["feed"],
                    "available_contracts": size if number(size) and size >= 0 else 0,
                    "delta": c.get("delta"), "implied_volatility": c.get("implied_volatility")}
        combos = [("cash_secured_put", [leg(p, -1)]) for p in puts]
        combos += [("protective_put", [leg(p, 1)]) for p in puts]
        combos += [("covered_call", [leg(c, -1)]) for c in calls]
        combos += [("collar", [leg(p, 1), leg(c, -1)]) for p in puts for c in calls if p["strike"] < c["strike"]]
        for strategy, legs in combos:
            if strategy in policy.strategies:
                c = make_candidate(symbol, asset["underlying"], legs, strategy, policy, now)
                c["risk_group"] = asset["risk_group"]
                candidates.append(c)
    return candidates, rejected


def distribution_metrics(c, policy, drift=None, volatility=None):
    """Deterministic lognormal quadrature. Scenario assumptions, NOT a forecast/backtest."""
    drift = policy.expected_return if drift is None else drift
    vol = policy.volatility if volatility is None else volatility
    t = c["dte"] / 365
    outcomes = sorted(payoff(c, c["spot"] * exp((drift - vol * vol / 2) * t + vol * sqrt(t) * NormalDist().inv_cdf((i + .5) / 401))) for i in range(401))
    expected = mean(outcomes)
    benchmark = c["capital_required"] * policy.cash_rate * t
    return {"model_expected_pnl": expected, "model_probability_profit": sum(v > 0 for v in outcomes) / len(outcomes),
            "model_cvar_95_loss": max(0, -mean(outcomes[:21])), "cash_benchmark": benchmark,
            "model_edge": expected - benchmark,
            "model_return_on_committed_capital": expected / c["capital_required"]}


def analyze(snapshot, policy, now=None):
    now = now or datetime.now(timezone.utc)
    global_reasons = []
    if snapshot.get("mode") != "live":
        global_reasons.append("Synthetic/offline input: educational analysis only")
    if snapshot.get("market_open") is not True:
        global_reasons.append("Market closed or market status unavailable")
    try:
        if not -5 <= (now - timestamp(snapshot["market_timestamp"])).total_seconds() <= policy.max_quote_age:
            global_reasons.append("Market-status timestamp stale or future")
    except (ValueError, KeyError, TypeError):
        global_reasons.append("Missing valid market-status timestamp")
    if snapshot.get("errors"):
        global_reasons.extend(snapshot["errors"])
    candidates, rejected = generate_candidates(snapshot, policy, now)
    for c in candidates:
        c.update(distribution_metrics(c, policy))
        limits = [floor(policy.capital * (1 - policy.cash_reserve) / c["capital_required"]),
                  floor(policy.capital * policy.max_symbol_allocation / c["capital_required"]),
                  floor(policy.capital * policy.max_group_allocation / c["capital_required"]), c["quote_capacity"]]
        if c["max_loss"] > 0:
            limits.append(floor(policy.capital * policy.max_portfolio_loss / c["max_loss"]))
        c["max_lots_standalone"] = max(0, min(limits))
        c["reasons"] = []
        if c["max_lots_standalone"] < 1:
            c["reasons"].append("One lot exceeds funding, concentration, loss budget, or quoted size")
        if c["model_edge"] <= c["capital_required"] * policy.min_edge:
            c["reasons"].append("Assumed expected P/L does not clear cash benchmark plus minimum edge")
        if c["max_profit"] is not None and c["max_profit"] <= 0:
            c["reasons"].append("No positive expiration payoff after costs")
    # A transparent heuristic, never represented as a globally optimal portfolio.
    candidates.sort(key=lambda c: (-c["model_edge"] / c["capital_required"], c["max_loss"] / c["capital_required"], c["id"]))
    selected, used_symbols, groups = [], set(), {}
    capital_used = risk_used = 0.0
    if not global_reasons:
        for c in candidates:
            if c["reasons"] or c["symbol"] in used_symbols:
                continue
            remaining = [c["max_lots_standalone"], floor((policy.capital * (1 - policy.cash_reserve) - capital_used + 1e-8) / c["capital_required"]),
                         floor((policy.capital * policy.max_group_allocation - groups.get(c["risk_group"], 0) + 1e-8) / c["capital_required"])]
            if c["max_loss"] > 0:
                remaining.append(floor((policy.capital * policy.max_portfolio_loss - risk_used + 1e-8) / c["max_loss"]))
            lots = max(0, min(remaining))
            if lots:
                selected.append({"candidate_id": c["id"], "lots": lots, "capital_required": lots * c["capital_required"], "max_loss": lots * c["max_loss"]})
                capital_used += lots * c["capital_required"]
                risk_used += lots * c["max_loss"]
                groups[c["risk_group"]] = groups.get(c["risk_group"], 0) + lots * c["capital_required"]
                used_symbols.add(c["symbol"])
    reasons = list(dict.fromkeys(global_reasons))
    if not selected and not reasons:
        reasons = ["No candidate passes all data, capital, risk and assumed-return filters"]
    if not candidates:
        reasons.append("No eligible option combinations; inspect contract rejection reasons")
    return {"schema_version": 1, "generated_at": now.isoformat(), "snapshot_as_of": snapshot.get("as_of"),
            "decision": "REVIEW_CANDIDATES" if selected else "DO_NOT_INVEST", "reasons": reasons,
            "policy": asdict(policy), "portfolio": {"selected": selected, "capital_committed": capital_used,
            "uncommitted_cash": policy.capital - capital_used, "aggregate_max_loss": risk_used,
            "loss_budget": policy.capital * policy.max_portfolio_loss},
            "candidates": candidates, "rejected_contracts": rejected,
            "limitations": ["New USD cash allocation only; existing positions and taxes are excluded.",
            "Loss bounds are expiration payoffs under intact, standard contracts and orderly exercise/settlement, not a running drawdown guarantee.",
            "Review candidates is conditional research, not an order or a promise of profit.",
            "Lognormal scenario estimates omit jumps and volatility dynamics; stress P/L is at expiration, not an interim mark.",
            "Cash yield is a user assumption applied only to the comparison benchmark; no collateral interest is credited to strategy P/L.",
            "Bid/ask plus slippage and cost reserves are assumptions, not guaranteed fills. Protection must be renewed after expiry.",
            "Early assignment, after-hours moves and exercise decisions need broker review. Never dispose of covering shares while a short call remains open.",
            "Ranking is a heuristic; results have not established historical profitability."]}
