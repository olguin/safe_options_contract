#!/usr/bin/env python3
"""Run from any directory without installing the package."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from safe_options.cli import main

if __name__ == "__main__":
    raise SystemExit(main())
