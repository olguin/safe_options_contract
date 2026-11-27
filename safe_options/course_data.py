"""Read-only, real-data course bundles. No synthetic or indicative price fallback.

A historical bar close is a transaction aggregate, never a bid/ask or promised fill.
The existing recommendation engine and its stricter gates are not modified.
"""
from datetime import datetime, time, timedelta, timezone
import hashlib
import json
import math
from pathlib import Path
import re
from zoneinfo import ZoneInfo

from .data import DataError, alpaca_base, alpaca_headers, get_json, load_env, occ_parts, tiingo_history, underlying_quote

NY = ZoneInfo('America/New_York')


def completed_day(now):
    local = now.astimezone(NY)
    # Conservatively wait until 17:00 NY for a completed daily session.
    # Weekends/holidays are resolved by actual provider observations, not guessed.
    return local.date() if local.hour >= 17 else local.date() - timedelta(days=1)


def finite_positive(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and value > 0


def paged(url, params, field):
    """Pagination applies to the entire response, including all requested symbols."""
    token = None
    result = [] if field == 'option_contracts' else {}
    for _ in range(60):
        page = get_json(url, {**params, 'page_token': token}, alpaca_headers())
        rows = page.get(field, [] if isinstance(result, list) else {})
        if isinstance(result, list):
            result.extend(rows)
        else:
            for symbol, bars in rows.items():
                result.setdefault(symbol, []).extend(bars)
        token = page.get('next_page_token')
        if not token:
            return result
    raise DataError('Course data pagination exceeded 60 pages; narrow the interval')


def stock_history(symbol, now, attempts):
    start = (now - timedelta(days=550)).date().isoformat()
    end = completed_day(now).isoformat()
    end_stamp = datetime.combine(completed_day(now), time(23, 59, 59), NY).isoformat()
    try:
        rows = tiingo_history(symbol, start, end)
        out = [{'date': r['date'][:10], 'close': r['close'], 'adjusted_close': r.get('adjClose'),
                'volume': r.get('volume'), 'split_factor': r.get('splitFactor'), 'dividend': r.get('divCash')}
               for r in rows if finite_positive(r.get('close'))]
        if len(out) >= 30:
            return sorted(out, key=lambda r: r['date']), 'Tiingo daily; raw and adjusted closes'
        attempts.append('Tiingo: fewer than 30 stock observations')
    except DataError as exc:
        attempts.append('Tiingo: ' + str(exc))
    for feed in ('sip', 'iex'):
        try:
            bars = paged('https://data.alpaca.markets/v2/stocks/bars',
                         {'symbols': symbol, 'timeframe': '1Day', 'start': start,
                          'end': end_stamp, 'adjustment': 'all', 'feed': feed, 'limit': 10000}, 'bars')
            adjusted = {r['t'][:10]: r['c'] for r in bars.get(symbol, [])}
            raw = paged('https://data.alpaca.markets/v2/stocks/bars',
                        {'symbols': symbol, 'timeframe': '1Day', 'start': start,
                         'end': end_stamp, 'adjustment': 'raw', 'feed': feed, 'limit': 10000}, 'bars')
            out = [{'date': r['t'][:10], 'close': r['c'], 'adjusted_close': adjusted.get(r['t'][:10]),
                    'volume': r.get('v')} for r in raw.get(symbol, []) if finite_positive(r.get('c'))]
            if len(out) >= 30:
                return sorted(out, key=lambda r: r['date']), f'Alpaca daily {feed}; raw and adjusted closes'
        except DataError as exc:
            attempts.append('Alpaca stock history ' + feed + ': ' + str(exc))
    raise DataError('No real stock history: ' + '; '.join(attempts))


def standard_contract(c, symbol):
    parsed = occ_parts(c.get('symbol', ''))
    # Reject adjusted roots and nonstandard deliverables. Provider metadata is retained.
    deliverables = c.get('deliverables')
    delivery_ok = not deliverables or (len(deliverables) == 1
        and deliverables[0].get('type') == 'equity'
        and deliverables[0].get('symbol') == symbol
        and str(deliverables[0].get('amount')) in ('100', '100.0'))
    return bool(parsed and parsed[0] == symbol and c.get('underlying_symbol') == symbol
                and str(c.get('size')) in ('100', '100.0') and c.get('tradable') is True
                and c.get('type') in ('call', 'put') and delivery_ok)


def select_contracts(contracts, symbol, spot, today):
    clean = [c for c in contracts if standard_contract(c, symbol)]
    expiries = sorted(set(c['expiration_date'] for c in clean))
    if not expiries:
        raise DataError('No verified standard contracts available')
    targets = [today + timedelta(days=n) for n in (30, 60, 120)]
    selected_expiries = sorted({min(expiries, key=lambda e: abs((datetime.fromisoformat(e).date() - t).days)) for t in targets})
    selected = []
    for expiry in selected_expiries:
        rows = [c for c in clean if c['expiration_date'] == expiry]
        calls = {float(c['strike_price']) for c in rows if c['type'] == 'call'}
        puts = {float(c['strike_price']) for c in rows if c['type'] == 'put'}
        strikes = sorted(calls & puts, key=lambda k: abs(k - spot))[:17]
        selected.extend(c for c in rows if float(c['strike_price']) in strikes)
    return selected


def capture(symbol='NVDA'):
    if not re.fullmatch(r'[A-Z][A-Z.]{0,9}', symbol):
        raise ValueError('Invalid stock symbol')
    now = datetime.now(timezone.utc)
    today = now.astimezone(NY).date()
    attempts = []
    history, history_source = stock_history(symbol, now, attempts)
    contracts = paged(alpaca_base() + '/v2/options/contracts',
                      {'underlying_symbols': symbol, 'expiration_date_gte': (today + timedelta(days=14)).isoformat(),
                       'expiration_date_lte': (today + timedelta(days=180)).isoformat(),
                       'limit': 1000, 'show_deliverables': 'true'}, 'option_contracts')
    contracts = select_contracts(contracts, symbol, history[-1]['close'], today)
    names = [c['symbol'] for c in contracts]
    quotes = {}
    stock = None
    try:
        stock = underlying_quote(symbol, 'sip')
        for start in range(0, len(names), 100):
            result = get_json('https://data.alpaca.markets/v1beta1/options/quotes/latest',
                              {'symbols': ','.join(names[start:start+100]), 'feed': 'opra'}, alpaca_headers())
            quotes.update(result.get('quotes', {}))
    except DataError as exc:
        attempts.append('Live SIP/OPRA: ' + str(exc))
    def current_quote(q, bid='bp', ask='ap', stamp='t'):
        try:
            age = (datetime.now(timezone.utc) - datetime.fromisoformat(q[stamp].replace('Z', '+00:00'))).total_seconds()
            return finite_positive(q[bid]) and finite_positive(q[ask]) and q[bid] <= q[ask] and -5 <= age <= 120
        except (KeyError, ValueError, TypeError):
            return False
    live = []
    if stock and current_quote(stock, 'bid', 'ask', 'timestamp'):
        stock_time = datetime.fromisoformat(stock['timestamp'].replace('Z', '+00:00'))
        for c in contracts:
            q = quotes.get(c['symbol'], {})
            if current_quote(q) and abs((datetime.fromisoformat(q['t'].replace('Z', '+00:00')) - stock_time).total_seconds()) <= 30:
                live.append({**normalize_contract(c), 'reference_price': (q['bp'] + q['ap']) / 2,
                             'bid': q['bp'], 'ask': q['ap'], 'bid_size': q.get('bs'), 'ask_size': q.get('as'),
                             'observed_at': q['t'], 'price_basis': 'OPRA bid/ask', 'volume': None})
    # Retrieve actual historical option bars even with live quotes, for lesson 18.
    bars = {}
    for start in range(0, len(names), 100):
        try:
            result = paged('https://data.alpaca.markets/v1beta1/options/bars',
                           {'symbols': ','.join(names[start:start+100]), 'timeframe': '1Day',
                            'start': (today - timedelta(days=21)).isoformat(),
                            'end': (now - timedelta(minutes=20)).isoformat(), 'limit': 10000}, 'bars')
            bars.update(result)
        except DataError as exc:
            attempts.append('Historical option bars: ' + str(exc))
            break
    if sufficient_chain(live):
        options = live
        basis = 'live_opra'
        observation_date = today.isoformat()
        stock_ref = {'reference_price': (stock['bid'] + stock['ask']) / 2, **stock,
                     'observed_at': stock['timestamp'], 'price_basis': 'SIP bid/ask'}
    else:
        attempts.append('Live coverage insufficient or stale; using completed-session transaction bars')
        hist_by_date = {r['date']: r for r in history}
        # Use only sessions present in both stock and option history and before today.
        dates = sorted({r['t'][:10] for rows in bars.values() for r in rows
                        if r['t'][:10] in hist_by_date and r['t'][:10] <= completed_day(now).isoformat()}, reverse=True)
        options = []
        for day in dates:
            chosen = []
            for c in contracts:
                rows = [r for r in bars.get(c['symbol'], []) if r['t'][:10] == day
                        and finite_positive(r.get('c')) and r.get('v', 0) > 0]
                if rows:
                    b = rows[-1]
                    chosen.append({**normalize_contract(c), 'reference_price': b['c'], 'bid': None, 'ask': None,
                                   'observed_at': b['t'], 'price_basis': 'historical daily trade-bar close',
                                   'volume': b.get('v')})
            if sufficient_chain(chosen):
                options = chosen
                observation_date = day
                break
        if not options:
            raise DataError('No adequate real option observations. Need calls/puts at >=5 shared strikes and >=2 expiries. '
                            'Configure Alpaca historical options access and rerun. ' + '; '.join(attempts))
        basis = 'historical_trade_bars'
        stock_ref = {'reference_price': hist_by_date[observation_date]['close'], 'bid': None, 'ask': None,
                     'observed_at': observation_date, 'price_basis': 'raw stock daily close; ' + history_source}
    bundle = {'schema_version': 1, 'symbol': symbol, 'captured_at': datetime.now(timezone.utc).isoformat(), 'observation_date': observation_date,
              'basis': basis, 'provider': 'Alpaca options; ' + history_source, 'stock': stock_ref,
              'options': options, 'stock_history': history, 'option_bars': bars, 'attempts': attempts,
              'scope': 'Bounded sample: up to 17 shared strikes at expirations nearest 30/60/120 days; not the full chain',
              'limitations': ['Educational input, not an execution recommendation.',
                 'Daily option closes are last transactions in each bar, not simultaneous closing quotes or guaranteed fills.',
                 'Daily timestamps identify the bar/session, not the last trade time. Same date does not establish intraday synchronization.',
                 'Metadata/open interest are captured now; do not treat them as point-in-time historical selection data.',
                 'No invented bid/ask, implied volatility or missing observations; models are labeled separately.']}
    validate_bundle(bundle)
    return bundle


def normalize_contract(c):
    return {'symbol': c['symbol'], 'expiry': c['expiration_date'], 'type': c['type'],
            'strike': float(c['strike_price']), 'multiplier': 100, 'standard': True,
            'open_interest': c.get('open_interest'), 'open_interest_date': c.get('open_interest_date')}


def sufficient_chain(rows):
    shared = []
    for expiry in sorted({r['expiry'] for r in rows}):
        calls = {r['strike'] for r in rows if r['expiry'] == expiry and r['type'] == 'call'}
        puts = {r['strike'] for r in rows if r['expiry'] == expiry and r['type'] == 'put'}
        shared.append(len(calls & puts))
    return sum(n >= 5 for n in shared) >= 2


def validate_bundle(bundle, symbol=None):
    if bundle.get('schema_version') != 1 or bundle.get('basis') not in ('live_opra', 'historical_trade_bars'):
        raise DataError('Unsupported course bundle: only observed market data is allowed')
    if symbol and bundle.get('symbol') != symbol:
        raise DataError('Cached bundle does not match requested symbol')
    if not finite_positive(bundle['stock']['reference_price']) or not sufficient_chain(bundle['options']):
        raise DataError('Course bundle lacks valid stock/option coverage')
    for row in bundle['options']:
        if not finite_positive(row['reference_price']) or row.get('multiplier') != 100 or row.get('standard') is not True:
            raise DataError('Invalid/nonstandard contract in course bundle')
        parsed = occ_parts(row['symbol'])
        if not parsed or parsed != (bundle['symbol'], row['expiry'], row['type'], row['strike']):
            raise DataError('Contract symbol disagrees with bundle metadata')
        if row['expiry'] <= bundle['observation_date']:
            raise DataError('Contract expired at observation time')
        if bundle['basis'] == 'historical_trade_bars' and row['observed_at'][:10] != bundle['observation_date']:
            raise DataError('Mixed historical sessions in course entry data')
    return bundle


def digest(bundle):
    return hashlib.sha256(json.dumps(bundle, sort_keys=True, allow_nan=False).encode()).hexdigest()


def load_course(root, symbol='NVDA', mode='auto'):
    """auto refreshes once per six hours; replay is offline; refresh must succeed.

    Cached data retains its original dates forever. A cache is never labeled live.
    """
    if mode not in ('auto', 'refresh', 'replay'):
        raise ValueError('COURSE_DATA_MODE must be auto, refresh or replay')
    if not re.fullmatch(r'[A-Z][A-Z.]{0,9}', symbol):
        raise ValueError('Invalid stock symbol')
    root = Path(root)
    load_env(root / '.env')
    directory = root / 'data/course' / symbol
    latest = directory / 'latest.json'
    cached = validate_bundle(json.loads(latest.read_text()), symbol) if latest.exists() else None
    if mode == 'replay':
        if cached is None:
            raise DataError('No real course bundle cached. Run: .venv/bin/python scripts/course_data.py refresh')
        return {**cached, 'load_status': 'REPLAY of captured data', 'bundle_sha256': digest(cached)}
    now = datetime.now(timezone.utc)
    if mode == 'auto' and cached:
        age = (now - datetime.fromisoformat(cached['captured_at'])).total_seconds()
        if 0 <= age < 21600:
            return {**cached, 'load_status': 'CACHED observation (six-hour refresh window)', 'bundle_sha256': digest(cached)}
    try:
        bundle = capture(symbol)
    except DataError as exc:
        if mode == 'refresh' or cached is None:
            raise
        return {**cached, 'load_status': 'STALE CACHE: refresh failed; ' + str(exc), 'bundle_sha256': digest(cached)}
    directory.mkdir(parents=True, exist_ok=True)
    raw = json.dumps(bundle, indent=2, allow_nan=False) + '\n'
    stamp = now.strftime('%Y%m%dT%H%M%S%fZ')
    (directory / (stamp + '.json')).write_text(raw)
    temporary = directory / 'latest.tmp'
    temporary.write_text(raw)
    temporary.replace(latest)
    return {**bundle, 'load_status': 'NEW provider capture', 'bundle_sha256': digest(bundle)}
