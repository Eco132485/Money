from __future__ import annotations
import json
import sqlite3
import subprocess
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "migrate_paper_balance.py"


def make_db(path: Path, initial: float = 50.0) -> None:
    conn = sqlite3.connect(path)
    conn.executescript("""
        CREATE TABLE paper_state (id INTEGER PRIMARY KEY, ts REAL NOT NULL, state TEXT NOT NULL);
        CREATE TABLE logs (id INTEGER PRIMARY KEY AUTOINCREMENT, ts REAL NOT NULL, level TEXT NOT NULL, module TEXT NOT NULL, message TEXT NOT NULL);
        CREATE TABLE equity (id INTEGER PRIMARY KEY AUTOINCREMENT, ts REAL NOT NULL, equity REAL NOT NULL, cash REAL NOT NULL, exposure REAL NOT NULL DEFAULT 0, mode TEXT NOT NULL);
        CREATE TABLE trades (id INTEGER PRIMARY KEY, symbol TEXT);
        CREATE TABLE orders (id INTEGER PRIMARY KEY, symbol TEXT);
    """)
    state = {"cash": 42.5, "initial_balance": initial, "positions": {"BTCUSDT": {"qty": 0.001, "avg_price": 50000.0, "side": "long", "margin": 0.0}}}
    conn.execute("INSERT INTO paper_state VALUES (1, 1, ?)", (json.dumps(state),))
    conn.execute("INSERT INTO trades VALUES (1, 'BTCUSDT')")
    conn.execute("INSERT INTO orders VALUES (1, 'BTCUSDT')")
    conn.commit()
    conn.close()


def test_migration_adds_virtual_capital_and_preserves_history(tmp_path: Path) -> None:
    db = tmp_path / "trading.db"
    make_db(db)
    result = subprocess.run([sys.executable, str(SCRIPT), "--db", str(db)], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    conn = sqlite3.connect(db)
    state = json.loads(conn.execute("SELECT state FROM paper_state WHERE id=1").fetchone()[0])
    assert state["initial_balance"] == 100000.0
    assert state["cash"] == 99992.5
    assert len(state["positions"]) == 1
    assert conn.execute("SELECT COUNT(*) FROM trades").fetchone()[0] == 1
    assert conn.execute("SELECT COUNT(*) FROM orders").fetchone()[0] == 1
    assert conn.execute("SELECT COUNT(*) FROM logs WHERE module='capital_migration'").fetchone()[0] == 1
    assert conn.execute("SELECT COUNT(*) FROM equity").fetchone()[0] == 1
    conn.close()


def test_migration_is_idempotent(tmp_path: Path) -> None:
    db = tmp_path / "trading.db"
    make_db(db)
    cmd = [sys.executable, str(SCRIPT), "--db", str(db)]
    first = subprocess.run(cmd, capture_output=True, text=True)
    second = subprocess.run(cmd, capture_output=True, text=True)
    assert first.returncode == 0, first.stderr
    assert second.returncode == 0, second.stderr
    conn = sqlite3.connect(db)
    state = json.loads(conn.execute("SELECT state FROM paper_state WHERE id=1").fetchone()[0])
    assert state["cash"] == 99992.5
    assert conn.execute("SELECT COUNT(*) FROM logs WHERE module='capital_migration'").fetchone()[0] == 1
    conn.close()
