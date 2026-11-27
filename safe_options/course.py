"""Educational option arithmetic and charts, isolated from investment screening.

Prices are USD/share; option quantities are signed integer contracts (100 shares).
Expiration bounds are exact piecewise-linear extrema, not sampled grid estimates.
"""
from dataclasses import dataclass, replace
from datetime import date
from math import erf, exp, inf, isfinite, log, pi, sqrt
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt


@dataclass(frozen=True)
class Leg:
    symbol: str
    kind: str
    strike: float
    expiry: str
    quantity: int
    premium: float
    basis: str = 'explicit exercise input'

    def __post_init__(self):
        if self.kind not in ('call', 'put') or not isfinite(self.strike) or self.strike <= 0:
            raise ValueError('Leg needs a valid call/put and positive strike')
        if isinstance(self.quantity, bool) or not isinstance(self.quantity, int) or self.quantity == 0:
            raise ValueError('Quantity must be a nonzero integer contract count')
        if not isfinite(self.premium) or self.premium < 0:
            raise ValueError('Premium must be finite and nonnegative')
        date.fromisoformat(self.expiry)


@dataclass(frozen=True)
class Position:
    name: str
    legs: tuple = ()
    shares: int = 0
    stock_entry: float = 0.0
    fee: float = 0.65  # per option contract, per side

    def __post_init__(self):
        if not isinstance(self.shares, int) or isinstance(self.shares, bool) or self.shares < 0:
            raise ValueError('Course stock holdings must be nonnegative whole shares')
        if not isfinite(self.stock_entry) or self.stock_entry < 0 or (self.shares and self.stock_entry <= 0):
            raise ValueError('Invalid stock entry')
        if not isfinite(self.fee) or self.fee < 0:
            raise ValueError('Invalid fee')

    @property
    def debit(self):
        return self.shares * self.stock_entry + sum(100 * l.quantity * l.premium for l in self.legs)

    @property
    def costs(self):
        # Reserve opening + closing fees even if a contract is ultimately exercised.
        return 2 * self.fee * sum(abs(l.quantity) for l in self.legs)


def intrinsic(kind, strike, prices):
    p = np.asarray(prices, dtype=float)
    if kind not in ('call', 'put') or np.any(~np.isfinite(p)) or np.any(p < 0):
        raise ValueError('Invalid option kind or stock scenario')
    return np.maximum(p - strike if kind == 'call' else strike - p, 0)


def expiration_pnl(position, prices):
    if len({l.expiry for l in position.legs}) > 1:
        raise ValueError('Mixed expirations need a common-date valuation model; use horizon_pnl')
    p = np.asarray(prices, dtype=float)
    if np.any(~np.isfinite(p)) or np.any(p < 0):
        raise ValueError('Stock scenarios must be finite and nonnegative')
    value = position.shares * p
    for leg in position.legs:
        value = value + 100 * leg.quantity * intrinsic(leg.kind, leg.strike, p)
    return value - position.debit - position.costs


def bounds(position):
    knots = sorted({0.0, *(l.strike for l in position.legs)})
    values = expiration_pnl(position, knots)
    slope = position.shares + 100 * sum(l.quantity for l in position.legs if l.kind == 'call')
    worst = -inf if slope < 0 else float(min(values))
    best = inf if slope > 0 else float(max(values))
    roots = []
    for i in range(len(knots)-1):
        if abs(values[i]) < 1e-8:
            roots.append(knots[i])
        if values[i] * values[i+1] < 0:
            roots.append(knots[i] - values[i] * (knots[i+1]-knots[i]) / (values[i+1]-values[i]))
    if abs(values[-1]) < 1e-8:
        roots.append(knots[-1])
    if slope and -values[-1] / slope > 0:
        roots.append(knots[-1] - values[-1] / slope)
    return {'max_loss': max(0., -worst), 'max_profit': max(0., best),
            'breakevens': sorted(set(round(float(r), 6) for r in roots)), 'tail_delta_shares': slope}


def chain_frame(bundle):
    frame = pd.DataFrame(bundle['options']).copy()
    frame['dte'] = (pd.to_datetime(frame.expiry) - pd.Timestamp(bundle['observation_date'])).dt.days
    frame['moneyness'] = frame.strike / bundle['stock']['reference_price']
    frame['open_interest'] = pd.to_numeric(frame.open_interest, errors='coerce')
    frame['spread'] = pd.to_numeric(frame.ask, errors='coerce') - pd.to_numeric(frame.bid, errors='coerce')
    return frame.sort_values(['expiry', 'type', 'strike']).reset_index(drop=True)


def choose(frame, kind, strike, expiry):
    rows = frame[(frame.type == kind) & (frame.expiry == expiry)]
    if rows.empty:
        raise ValueError('Requested option type/expiration unavailable')
    return rows.iloc[(rows.strike - strike).abs().argsort().iloc[0]]


def from_row(row, quantity=1, slippage=.02):
    if not isfinite(slippage) or slippage < 0:
        raise ValueError('Slippage must be nonnegative')
    quote = row.ask if quantity > 0 else row.bid
    if pd.notna(quote) and quote > 0:
        reference = float(quote)
        basis = 'ask for buy / bid for sell + adverse slippage assumption'
    else:
        reference = float(row.reference_price)
        basis = 'observed daily trade close + hypothetical adverse slippage; no bid/ask available'
    # Do not turn a tiny sell premium negative; failing is preferable to inventing a quote.
    premium = reference + (slippage if quantity > 0 else -slippage)
    if premium < 0:
        raise ValueError('Sell premium is smaller than assumed slippage; choose another contract')
    return Leg(row.symbol, row.type, float(row.strike), row.expiry, quantity, premium, basis)


def example_book(bundle, fee=.65, slippage=.02):
    f = chain_frame(bundle)
    spot = bundle['stock']['reference_price']
    suitable = []
    for expiry in sorted(f.expiry.unique()):
        rows = f[f.expiry == expiry]
        shared = sorted(set(rows[rows.type == 'call'].strike) & set(rows[rows.type == 'put'].strike))
        if len(shared) >= 5:
            suitable.append((expiry, shared))
    expiry, strikes = min(suitable, key=lambda item: abs((date.fromisoformat(item[0])-date.fromisoformat(bundle['observation_date'])).days-30))
    middle = min(range(2, len(strikes)-2), key=lambda i: abs(strikes[i]-spot))
    lo2, lo, atm, hi, hi2 = strikes[middle-2:middle+3]
    def leg(kind, k, q=1, e=expiry):
        row = choose(f, kind, k, e)
        if row.strike != k:
            raise ValueError('Required exact strike absent')
        return from_row(row, q, slippage)
    stock_ask = bundle['stock'].get('ask')
    stock_entry = float(stock_ask) if stock_ask and stock_ask > 0 else spot
    def pos(name, legs=(), shares=0):
        return Position(name, tuple(legs), shares, stock_entry, fee)
    book = {
        'stock': pos('100 NVDA shares', shares=100),
        'long_call': pos('Long call', [leg('call', atm)]),
        'long_put': pos('Long put', [leg('put', atm)]),
        'short_call': pos('Uncovered short call — risk demonstration', [leg('call', atm, -1)]),
        'short_put': pos('Short put', [leg('put', atm, -1)]),
        'covered_call': pos('Covered call', [leg('call', hi, -1)], 100),
        'cash_put': pos('Cash-secured put', [leg('put', lo, -1)]),
        'protective_put': pos('Protective put', [leg('put', lo)], 100),
        'collar': pos('Collar', [leg('put', lo), leg('call', hi, -1)], 100),
        'bull_call': pos('Bull call debit spread', [leg('call', atm), leg('call', hi, -1)]),
        'bear_put': pos('Bear put debit spread', [leg('put', atm), leg('put', lo, -1)]),
        'bull_put': pos('Bull put credit spread', [leg('put', lo), leg('put', atm, -1)]),
        'bear_call': pos('Bear call credit spread', [leg('call', hi), leg('call', atm, -1)]),
        'straddle': pos('Long straddle', [leg('put', atm), leg('call', atm)]),
        'strangle': pos('Long strangle', [leg('put', lo), leg('call', hi)]),
        'condor': pos('Iron condor', [leg('put', lo2), leg('put', lo, -1), leg('call', hi, -1), leg('call', hi2)]),
        'iron_butterfly': pos('Iron butterfly', [leg('put', lo), leg('put', atm, -1), leg('call', atm, -1), leg('call', hi)]),
        'call_butterfly': pos('Long call butterfly', [leg('call', lo), leg('call', atm, -2), leg('call', hi)])}
    later = [(e, ks) for e, ks in suitable if e > expiry and atm in ks]
    if later:
        far, far_strikes = later[0]
        lower = max((k for k in far_strikes if k < atm), default=None)
        book['calendar'] = pos('Long call calendar', [leg('call', atm, -1), leg('call', atm, 1, far)])
        if lower is not None:
            book['diagonal'] = pos('Call diagonal', [leg('call', atm, -1), leg('call', lower, 1, far)])
    return book


def leg_table(position):
    return pd.DataFrame([{'contract': l.symbol, 'action': 'BUY' if l.quantity > 0 else 'SELL',
                         'contracts': abs(l.quantity), 'type': l.kind, 'strike': l.strike, 'expiry': l.expiry,
                         'premium_per_share': l.premium, 'entry_cash_flow_USD': -100*l.quantity*l.premium,
                         'price_basis': l.basis} for l in position.legs])


def comparison(positions):
    return pd.DataFrame([{'strategy': p.name, 'entry_debit_USD': p.debit, 'fee_reserve_USD': p.costs,
                          **bounds(p)} for p in positions]).set_index('strategy')


def payoff_plot(positions, spot, title='Expiration P/L — fixed entry assumptions'):
    knots = [l.strike for p in positions for l in p.legs]
    breaks = [r for p in positions for r in bounds(p)['breakevens']]
    center = [spot, *knots, *[r for r in breaks if .5*spot < r < 1.5*spot]]
    near_min, near_max = max(0, min(center)-.07*spot), max(center)+.07*spot
    limits = [(0, max([1.6*spot, *knots])), (near_min, near_max)]
    fig, axes = plt.subplots(1, 2, figsize=(13, 5.5))
    for ax, (low, high) in zip(axes, limits):
        grid = np.unique(np.r_[np.linspace(low, high, 650), [k for k in knots if low <= k <= high]])
        for p in positions:
            line, = ax.plot(grid, expiration_pnl(p, grid), label=p.name, lw=2)
            roots = [r for r in bounds(p)['breakevens'] if low <= r <= high]
            ax.scatter(roots, np.zeros(len(roots)), color=line.get_color(), s=25, zorder=5)
        ax.axhline(0, color='black', lw=.8)
        ax.axvline(spot, color='gray', ls=':', label='Observed stock reference')
        ax.set(xlabel='NVDA stock at expiration (USD)', ylabel='P/L per position (USD)', xlim=(low, high))
        ax.grid(alpha=.2)
    for k in sorted(set(knots)):
        axes[1].axvline(k, color='gray', alpha=.25, lw=.7)
        axes[1].text(k, .98, f'{k:g}', transform=axes[1].get_xaxis_transform(),
                     ha='center', va='top', fontsize=7, color='dimgray')
    axes[0].set_title('Full downside and extended upside', fontsize=10)
    axes[1].set_title('Near the strikes · dots = breakevens', fontsize=10)
    axes[0].legend(fontsize=7)
    fig.suptitle(title, fontsize=13)
    fig.tight_layout(rect=(0, .02, 1, .95))
    return fig


def norm_cdf(x):
    return .5*(1+erf(x/sqrt(2)))


def bsm(kind, spot, strike, years, rate, volatility, dividend=0.):
    """European continuous-dividend benchmark, not an American exercise/fill model."""
    values = [spot, strike, years, rate, volatility, dividend]
    if not all(isfinite(v) for v in values) or spot < 0 or strike <= 0 or years < 0 or volatility <= 0 or kind not in ('call', 'put'):
        raise ValueError('Invalid pricing model input')
    if years == 0:
        return float(intrinsic(kind, strike, spot))
    if spot == 0:
        return 0. if kind == 'call' else strike*exp(-rate*years)
    d1 = (log(spot/strike)+(rate-dividend+volatility**2/2)*years)/(volatility*sqrt(years))
    d2 = d1-volatility*sqrt(years)
    if kind == 'call':
        return spot*exp(-dividend*years)*norm_cdf(d1)-strike*exp(-rate*years)*norm_cdf(d2)
    return strike*exp(-rate*years)*norm_cdf(-d2)-spot*exp(-dividend*years)*norm_cdf(-d1)


def greeks(leg, spot, years, rate, volatility, dividend=0.):
    if years <= 0 or spot <= 0:
        raise ValueError('Greeks need positive spot and time')
    d1 = (log(spot/leg.strike)+(rate-dividend+volatility**2/2)*years)/(volatility*sqrt(years))
    d2 = d1-volatility*sqrt(years)
    density = exp(-.5*d1*d1)/sqrt(2*pi)
    disc = exp(-dividend*years)
    delta = disc*(norm_cdf(d1) if leg.kind == 'call' else norm_cdf(d1)-1)
    gamma = disc*density/(spot*volatility*sqrt(years))
    vega = spot*disc*density*sqrt(years)/100
    base = -spot*disc*density*volatility/(2*sqrt(years))
    if leg.kind == 'call':
        theta = base-rate*leg.strike*exp(-rate*years)*norm_cdf(d2)+dividend*spot*disc*norm_cdf(d1)
    else:
        theta = base+rate*leg.strike*exp(-rate*years)*norm_cdf(-d2)-dividend*spot*disc*norm_cdf(-d1)
    return {'delta_per_share': delta, 'gamma_per_USD': gamma, 'vega_per_vol_point': vega, 'theta_per_day': theta/365}


def implied_vol(leg, spot, years, rate, dividend=0.):
    low, high = .0001, 5.
    if years <= 0:
        return np.nan
    if not bsm(leg.kind, spot, leg.strike, years, rate, low, dividend) <= leg.premium <= bsm(leg.kind, spot, leg.strike, years, rate, high, dividend):
        return np.nan
    for _ in range(80):
        mid = (low+high)/2
        if bsm(leg.kind, spot, leg.strike, years, rate, mid, dividend) < leg.premium:
            low = mid
        else:
            high = mid
    return (low+high)/2


def horizon_pnl(position, prices, horizon, rate=.04, volatility=.5, dividend=0.):
    day = date.fromisoformat(horizon)
    if any(date.fromisoformat(l.expiry) < day for l in position.legs):
        raise ValueError('Horizon after a leg expired requires a cash-flow/assignment ledger')
    result = []
    for s in prices:
        value = position.shares*s
        for leg in position.legs:
            years = (date.fromisoformat(leg.expiry)-day).days/365
            value += 100*leg.quantity*bsm(leg.kind, s, leg.strike, years, rate, volatility, dividend)
        result.append(value-position.debit-position.costs)
    return np.array(result)


def funding(position):
    """Teaching reservation; not broker margin. Reject uncovered tails.

    Single expiry option spreads reserve maximum expiration loss. Temporary gross
    assignment cash is reported independently because that reservation may not fund it.
    """
    b = bounds(position)
    if not isfinite(b['max_loss']):
        return inf
    puts = [l for l in position.legs if l.kind == 'put']
    if not position.shares and len(position.legs) == 1 and puts and puts[0].quantity < 0:
        return 100*abs(puts[0].quantity)*puts[0].strike+position.costs
    if position.shares:
        return position.shares*position.stock_entry+sum(100*l.quantity*l.premium for l in position.legs if l.quantity > 0)+position.costs
    return max(b['max_loss'], position.debit+position.costs, 0.)


def size_position(position, capital, risk_fraction=.02, allocation_fraction=.25):
    if not isfinite(capital) or capital <= 0 or not 0 < risk_fraction <= 1 or not 0 < allocation_fraction <= 1:
        raise ValueError('Invalid capital/risk/allocation')
    risk, cash = bounds(position)['max_loss'], funding(position)
    if not isfinite(risk) or not isfinite(cash) or risk <= 0 or cash <= 0:
        return 0
    return max(0, min(int(capital*risk_fraction//risk), int(capital*allocation_fraction//cash)))


def assignment_ledger(position, terminal, starting_cash):
    """Explicit expiration scenario: all ITM legs exercise, OTM/ATM expire.

    No claim that assignment is certain. No early-assignment or after-hours model.
    Fees are reserved once at inception to reconcile exactly with expiration_pnl.
    """
    expiration_pnl(position, terminal)  # validation, including common expiration
    cash = starting_cash-position.debit-position.costs
    shares = position.shares
    rows = [{'event': 'Entry + fee reserve', 'cash': cash, 'shares': shares}]
    for leg in position.legs:
        itm = terminal > leg.strike if leg.kind == 'call' else terminal < leg.strike
        if itm:
            change = 100*leg.quantity*(1 if leg.kind == 'call' else -1)
            shares += change
            cash -= change*leg.strike
        rows.append({'event': leg.symbol + (' exercised/assigned (scenario)' if itm else ' expires (scenario)'),
                     'cash': cash, 'shares': shares})
    rows.append({'event': 'Terminal marked equity', 'cash': cash, 'shares': shares,
                 'equity': cash+shares*terminal, 'pnl': cash+shares*terminal-starting_cash})
    return pd.DataFrame(rows)
