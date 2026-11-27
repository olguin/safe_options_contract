"""Independent arithmetic, lifecycle and data-integrity regression tests for the course.

Tiny fictional contracts here are UNIT TEST fixtures, never course market input.
"""
from dataclasses import replace
from datetime import datetime, timezone
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import numpy as np
from safe_options.course import (Leg, Position, expiration_pnl, bounds, funding, assignment_ledger,
                                bsm, greeks, implied_vol, horizon_pnl, size_position)
from safe_options.course_data import (DataError, paged, standard_contract, load_course, validate_bundle)


E='2026-10-16'
F='2026-11-20'

def leg(kind,k,q,p,expiry=E):
    return Leg('FIXTURE',kind,k,expiry,q,p)


class CourseArithmeticTests(unittest.TestCase):
    def test_long_call_and_put_known_values(self):
        call=Position('call',(leg('call',100,1,4),),fee=.65)
        put=Position('put',(leg('put',100,1,5),),fee=.65)
        self.assertAlmostEqual(expiration_pnl(call,110),598.7)
        self.assertAlmostEqual(expiration_pnl(put,90),498.7)
        self.assertAlmostEqual(bounds(call)['max_loss'],401.3)
        self.assertAlmostEqual(bounds(put)['max_profit'],9498.7)
        self.assertAlmostEqual(bounds(call)['breakevens'][0],104.013)
        self.assertAlmostEqual(bounds(put)['breakevens'][0],94.987)

    def test_unbounded_short_call_uses_tail_slope(self):
        p=Position('short',(leg('call',100,-1,4),))
        self.assertTrue(np.isinf(bounds(p)['max_loss']))
        self.assertTrue(np.isinf(funding(p)))
        self.assertEqual(size_position(p,1e9),0)
        self.assertLess(expiration_pnl(p,1e8),expiration_pnl(p,1e4))

    def test_four_verticals_known_bounds(self):
        configs=[[("call",100,1,6),("call",110,-1,2)],
                 [("put",110,1,6),("put",100,-1,2)],
                 [("put",100,1,2),("put",110,-1,6)],
                 [("call",110,1,2),("call",100,-1,6)]]
        for i,cfg in enumerate(configs):
            p=Position(str(i),tuple(leg(*args) for args in cfg))
            b=bounds(p)
            self.assertAlmostEqual(b['max_loss'],402.6 if i<2 else 602.6)
            self.assertAlmostEqual(b['max_profit'],597.4 if i<2 else 397.4)

    def test_collar_cash_and_floor(self):
        p=Position('collar',(leg('put',95,1,2),leg('call',110,-1,3)),100,100)
        self.assertAlmostEqual(bounds(p)['max_loss'],402.6)
        self.assertAlmostEqual(bounds(p)['max_profit'],1097.4)
        self.assertAlmostEqual(funding(p),10202.6)
        self.assertAlmostEqual(expiration_pnl(p,0),expiration_pnl(p,50))

    def test_asymmetric_condor_larger_wing(self):
        p=Position('condor',(leg('put',80,1,1),leg('put',90,-1,3),leg('call',110,-1,4),leg('call',125,1,1)))
        self.assertAlmostEqual(bounds(p)['max_profit'],494.8)
        self.assertAlmostEqual(bounds(p)['max_loss'],1005.2)

    def test_butterfly_two_middle_contract_fees_and_exact_peak(self):
        p=Position('fly',(leg('call',90,1,13),leg('call',100,-2,6),leg('call',110,1,2)))
        self.assertAlmostEqual(p.costs,5.2)
        self.assertAlmostEqual(bounds(p)['max_profit'],694.8)
        self.assertAlmostEqual(expiration_pnl(p,100),694.8)
        self.assertEqual(len(bounds(p)['breakevens']),2)

    def test_cash_put_assignment_reconciles(self):
        p=Position('put',(leg('put',100,-1,5),))
        self.assertAlmostEqual(funding(p),10001.3)
        ledger=assignment_ledger(p,80,11000)
        self.assertEqual(ledger.iloc[-1].shares,100)
        self.assertAlmostEqual(ledger.iloc[-1].pnl,-1501.3)
        self.assertAlmostEqual(ledger.iloc[-1].pnl,expiration_pnl(p,80))

    def test_call_delivery_and_put_protection_reconcile(self):
        for p in [Position('cc',(leg('call',110,-1,3),),100,100),
                  Position('pp',(leg('put',95,1,2),),100,100)]:
            for s in [0,80,100,110,150]:
                final=assignment_ledger(p,s,30000).iloc[-1]
                self.assertAlmostEqual(final.pnl,expiration_pnl(p,s))

    def test_mixed_expirations_rejected_but_common_horizon_valued(self):
        p=Position('calendar',(leg('call',100,-1,4),leg('call',100,1,7,F)))
        with self.assertRaises(ValueError): bounds(p)
        with self.assertRaises(ValueError): expiration_pnl(p,[90,100,110])
        with self.assertRaises(ValueError): horizon_pnl(p,[100],'2026-10-17')
        expected=100*bsm('call',100,100,35/365,.04,.5)-p.debit-p.costs
        self.assertAlmostEqual(horizon_pnl(p,[100],E)[0],expected)

    def test_bsm_known_value_parity_and_iv(self):
        # Standard S=K=100, r=.05, sigma=.2, T=1 benchmark.
        c=bsm('call',100,100,1,.05,.2)
        p=bsm('put',100,100,1,.05,.2)
        self.assertAlmostEqual(c,10.450583572185565)
        self.assertAlmostEqual(p,5.573526022256971)
        self.assertAlmostEqual(c-p,100-100*np.exp(-.05))
        self.assertAlmostEqual(implied_vol(leg('call',100,1,c),100,1,.05),.2)
        self.assertTrue(np.isnan(implied_vol(leg('call',100,1,500),100,1,.05)))

    def test_greeks_units_match_independent_finite_differences(self):
        l=leg('put',100,1,5); s=105; t=.4; r=.03; v=.35; q=.01; h=.001
        f=lambda stock=s,time=t,vol=v:bsm('put',stock,100,time,r,vol,q)
        g=greeks(l,s,t,r,v,q)
        self.assertAlmostEqual(g['delta_per_share'],(f(stock=s+h)-f(stock=s-h))/(2*h),places=6)
        self.assertAlmostEqual(g['gamma_per_USD'],(f(stock=s+h)-2*f()+f(stock=s-h))/h**2,places=6)
        self.assertAlmostEqual(g['vega_per_vol_point'],(f(vol=v+h)-f(vol=v-h))/(2*h)/100,places=5)
        self.assertAlmostEqual(g['theta_per_day'],-(f(time=t+h)-f(time=t-h))/(2*h)/365,places=5)

    def test_integer_sizing_respects_both_limits(self):
        p=Position('call',(leg('call',100,1,4),))
        n=size_position(p,50000,.02,.01)
        self.assertEqual(n,1)
        self.assertLessEqual(n*funding(p),500)
        self.assertLessEqual(n*bounds(p)['max_loss'],1000)
        self.assertEqual(size_position(p,1000),0)

    def test_bad_inputs_rejected(self):
        with self.assertRaises(ValueError): leg('call',100,1,np.nan)
        with self.assertRaises(ValueError): leg('call',100,.5,2)
        with self.assertRaises(ValueError): Position('x',shares=-100,stock_entry=100)
        with self.assertRaises(ValueError): expiration_pnl(Position('x'),[-1])
        with self.assertRaises(ValueError): bsm('call',100,100,-1,.03,.2)


class CourseDataTests(unittest.TestCase):
    def test_pagination_accumulates_multiple_symbols(self):
        pages=[{'bars':{'A':[{'c':1}]},'next_page_token':'next'}, {'bars':{'A':[{'c':2}],'B':[{'c':3}]}}]
        with patch('safe_options.course_data.get_json',side_effect=pages) as req, patch('safe_options.course_data.alpaca_headers',return_value={}):
            data=paged('url',{},'bars')
        self.assertEqual(len(data['A']),2)
        self.assertEqual(data['B'][0]['c'],3)
        self.assertEqual(req.call_args_list[1].args[1]['page_token'],'next')

    def test_standard_deliverable_and_adjusted_rejection(self):
        c={'symbol':'NVDA261016C00200000','size':'100','type':'call','tradable':True,'underlying_symbol':'NVDA',
           'deliverables':[{'type':'equity','symbol':'NVDA','amount':'100'}]}
        self.assertTrue(standard_contract(c,'NVDA'))
        c['deliverables'].append({'type':'cash','amount':'5'})
        self.assertFalse(standard_contract(c,'NVDA'))
        c['deliverables']=None; c['symbol']='NVDA1261016C00200000'
        self.assertFalse(standard_contract(c,'NVDA'))

    def test_no_cache_does_not_fabricate_data(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(DataError): load_course(tmp,mode='replay')
            with patch('safe_options.course_data.capture',side_effect=DataError('no entitlement')):
                with self.assertRaisesRegex(DataError,'no entitlement'): load_course(tmp,mode='auto')

    def test_synthetic_bundle_rejected(self):
        with self.assertRaises(DataError): validate_bundle({'schema_version':1,'basis':'synthetic'})

class CourseCacheAndTimeTests(unittest.TestCase):
    @staticmethod
    def bundle():
        options=[]
        for e in ['2026-10-16','2026-11-20']:
            for k in [90,95,100,105,110]:
                for kind in ['call','put']:
                    symbol='TEST'+e[2:].replace('-','')+kind[0].upper()+f'{k*1000:08d}'
                    options.append({'symbol':symbol,'type':kind,'strike':k,'expiry':e,'reference_price':5,
                                    'standard':True,'multiplier':100,'observed_at':'2026-09-01T04:00:00Z'})
        return {'schema_version':1,'basis':'historical_trade_bars','symbol':'TEST',
                'observation_date':'2026-09-01','captured_at':'2026-09-02T12:00:00+00:00',
                'stock':{'reference_price':100},'options':options}

    def test_stale_cache_is_labeled_and_strict_refresh_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'data/course/TEST/latest.json'
            path.parent.mkdir(parents=True); path.write_text(json.dumps(self.bundle()))
            with patch('safe_options.course_data.capture',side_effect=DataError('no access')):
                b=load_course(tmp,'TEST','auto')
                self.assertTrue(b['load_status'].startswith('STALE CACHE'))
                self.assertEqual(b['observation_date'],'2026-09-01')
                with self.assertRaises(DataError): load_course(tmp,'TEST','refresh')
            with patch('safe_options.course_data.capture') as network:
                load_course(tmp,'TEST','replay')
                network.assert_not_called()

    def test_mixed_dates_bad_prices_and_wrong_roots_are_rejected(self):
        import copy
        for key,value in [('observed_at','2026-08-31T04:00:00Z'),('reference_price',float('nan')),('symbol','OTHER261016C00090000')]:
            b=copy.deepcopy(self.bundle()); b['options'][0][key]=value
            with self.assertRaises(DataError): validate_bundle(b)

    def test_completed_session_uses_new_york_and_dst(self):
        from safe_options.course_data import completed_day
        # July UTC 20:30 is 16:30 NY, so wait; UTC 21:30 is 17:30, so use today.
        self.assertEqual(str(completed_day(datetime(2026,7,8,20,30,tzinfo=timezone.utc))),'2026-07-07')
        self.assertEqual(str(completed_day(datetime(2026,7,8,21,30,tzinfo=timezone.utc))),'2026-07-08')
        # January NY is UTC-5; UTC midnight is still the prior NY session.
        self.assertEqual(str(completed_day(datetime(2026,1,9,0,30,tzinfo=timezone.utc))),'2026-01-08')


if __name__=='__main__': unittest.main()
