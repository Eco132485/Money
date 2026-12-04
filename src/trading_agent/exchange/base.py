"""Exchange abstractions: market data interface and shared types."""
from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional
import time


@dataclass
class Candle:
    ts: int
    open: float
    high: float
    low: float
    close: float
    volume: float


@dataclass
class Ticker:
    symbol: str
    price: float
    change_pct_24h: float
    volume_24h: float
    high_24h: float
    low_24h: float


@dataclass
class OrderResult:
    ok: bool
    symbol: str
    side: str
    qty: float
    price: float
    status: str
    message: str = ""
    order_id: Optional[int] = None


class MarketDataProvider:
    """Interface implemented by concrete exchange adapters."""

    def get_klines(self, symbol: str, interval: str = "1h", limit: int = 500) -> List[Candle]:
        raise NotImplementedError

    def get_ticker(self, symbol: str) -> Ticker:
        raise NotImplementedError


def filter_completed_candles(
    candles: List[Candle], interval_seconds: int, now_ms: Optional[int] = None
) -> List[Candle]:
    """Return only fully closed candles, ordered oldest to newest.

    Exchange adapters timestamp candles at their opening time. A candle is
    complete only after its full interval has elapsed.
    """
    if interval_seconds <= 0:
        raise ValueError("interval_seconds must be positive")
    current_ms = int(time.time() * 1000) if now_ms is None else int(now_ms)
    interval_ms = interval_seconds * 1000
    return sorted(
        (candle for candle in candles if candle.ts + interval_ms <= current_ms),
        key=lambda candle: candle.ts,
    )


def candle_close_age_seconds(
    candle: Candle, interval_seconds: int, now_ms: Optional[int] = None
) -> float:
    """Measure candle freshness from its close time, not its open timestamp."""
    if interval_seconds <= 0:
        raise ValueError("interval_seconds must be positive")
    current_ms = int(time.time() * 1000) if now_ms is None else int(now_ms)
    close_ms = candle.ts + interval_seconds * 1000
    return (current_ms - close_ms) / 1000.0
