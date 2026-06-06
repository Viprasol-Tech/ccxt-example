"""Offline tests for OHLCV indicators, models, portfolio valuation, and spread scan."""

from __future__ import annotations

import pytest

from ccxt_example.fake import FakeExchange
from ccxt_example.recipes import (
    Candle,
    PortfolioValuation,
    SpreadOpportunity,
    portfolio_value,
    scan_spread,
    simple_ohlcv_rsi,
)


def _flat_to_up(n: int, start: float = 100.0) -> list[list[float]]:
    return [[i, 0.0, 0.0, 0.0, start + i, 1.0] for i in range(n)]


# --- Candle model --------------------------------------------------------------


def test_candle_from_row() -> None:
    candle = Candle.from_row([1_700_000_000_000, 1.0, 3.0, 0.5, 2.0, 42.0])
    assert candle.timestamp == 1_700_000_000_000
    assert candle.open == 1.0
    assert candle.high == 3.0
    assert candle.low == 0.5
    assert candle.close == 2.0
    assert candle.volume == 42.0


def test_candle_is_frozen() -> None:
    candle = Candle.from_row([0, 1.0, 1.0, 1.0, 1.0, 1.0])
    with pytest.raises((AttributeError, TypeError)):
        candle.close = 5.0  # type: ignore[misc]


def test_candle_from_short_row() -> None:
    with pytest.raises(ValueError, match="6 values"):
        Candle.from_row([0, 1.0, 2.0])


# --- RSI ------------------------------------------------------------------------


def test_rsi_all_gains_is_100() -> None:
    assert simple_ohlcv_rsi(_flat_to_up(15), period=14) == pytest.approx(100.0)


def test_rsi_all_losses_is_0() -> None:
    down = [[i, 0.0, 0.0, 0.0, 100.0 - i, 1.0] for i in range(15)]
    assert simple_ohlcv_rsi(down, period=14) == pytest.approx(0.0)


def test_rsi_known_value() -> None:
    # 3 up moves of +2 then 1 down move of -3: avg_gain=6/4, avg_loss=3/4 -> RS=2.
    closes = [10.0, 12.0, 14.0, 16.0, 13.0]
    ohlcv = [[i, 0.0, 0.0, 0.0, c, 1.0] for i, c in enumerate(closes)]
    # RSI = 100 - 100/(1+2) = 66.666...
    assert simple_ohlcv_rsi(ohlcv, period=4) == pytest.approx(100.0 - 100.0 / 3.0)


def test_rsi_flat_is_neutral() -> None:
    flat = [[i, 0.0, 0.0, 0.0, 50.0, 1.0] for i in range(15)]
    assert simple_ohlcv_rsi(flat, period=14) == pytest.approx(50.0)


def test_rsi_insufficient_candles() -> None:
    with pytest.raises(ValueError, match="at least 15"):
        simple_ohlcv_rsi(_flat_to_up(10), period=14)


def test_rsi_bad_period() -> None:
    with pytest.raises(ValueError, match="positive"):
        simple_ohlcv_rsi(_flat_to_up(15), period=0)


# --- portfolio_value -----------------------------------------------------------


def test_portfolio_value_mixed() -> None:
    val = portfolio_value({"USDT": 1_000.0, "BTC": 0.5}, {"BTC": 60_000.0})
    assert isinstance(val, PortfolioValuation)
    assert val.total == pytest.approx(31_000.0)
    assert val.breakdown == {"USDT": 1_000.0, "BTC": 30_000.0}
    assert val.quote == "USDT"


def test_portfolio_value_skips_zero() -> None:
    val = portfolio_value({"USDT": 100.0, "ETH": 0.0}, {})
    assert val.breakdown == {"USDT": 100.0}


def test_portfolio_value_custom_quote() -> None:
    val = portfolio_value({"BTC": 1.0, "ETH": 10.0}, {"ETH": 0.05}, quote="BTC")
    assert val.total == pytest.approx(1.5)
    assert val.quote == "BTC"


def test_portfolio_value_missing_price() -> None:
    with pytest.raises(ValueError, match="no USDT price for 'BTC'"):
        portfolio_value({"BTC": 1.0}, {})


def test_portfolio_value_non_positive_price() -> None:
    with pytest.raises(ValueError, match="non-positive"):
        portfolio_value({"BTC": 1.0}, {"BTC": 0.0})


# --- scan_spread ---------------------------------------------------------------


def test_scan_spread_picks_best_legs() -> None:
    a = FakeExchange(tickers={"BTC/USDT": {"bid": 100.0, "ask": 101.0}})
    b = FakeExchange(tickers={"BTC/USDT": {"bid": 105.0, "ask": 106.0}})
    opp = scan_spread({"a": a, "b": b}, "BTC/USDT")
    assert isinstance(opp, SpreadOpportunity)
    assert opp.buy_venue == "a"
    assert opp.buy_price == 101.0
    assert opp.sell_venue == "b"
    assert opp.sell_price == 105.0
    assert opp.spread_pct == pytest.approx((105.0 - 101.0) / 101.0 * 100.0)


def test_scan_spread_negative_when_no_edge() -> None:
    a = FakeExchange(tickers={"BTC/USDT": {"bid": 100.0, "ask": 101.0}})
    b = FakeExchange(tickers={"BTC/USDT": {"bid": 99.0, "ask": 100.5}})
    opp = scan_spread({"a": a, "b": b}, "BTC/USDT")
    # cheapest ask 100.5 (b), richest bid 100.0 (a) -> negative edge
    assert opp.spread_pct < 0


def test_scan_spread_skips_unquoting_venue() -> None:
    a = FakeExchange(tickers={"BTC/USDT": {"bid": 100.0, "ask": 101.0}})
    b = FakeExchange(tickers={"BTC/USDT": {"bid": 105.0, "ask": 106.0}})
    empty = FakeExchange(tickers={})
    opp = scan_spread({"a": a, "b": b, "empty": empty}, "BTC/USDT")
    assert opp.sell_venue == "b"


def test_scan_spread_needs_two_venues() -> None:
    a = FakeExchange(tickers={"BTC/USDT": {"bid": 100.0, "ask": 101.0}})
    with pytest.raises(ValueError, match="at least two venues"):
        scan_spread({"a": a}, "BTC/USDT")


def test_scan_spread_no_valid_book() -> None:
    a = FakeExchange(tickers={})
    b = FakeExchange(tickers={})
    with pytest.raises(ValueError, match="no venue"):
        scan_spread({"a": a, "b": b}, "BTC/USDT")
