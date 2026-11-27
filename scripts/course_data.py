#!/usr/bin/env python3
"""Capture or inspect the real NVDA dataset used by the course. GET requests only."""
import argparse
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from safe_options.course_data import load_course
from safe_options.data import DataError

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=['auto', 'refresh', 'replay'], nargs='?', default='auto')
    parser.add_argument('--symbol', default='NVDA')
    args = parser.parse_args()
    try:
        bundle = load_course(Path(__file__).resolve().parents[1], args.symbol, args.mode)
    except DataError as exc:
        parser.exit(1, str(exc) + '\n')
    for key in ['symbol', 'basis', 'captured_at', 'observation_date', 'load_status', 'bundle_sha256']:
        print(key + ':', bundle[key])
    print('Options:', len(bundle['options']), '| stock sessions:', len(bundle['stock_history']))
    for reason in bundle['attempts']:
        print(reason)
