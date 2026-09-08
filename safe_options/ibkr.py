"""Optional read-only IBKR quotes, isolated in a thread for notebook event loops."""
import asyncio
import logging
import os
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from math import isfinite

from .data import DataError


def collect_ibkr(symbols, start, end):
    # IB's synchronous convenience calls need their own event loop in Jupyter.
    with ThreadPoolExecutor(max_workers=1) as executor:
        return executor.submit(_collect, symbols, start, end).result()


def _collect(symbols, start, end):
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        from ib_async import IB, Stock, Option, StartupFetch
    except ImportError:
        loop.close()
        raise DataError("IBKR adapter requires: uv sync --extra notebooks --extra brokers") from None
    ib = IB()
    ib.RequestTimeout = 20
    logger = logging.getLogger("ib_async")
    old_level = logger.level
    logger.setLevel(logging.CRITICAL)  # Do not expose account sync or raw broker errors.
    codes, subscriptions = set(), []
    ib.errorEvent += lambda req, code, message, contract: codes.add(code)
    output = {}
    def clean(value):
        return float(value) if isinstance(value, (int, float)) and isfinite(value) and value >= 0 else None
    def watch(contract, generic=""):
        ticker = ib.reqMktData(contract, genericTickList=generic, snapshot=False, regulatorySnapshot=False)
        subscriptions.append(contract)
        times = {}
        def updated(t):
            for tick in t.ticks:
                if tick.tickType in (1, 2):
                    times[tick.tickType] = tick.time
        ticker.updateEvent += updated
        return ticker, times
    def quote(ticker, times):
        # Receipt time of bid AND ask updates, not exchange timestamp or a Greek tick.
        stamp = min(times.values()).isoformat() if len(times) == 2 else None
        return {"bid": clean(ticker.bid), "ask": clean(ticker.ask), "timestamp": stamp,
                "timestamp_basis": "IBKR bid/ask receipt time; exchange time unavailable",
                "feed": "real-time" if ticker.marketDataType == 1 else "frozen-or-delayed",
                "bid_size": clean(ticker.bidSize) or 0, "ask_size": clean(ticker.askSize) or 0}
    try:
        client = int(os.getenv("IBKR_CLIENT_ID", "42"))
        if client == 0:
            raise DataError("Use a nonzero IBKR_CLIENT_ID for isolated read-only research")
        ib.connect(os.getenv("IBKR_HOST", "127.0.0.1"), int(os.getenv("IBKR_PORT", "7497")), clientId=client,
                   timeout=10, readonly=True, fetchFields=StartupFetch(0))
        ib.reqMarketDataType(1)
        for symbol in symbols:
            stocks = ib.qualifyContracts(Stock(symbol, "SMART", "USD"))
            if not stocks:
                raise DataError("IBKR underlying qualification failed")
            stock = stocks[0]
            ticker, times = watch(stock)
            ib.sleep(3)
            spot = clean(ticker.marketPrice()) or clean(ticker.close)
            if not spot:
                output[symbol] = {"underlying": quote(ticker, times), "options": [], "adapter_note": "No price available for chain discovery"}
                continue
            chains = ib.reqSecDefOptParams(symbol, "", "STK", stock.conId)
            chains = [c for c in chains if c.exchange == "SMART" and c.tradingClass == symbol and c.multiplier == "100"]
            if not chains:
                raise DataError("IBKR standard SMART chain unavailable")
            chain = chains[0]
            expiries = sorted(e for e in chain.expirations if start.replace("-", "") <= e <= end.replace("-", ""))[:2]
            # Bounded sample: nearest four puts/calls around 95%/105% spot, two expirations.
            put_strikes = sorted([s for s in chain.strikes if .85 * spot <= s <= spot], key=lambda s: abs(s - .95 * spot))[:4]
            call_strikes = sorted([s for s in chain.strikes if spot <= s <= 1.15 * spot], key=lambda s: abs(s - 1.05 * spot))[:4]
            requested = [Option(symbol, e, strike, right, "SMART", multiplier="100", currency="USD", tradingClass=symbol)
                         for e in expiries for right, strikes in [("P", put_strikes), ("C", call_strikes)] for strike in strikes]
            qualified = ib.qualifyContracts(*requested) if requested else []
            watched = [(c, *watch(c, "100,101,106")) for c in qualified]
            ib.sleep(8)
            options = []
            for c, t, qt in watched:
                g = t.modelGreeks
                expiry = datetime.strptime(c.lastTradeDateOrContractMonth[:8], "%Y%m%d").date().isoformat()
                options.append({**quote(t, qt), "symbol": c.localSymbol.replace(" ", ""), "expiry": expiry,
                                "type": "put" if c.right == "P" else "call", "strike": c.strike,
                                "multiplier": int(c.multiplier), "standard": c.multiplier == "100" and c.tradingClass == symbol,
                                "open_interest": clean(t.putOpenInterest if c.right == "P" else t.callOpenInterest),
                                "delta": g.delta if g and isfinite(g.delta) else None,
                                "implied_volatility": clean(g.impliedVol) if g else None})
            u = quote(ticker, times)
            u["ask_size_shares"] = u["ask_size"]  # Modern TWS stock sizes are shares.
            output[symbol] = {"underlying": u, "options": options,
                              "adapter_note": "Sample: two nearest eligible expirations, four strikes per side around 95%/105% spot. Quote timestamps are receipt times."}
            for contract in list(subscriptions):
                ib.cancelMktData(contract)
            subscriptions.clear()
        return output, sorted(c for c in codes if c not in (2104, 2106, 2107, 2108, 2158))
    except DataError:
        raise
    except Exception:
        raise DataError("IBKR read-only quote request failed; check TWS API settings, client ID and market-data subscriptions") from None
    finally:
        if ib.isConnected():
            for c in subscriptions:
                ib.cancelMktData(c)
            ib.disconnect()
        logger.setLevel(old_level)
        loop.close()
