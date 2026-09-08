import copy
import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone, date
from pathlib import Path
from unittest.mock import patch

from safe_options.data import demo_snapshot, occ_parts, get_json, DataError, alpaca_chain, underlying_quote
from safe_options.engine import Policy, analyze, generate_candidates, payoff
from safe_options.reporting import export_report
from safe_options.validation import evaluate_reports, load_settlements

NOW = datetime(2026, 1, 5, 15, tzinfo=timezone.utc)


class EngineTests(unittest.TestCase):
    def setUp(self):
        self.snapshot = demo_snapshot(NOW)
        self.policy = Policy(100000, expected_return=.08)

    def candidates(self):
        return generate_candidates(self.snapshot, self.policy, NOW)[0]

    def test_cash_put_known_loss_and_assignment(self):
        c = next(c for c in self.candidates() if c['strategy'] == 'cash_secured_put' and c['legs'][0]['strike'] == 95)
        # 1.60 bid less .01 slippage -> $159; round-trip commissions 1.30, exit reserve 2.
        self.assertAlmostEqual(payoff(c, 70), -2344.3)
        self.assertAlmostEqual(c['max_profit'], 155.7)
        self.assertEqual(c['assignment_cash_required'], 9500)
        self.assertAlmostEqual(c['capital_required'], 9503.3)

    def test_dte_uses_new_york_date_across_utc_midnight(self):
        late = datetime(2026, 1, 6, 1, tzinfo=timezone.utc)  # Still January 5 in New York.
        snapshot = demo_snapshot(late)
        candidates, _ = generate_candidates(snapshot, self.policy, late)
        self.assertTrue(candidates)
        self.assertTrue(all(c['expiry'] == '2026-02-09' and c['dte'] == 35 for c in candidates))

    def test_all_payoffs_respect_maximum_bounds(self):
        for c in self.candidates():
            for price in (0, 20, 70, 90, 95, 100, 105, 150, 10000):
                self.assertGreaterEqual(payoff(c, price) + 1e-7, -c['max_loss'])
                if c['max_profit'] is not None:
                    self.assertLessEqual(payoff(c, price), c['max_profit'] + 1e-7)

    def test_collar_floor_and_cap(self):
        c = next(c for c in self.candidates() if c['strategy'] == 'collar')
        self.assertAlmostEqual(payoff(c, 0), payoff(c, 50))
        self.assertAlmostEqual(payoff(c, 200), payoff(c, 500))
        self.assertEqual(c['legs'][0]['expiry'], c['legs'][1]['expiry'])

    def test_covered_call_is_fully_funded(self):
        c = next(c for c in self.candidates() if c['strategy'] == 'covered_call')
        self.assertEqual(c['shares'], 100)
        self.assertGreaterEqual(c['capital_required'], 100 * c['stock_entry_price'])
        self.assertGreater(c['max_loss'], 9000)

    def test_protective_put_upside_uncapped(self):
        c = next(c for c in self.candidates() if c['strategy'] == 'protective_put')
        self.assertIsNone(c['max_profit'])
        self.assertAlmostEqual(payoff(c, 200) - payoff(c, 150), 5000)

    def test_synthetic_never_selects(self):
        report = analyze(self.snapshot, self.policy, NOW)
        self.assertTrue(report['candidates'])
        self.assertEqual(report['decision'], 'DO_NOT_INVEST')
        self.assertFalse(report['portfolio']['selected'])

    def test_live_fixture_selection_has_shared_limits(self):
        self.snapshot['mode'] = 'live'  # Unit fixture only, not a production data source.
        for symbol in ('DEMO2', 'DEMO3'):
            self.snapshot['assets'][symbol] = copy.deepcopy(self.snapshot['assets']['DEMO'])
            for c in self.snapshot['assets'][symbol]['options']:
                c['symbol'] = symbol + c['symbol']
        policy = Policy(100000, expected_return=.15, max_portfolio_loss=.08, max_group_allocation=.4)
        r = analyze(self.snapshot, policy, NOW)
        self.assertEqual(r['decision'], 'REVIEW_CANDIDATES')
        self.assertLessEqual(r['portfolio']['aggregate_max_loss'], 8000)
        self.assertLessEqual(r['portfolio']['capital_committed'], 40000)
        ids = {c['id']: c for c in r['candidates']}
        symbols = [ids[p['candidate_id']]['symbol'] for p in r['portfolio']['selected']]
        self.assertEqual(len(symbols), len(set(symbols)))

    def test_small_capital_no_trade(self):
        self.snapshot['mode'] = 'live'
        r = analyze(self.snapshot, Policy(1000), NOW)
        self.assertFalse(r['portfolio']['selected'])

    def test_closed_or_unknown_market_no_trade(self):
        self.snapshot['mode'] = 'live'
        for state in (False, None):
            self.snapshot['market_open'] = state
            self.assertEqual(analyze(self.snapshot, self.policy, NOW)['decision'], 'DO_NOT_INVEST')

    def test_stale_market_clock_no_trade(self):
        self.snapshot['mode'] = 'live'
        self.snapshot['market_timestamp'] = (NOW - timedelta(hours=1)).isoformat()
        self.assertFalse(analyze(self.snapshot, self.policy, NOW)['portfolio']['selected'])

    def test_data_errors_no_trade(self):
        self.snapshot['mode'] = 'live'
        self.snapshot['errors'] = ['Another symbol failed to load']
        self.assertFalse(analyze(self.snapshot, self.policy, NOW)['portfolio']['selected'])

    def test_bad_quotes_and_metadata_rejected(self):
        changes = [{'bid': 5, 'ask': 1}, {'bid': 0}, {'ask': float('nan')}, {'feed': 'indicative'},
                   {'timestamp': (NOW - timedelta(minutes=10)).isoformat()}, {'timestamp': (NOW + timedelta(minutes=10)).isoformat()},
                   {'timestamp': '2026-01-05T15:00:00'}, {'open_interest': None}, {'standard': False}, {'multiplier': 10}]
        for change in changes:
            s = copy.deepcopy(self.snapshot)
            for c in s['assets']['DEMO']['options']:
                c.update(change)
            valid, rejected = generate_candidates(s, self.policy, NOW)
            self.assertFalse(valid, change)
            self.assertTrue(rejected, change)

    def test_missing_events_no_trade(self):
        for changes in ({'events_reviewed_through': None}, {'corporate_action_pending': None}, {'eligible': False},
                        {'earnings_date': '2026-01-20'}, {'ex_dividend_date': '2026-01-20'}):
            s = copy.deepcopy(self.snapshot)
            s['assets']['DEMO'].update(changes)
            self.assertFalse(generate_candidates(s, self.policy, NOW)[0])

    def test_quote_size_limits_lots(self):
        self.snapshot['mode'] = 'live'
        for c in self.snapshot['assets']['DEMO']['options']:
            c['bid_size'] = c['ask_size'] = 1
        r = analyze(self.snapshot, self.policy, NOW)
        self.assertTrue(all(c['max_lots_standalone'] <= 1 for c in r['candidates']))

    def test_mismatched_expiries_never_collar(self):
        for c in self.snapshot['assets']['DEMO']['options']:
            if c['type'] == 'call':
                c['expiry'] = '2026-02-08'
        self.assertFalse(any(c['strategy'] == 'collar' for c in self.candidates()))

    def test_does_not_mutate_inputs(self):
        before = copy.deepcopy(self.snapshot)
        analyze(self.snapshot, self.policy, NOW)
        self.assertEqual(self.snapshot, before)

    def test_parameters_reject_nonfinite_and_invalid(self):
        for kwargs in ({'capital': 0}, {'capital': float('nan')}, {'capital': 100, 'max_portfolio_loss': 20},
                       {'capital': 100, 'volatility': 0}, {'capital': 100, 'fee_per_contract': -1},
                       {'capital': 100, 'min_dte': 0}, {'capital': 100, 'strategies': ['naked_call']}):
            with self.assertRaises(ValueError):
                Policy(**kwargs)

    def test_export_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = analyze(self.snapshot, self.policy, NOW)
            export_report(r, Path(tmp) / 'report')
            loaded = json.loads((Path(tmp) / 'report.json').read_text())
            self.assertEqual(loaded['decision'], 'DO_NOT_INVEST')
            self.assertIn('Synthetic', (Path(tmp) / 'report.md').read_text())


class AdapterAndValidationTests(unittest.TestCase):
    @patch('safe_options.data.alpaca_headers', return_value={})
    @patch('safe_options.data.get_json', return_value={'quotes': {'SPY': {'bp': 600, 'ap': 600.01, 'as': 200, 't': '2026-09-07T15:00:00Z'}}})
    def test_modern_alpaca_stock_sizes_are_shares(self, get, headers):
        self.assertEqual(underlying_quote('SPY', 'sip')['ask_size_shares'], 200)

    def test_adjusted_root_not_parsed_as_standard(self):
        self.assertIsNone(occ_parts('SPY1261016C00500000'))
        self.assertEqual(occ_parts('SPY261016C00500000'), ('SPY', '2026-10-16', 'call', 500))

    def test_untrusted_hosts_rejected(self):
        with self.assertRaises(DataError):
            get_json('https://example.com/', headers={'Authorization': 'secret'})

    @patch('safe_options.data.alpaca_headers', return_value={})
    @patch('safe_options.data.get_json')
    def test_alpaca_pagination_and_missing_metadata(self, get, headers):
        get.side_effect = [{'snapshots': {'SPY261016C00500000': {'latestQuote': {'bp': 1, 'ap': 1.1}}}, 'next_page_token': 'next'},
                           {'snapshots': {'SPY261016P00500000': {'latestQuote': {'bp': 1, 'ap': 1.1}}}}, {'option_contracts': []}]
        chain = alpaca_chain('SPY', '2026-10-01', '2026-10-31')
        self.assertEqual(len(chain), 2)
        self.assertTrue(all(not c['standard'] for c in chain))
        self.assertEqual(get.call_args_list[1].args[1]['page_token'], 'next')

    def test_no_history_does_not_invent_results(self):
        self.assertEqual(evaluate_reports([], {})['status'], 'INSUFFICIENT_DATA')

    def test_paper_evaluation_skips_overlapping_and_unsettled(self):
        s = demo_snapshot(NOW)
        s['mode'] = 'live'
        r = analyze(s, Policy(100000, expected_return=.15), NOW)
        self.assertTrue(r['portfolio']['selected'])
        prices = {('DEMO', '2026-02-09'): 80}
        outcome = evaluate_reports([r, r], prices, date(2026, 3, 1))
        self.assertEqual(len(outcome['cycles']), 1)
        self.assertEqual(len(outcome['skipped']), 1)
        self.assertEqual(evaluate_reports([r], prices, date(2026, 2, 9))['status'], 'INSUFFICIENT_DATA')

    def test_negative_settlement_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / 'settlement.csv'
            p.write_text('symbol,expiry,underlying_close\nSPY,2026-02-09,-1\n')
            with self.assertRaises(ValueError):
                load_settlements(p)


if __name__ == '__main__':
    unittest.main()
