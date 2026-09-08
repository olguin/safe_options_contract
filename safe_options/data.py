"""Read-only provider adapters. Never log request URLs, headers or API response bodies."""

import json
import os
import re
import socket
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener
from .engine import market_date


class DataError(RuntimeError):
    pass


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise DataError("Redirect refused to protect credentials")


def load_env(path=".env"):
    """Simple KEY=value parser; never evaluates shell syntax or overwrites process env."""
    if Path(path).exists():
        for line in Path(path).read_text().splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.removeprefix("export ").split("=", 1)
            if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", key.strip()):
                os.environ.setdefault(key.strip(), value.strip().strip("\"'"))


def get_json(url, params=None, headers=None):
    if urlsplit(url).scheme != "https" or urlsplit(url).hostname not in {"data.alpaca.markets", "paper-api.alpaca.markets", "api.alpaca.markets", "api.massive.com", "api.stlouisfed.org", "api.tiingo.com"}:
        raise DataError("Provider URL outside allowlist")
    if params:
        url += ("&" if "?" in url else "?") + urlencode({k: v for k, v in params.items() if v is not None})
    request = Request(url, headers={"User-Agent": "safe-options-research/0.1", **(headers or {})}, method="GET")
    for attempt in range(3):
        try:
            with build_opener(NoRedirect()).open(request, timeout=20) as response:
                return json.load(response)
        except HTTPError as e:
            if e.code in (429, 500, 502, 503, 504) and attempt < 2:
                time.sleep(1 + attempt)
                continue
            raise DataError(f"HTTP {e.code}: check provider entitlement/credentials or service status") from None
        except (URLError, TimeoutError, OSError):
            raise DataError("Network unavailable or timed out") from None
        except (ValueError, TypeError):
            raise DataError("Provider returned invalid JSON") from None


def alpaca_headers():
    key, secret = os.getenv("APCA_API_KEY_ID"), os.getenv("APCA_API_SECRET_KEY")
    if not key or not secret:
        raise DataError("Alpaca credentials missing")
    return {"APCA-API-KEY-ID": key, "APCA-API-SECRET-KEY": secret}


def alpaca_base():
    return "https://paper-api.alpaca.markets" if os.getenv("ALPACA_PAPER", "true").lower() == "true" else "https://api.alpaca.markets"


def massive_headers():
    if not os.getenv("MASSIVE_API_KEY"):
        raise DataError("Massive credential missing")
    return {"Authorization": "Bearer " + os.environ["MASSIVE_API_KEY"]}


def optional_float(v):
    try:
        return float(v) if v is not None else None
    except (ValueError, TypeError):
        return None


def nano_time(v):
    try:
        return datetime.fromtimestamp(int(v) / 1e9, timezone.utc).isoformat()
    except (ValueError, TypeError, OverflowError, OSError):
        return None


def occ_parts(symbol):
    m = re.fullmatch(r"([A-Z.]+)(\d{6})([CP])(\d{8})", symbol.removeprefix("O:"))
    if not m:
        return None
    root, expiry, typ, strike = m.groups()
    return root, datetime.strptime(expiry, "%y%m%d").date().isoformat(), "call" if typ == "C" else "put", int(strike) / 1000


def alpaca_chain(symbol, start, end, feed="opra"):
    headers = alpaca_headers()
    params = {"expiration_date_gte": start, "expiration_date_lte": end, "limit": 1000, "feed": feed}
    snapshots, token = {}, None
    for _ in range(50):
        page = get_json(f"https://data.alpaca.markets/v1beta1/options/snapshots/{symbol}", {**params, "page_token": token}, headers)
        snapshots.update(page.get("snapshots", {}))
        token = page.get("next_page_token")
        if not token:
            break
    else:
        raise DataError("Alpaca chain pagination limit exceeded")
    metadata, token = {}, None
    for _ in range(50):
        page = get_json(alpaca_base() + "/v2/options/contracts", {"underlying_symbols": symbol, "expiration_date_gte": start,
                        "expiration_date_lte": end, "limit": 1000, "page_token": token, "show_deliverables": "true"}, headers)
        metadata.update({c["symbol"]: c for c in page.get("option_contracts", [])})
        token = page.get("next_page_token")
        if not token:
            break
    else:
        raise DataError("Alpaca contract pagination limit exceeded")
    result = []
    for name, s in snapshots.items():
        parsed = occ_parts(name)
        if not parsed:
            continue
        root, expiry, kind, strike = parsed
        q, m = s.get("latestQuote") or {}, metadata.get(name, {})
        result.append({"symbol": name, "expiry": expiry, "type": kind, "strike": strike,
                       "multiplier": optional_float(m.get("size")),
                       "standard": root == symbol and optional_float(m.get("size")) == 100 and m.get("underlying_symbol") == symbol and m.get("tradable") is True,
                       "bid": q.get("bp"), "ask": q.get("ap"), "bid_size": q.get("bs", 0), "ask_size": q.get("as", 0),
                       "timestamp": q.get("t"), "feed": feed, "open_interest": optional_float(m.get("open_interest")),
                       "delta": (s.get("greeks") or {}).get("delta"), "implied_volatility": s.get("impliedVolatility")})
    return result


def massive_chain(symbol, start, end):
    url = f"https://api.massive.com/v3/snapshot/options/{symbol}"
    params = {"expiration_date.gte": start, "expiration_date.lte": end, "limit": 250}
    result = []
    for _ in range(50):
        page = get_json(url, params, massive_headers())
        for s in page.get("results", []):
            d, q = s.get("details") or {}, s.get("last_quote") or {}
            name = d.get("ticker", "")
            parsed = occ_parts(name)
            result.append({"symbol": name, "expiry": d.get("expiration_date"), "type": d.get("contract_type"), "strike": d.get("strike_price"),
                           "multiplier": d.get("shares_per_contract"),
                           "standard": bool(parsed and parsed[0] == symbol and d.get("shares_per_contract") == 100 and not d.get("additional_underlyings")),
                           "bid": q.get("bid"), "ask": q.get("ask"), "bid_size": q.get("bid_size", 0), "ask_size": q.get("ask_size", 0),
                           "timestamp": nano_time(q.get("last_updated")), "feed": "real-time" if q.get("timeframe") == "REAL-TIME" else "delayed-or-unknown",
                           "open_interest": s.get("open_interest"), "delta": (s.get("greeks") or {}).get("delta"), "implied_volatility": s.get("implied_volatility")})
        url = page.get("next_url")
        if not url:
            return result
        if urlsplit(url).hostname != "api.massive.com":
            raise DataError("Unexpected pagination host")
        params = None
    raise DataError("Massive chain pagination limit exceeded")


def underlying_quote(symbol, feed=None):
    feed = feed or os.getenv("ALPACA_DATA_FEED", "sip")
    data = get_json("https://data.alpaca.markets/v2/stocks/quotes/latest", {"symbols": symbol, "feed": feed}, alpaca_headers())
    q = data.get("quotes", {}).get(symbol) or {}
    # Since 2025-11-03 Alpaca reports US stock quote sizes in shares, not round lots.
    return {"bid": q.get("bp"), "ask": q.get("ap"), "timestamp": q.get("t"), "feed": feed,
            "ask_size_shares": q.get("as") or 0}


def market_clock():
    c = get_json(alpaca_base() + "/v2/clock", headers=alpaca_headers())
    return {"market_open": c.get("is_open"), "market_timestamp": c.get("timestamp"), "next_open": c.get("next_open")}


def fred_rate():
    if not os.getenv("FRED_API_KEY"):
        raise DataError("FRED credential missing")
    r = get_json("https://api.stlouisfed.org/fred/series/observations", {"series_id": "DGS3MO", "api_key": os.environ["FRED_API_KEY"], "file_type": "json", "sort_order": "desc", "limit": 15})
    for row in r.get("observations", []):
        if row.get("value") not in (None, "."):
            return {"series": "DGS3MO", "date": row["date"], "annual_rate": float(row["value"]) / 100,
                    "note": "Treasury constant maturity yield; not a broker cash rate or guaranteed investment return"}
    raise DataError("No recent valid FRED rate")


def tiingo_history(symbol, start, end):
    if not os.getenv("TIINGO_API_TOKEN"):
        raise DataError("Tiingo credential missing")
    return get_json(f"https://api.tiingo.com/tiingo/daily/{symbol}/prices", {"startDate": start, "endDate": end}, {"Authorization": "Token " + os.environ["TIINGO_API_TOKEN"]})


def collect(symbols, policy, universe=None, provider="massive", option_feed="opra", stock_feed=None):
    now = datetime.now(timezone.utc)
    start, end = ((market_date(now) + timedelta(days=d)).isoformat() for d in (policy.min_dte, policy.max_dte))
    result = {"schema_version": 1, "mode": "live", "as_of": now.isoformat(), "provider": provider, "assets": {}, "errors": []}
    try:
        result.update(market_clock())
    except DataError as e:
        result["errors"].append("Market clock: " + str(e))
    if provider == "ibkr":
        from .ibkr import collect_ibkr
        try:
            assets, codes = collect_ibkr(symbols, start, end)
            result["assets"] = {s: {**(universe or {}).get(s, {}), **a} for s, a in assets.items()}
            result["ibkr_error_codes"] = codes
            if codes:
                meanings = {354: "requested market data is not subscribed", 10089: "additional API market-data subscription required", 10090: "part of requested data is not subscribed"}
                result["errors"].append("IBKR request errors: " + "; ".join(f"{c} ({meanings.get(c, 'check TWS API message log')})" for c in codes))
        except DataError as e:
            result["errors"].append(str(e))
        return result
    for symbol in symbols:
        if not re.fullmatch(r"[A-Z][A-Z.]{0,9}", symbol):
            raise ValueError("Invalid underlying symbol")
        try:
            q = underlying_quote(symbol, stock_feed)
            chain = massive_chain(symbol, start, end) if provider == "massive" else alpaca_chain(symbol, start, end, option_feed)
            result["assets"][symbol] = {**(universe or {}).get(symbol, {}), "underlying": q, "options": chain}
        except DataError as e:
            result["errors"].append(symbol + ": " + str(e))
    return result


def audit():
    names = ["APCA_API_KEY_ID", "APCA_API_SECRET_KEY", "MASSIVE_API_KEY", "FRED_API_KEY", "TIINGO_API_TOKEN", "IBKR_HOST", "IBKR_PORT"]
    result = {"credentials_present": {k: bool(os.getenv(k)) for k in names}, "checks": {}}
    today = datetime.now(timezone.utc).date()
    checks = {"alpaca_clock": market_clock, "alpaca_stock_sip": lambda: underlying_quote("SPY", "sip"),
              "alpaca_options_opra": lambda: get_json("https://data.alpaca.markets/v1beta1/options/snapshots/SPY", {"limit": 1, "feed": "opra"}, alpaca_headers()),
              "alpaca_options_indicative": lambda: get_json("https://data.alpaca.markets/v1beta1/options/snapshots/SPY", {"limit": 1, "feed": "indicative"}, alpaca_headers()),
              "massive_options": lambda: get_json("https://api.massive.com/v3/snapshot/options/SPY", {"limit": 1}, massive_headers()),
              "fred": fred_rate, "tiingo": lambda: tiingo_history("SPY", (today - timedelta(days=10)).isoformat(), today.isoformat())}
    for name, fn in checks.items():
        try:
            payload = fn()
            summary = {"status": "accessible"}
            if name == "alpaca_clock":
                summary.update(payload)
            elif name == "fred":
                summary.update(payload)
            elif name == "massive_options":
                rows = payload.get("results", [])
                summary.update({"records": len(rows), "quote_present": bool(rows and rows[0].get("last_quote")),
                                "quote_timeframe": ((rows[0].get("last_quote") or {}).get("timeframe") if rows else None)})
            elif name.startswith("alpaca_options"):
                summary["records"] = len(payload.get("snapshots", {}))
            elif name == "tiingo":
                summary["records"] = len(payload)
            result["checks"][name] = summary
        except DataError as e:
            result["checks"][name] = {"status": "unavailable", "reason": str(e)}
    try:
        with socket.create_connection((os.getenv("IBKR_HOST", "127.0.0.1"), int(os.getenv("IBKR_PORT", "7497"))), timeout=2):
            result["checks"]["ibkr"] = {"status": "TCP reachable", "note": "Connectivity only; use scan --provider ibkr to test read-only quote access."}
    except (OSError, ValueError):
        result["checks"]["ibkr"] = {"status": "unavailable", "reason": "Configured TWS/Gateway TCP endpoint unreachable"}
    return result


def demo_snapshot(now=None):
    """Intentionally synthetic $100 ETF, never disguised as a current ticker/quote."""
    now = now or datetime.now(timezone.utc)
    expiry = (market_date(now) + timedelta(days=35)).isoformat()
    options = []
    for kind, strike, bid, ask in [("put", 90, .80, .88), ("put", 95, 1.6, 1.7), ("call", 105, 1.5, 1.6), ("call", 110, .6, .66)]:
        options.append({"symbol": f"DEMO{expiry.replace('-', '')}{kind[0].upper()}{strike}", "expiry": expiry, "type": kind, "strike": strike,
                        "bid": bid, "ask": ask, "bid_size": 20, "ask_size": 20, "timestamp": now.isoformat(), "feed": "opra",
                        "open_interest": 500, "multiplier": 100, "standard": True, "delta": None, "implied_volatility": None})
    return {"schema_version": 1, "mode": "synthetic", "as_of": now.isoformat(), "market_open": True, "market_timestamp": now.isoformat(), "errors": [],
            "assets": {"DEMO": {"eligible": True, "risk_group": "us_equity", "events_reviewed_through": expiry, "corporate_action_pending": False,
                               "underlying": {"bid": 99.98, "ask": 100.02, "ask_size_shares": 10000, "timestamp": now.isoformat(), "feed": "sip"}, "options": options}}}
