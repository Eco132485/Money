from trading_agent.exchange.base import Candle, candle_close_age_seconds, filter_completed_candles


def candle(ts: int) -> Candle:
    return Candle(ts=ts, open=1.0, high=2.0, low=0.5, close=1.5, volume=10.0)


def test_filter_excludes_current_incomplete_hourly_candle():
    hour = 60 * 60 * 1000
    now = 10 * hour + 30 * 60 * 1000
    candles = [candle(8 * hour), candle(10 * hour), candle(9 * hour)]

    completed = filter_completed_candles(candles, 3600, now)

    assert [item.ts for item in completed] == [8 * hour, 9 * hour]


def test_freshness_is_measured_from_candle_close_not_open():
    hour = 60 * 60 * 1000
    now = 10 * hour + 30 * 60 * 1000
    latest = candle(9 * hour)

    age = candle_close_age_seconds(latest, 3600, now)

    assert age == 30 * 60
    assert age <= 3600


def test_old_completed_candle_is_stale_after_close_age_limit():
    hour = 60 * 60 * 1000
    now = 12 * hour + 30 * 60 * 1000
    latest = candle(9 * hour)

    age = candle_close_age_seconds(latest, 3600, now)

    assert age == 2 * 60 * 60 + 30 * 60
    assert age > 3600


def test_filter_rejects_nonpositive_interval():
    import pytest

    with pytest.raises(ValueError, match="interval_seconds must be positive"):
        filter_completed_candles([], 0, 1_000)
