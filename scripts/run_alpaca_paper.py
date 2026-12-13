#!/usr/bin/env python3
"""Run ISA against Alpaca's paper endpoint only."""
from __future__ import annotations
import argparse, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from trading_agent.config import settings
from trading_agent.main import TradingAgent

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--cycles", type=int, default=1)
    parser.add_argument("--check-only", action="store_true", help="validate account and positions without placing orders")
    args = parser.parse_args()
    if settings.runtime.execution_backend != "alpaca" or settings.runtime.mode != "paper":
        raise SystemExit("Refusing: set EXECUTION_BACKEND=alpaca and TRADING_MODE=paper.")
    agent = TradingAgent()
    if args.check_only:
        print(json.dumps(agent.broker.account_summary(), indent=2))
        return
    agent.run(max_cycles=args.cycles)
if __name__ == "__main__": main()
