#!/usr/bin/env python3
"""Audited, idempotent migration of the ISA local paper account to $100,000."""
from __future__ import annotations
import argparse
import json
import math
import sqlite3
import time
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--db", default="data/trading.db")
    parser.add_argument("--expected-initial-balance", type=float, default=50.0)
    parser.add_argument("--new-initial-balance", type=float, default=100000.0)
    args = parser.parse_args()
    if not (math.isfinite(args.expected_initial_balance) and math.isfinite(args.new_initial_balance)):
        raise SystemExit("Balances must be finite numbers.")
    if args.new_initial_balance <= args.expected_initial_balance:
        raise SystemExit("New balance must exceed the expected starting balance.")
    db_path = Path(args.db)
    if not db_path.is_file():
        raise SystemExit(f"Database not found: {db_path}; refusing to initialize a replacement.")
    conn = sqlite3.connect(str(db_path))
    try:
        conn.execute("PRAGMA busy_timeout=10000")
        row = conn.execute("SELECT state FROM paper_state WHERE id=1").fetchone()
        if row is None:
            raise SystemExit("Saved paper_state missing; refusing to create a new account.")
        state = json.loads(row[0])
        old_initial = float(state.get("initial_balance", float("nan")))
        if math.isclose(old_initial, args.new_initial_balance, rel_tol=0.0, abs_tol=1e-8):
            print("Already migrated to $100,000; no additional capital applied.")
            return
        if not math.isclose(old_initial, args.expected_initial_balance, rel_tol=0.0, abs_tol=1e-8):
            raise SystemExit(f"Expected ${args.expected_initial_balance:.2f} account, found ${old_initial:.2f}; refusing migration.")
        old_cash = float(state["cash"])
        delta = args.new_initial_balance - args.expected_initial_balance
        state["cash"] = old_cash + delta
        state["initial_balance"] = args.new_initial_balance
        positions = state.get("positions", {})
        if not isinstance(positions, dict):
            raise SystemExit("Saved positions are malformed; refusing migration.")
        exposure = 0.0
        marked_positions = 0.0
        for pos in positions.values():
            qty = float(pos["qty"])
            price = float(pos["avg_price"])
            exposure += qty * price
            if pos.get("side", "long") == "short":
                marked_positions += float(pos.get("margin", 0.0))
            else:
                marked_positions += qty * price
        now = time.time()
        new_equity = float(state["cash"]) + marked_positions
        conn.execute("BEGIN IMMEDIATE")
        conn.execute("UPDATE paper_state SET ts=?, state=? WHERE id=1", (now, json.dumps(state, sort_keys=True)))
        conn.execute("INSERT INTO logs (ts,level,module,message) VALUES (?,?,?,?)", (now, "WARNING", "capital_migration", f"Approved virtual-capital migration: initial ${args.expected_initial_balance:.2f} -> ${args.new_initial_balance:.2f}; cash top-up ${delta:.2f}; prior trades/orders/positions retained."))
        conn.execute("INSERT INTO equity (ts,equity,cash,exposure,mode) VALUES (?,?,?,?,?)", (now, new_equity, float(state["cash"]), exposure, "paper"))
        conn.commit()
        print(json.dumps({"status":"migrated","previous_initial_balance":old_initial,"new_initial_balance":args.new_initial_balance,"cash_before":old_cash,"virtual_capital_added":delta,"cash_after":state["cash"],"positions_retained":len(positions),"equity_snapshot":new_equity,"trades_and_orders":"preserved"}, sort_keys=True))
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

if __name__ == "__main__":
    main()
