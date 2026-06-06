"""Offline tests for the CCXT recipes, driven entirely by FakeExchange."""

from __future__ import annotations

import pytest

from ccxt_example.fake import FakeExchange
from ccxt_example.recipes import (
    Exchange,
    best_bid_ask,
    place_limit_order,
    simple_ohlcv_sma,
    spread_pct,
)


@pytest.fixture
def client() -> FakeExchange:
    candles = [[1_700_000_000_000 + i * 60_000, 0, 0, 0, 100.0 + i, 5.0] for i in range(6)]
    return FakeExchange(
        tickers={"BTC/USDT": {"symbol": "BTC/USDT", "bid": 100.0, "ask": 102.0}},
        ohlcv={"BTC/USDT": candles},
        balance={"free": {"USDT": 500.0}, "used": {}, "total": {"USDT": 500.0}},
    )


def test_fake_satisfies_exchange_protocol(client: FakeExchange) -> None:
    assert isinstance(client, Exchange)


def test_best_bid_ask_ok(client: FakeExchange) -> None:
    bid, ask = best_bid_ask(client.fetch_ticker("BTC/USDT"))
    assert (bid, ask) == (100.0, 102.0)


def test_best_bid_ask_missing() -> None:
    with pytest.raises(ValueError, match="missing"):
        best_bid_ask({"symbol": "X", "bid": 1.0})  # type: ignore[typeddict-item]


def test_best_bid_ask_crossed() -> None:
    with pytest.raises(ValueError, match="crossed"):
        best_bid_ask({"bid": 105.0, "ask": 100.0})


def test_best_bid_ask_non_positive() -> None:
    with pytest.raises(ValueError, match="non-positive"):
        best_bid_ask({"bid": 0.0, "ask": 100.0})


def test_spread_pct(client: FakeExchange) -> None:
    spread = spread_pct(client.fetch_ticker("BTC/USDT"))
    assert spread == pytest.approx((2.0 / 101.0) * 100.0)


def test_simple_ohlcv_sma(client: FakeExchange) -> None:
    ohlcv = client.fetch_ohlcv("BTC/USDT")
    # last 3 closes are 103, 104, 105 -> mean 104
    assert simple_ohlcv_sma(ohlcv, period=3) == pytest.approx(104.0)


def test_simple_ohlcv_sma_full_window(client: FakeExchange) -> None:
    ohlcv = client.fetch_ohlcv("BTC/USDT")
    # closes 100..105 -> mean 102.5
    assert simple_ohlcv_sma(ohlcv, period=6) == pytest.approx(102.5)


def test_simple_ohlcv_sma_bad_period(client: FakeExchange) -> None:
    ohlcv = client.fetch_ohlcv("BTC/USDT")
    with pytest.raises(ValueError, match="positive"):
        simple_ohlcv_sma(ohlcv, period=0)


def test_simple_ohlcv_sma_insufficient(client: FakeExchange) -> None:
    with pytest.raises(ValueError, match="at least"):
        simple_ohlcv_sma([[0, 0, 0, 0, 1.0, 1.0]], period=5)


def test_place_limit_order_records(client: FakeExchange) -> None:
    order = place_limit_order(client, "BTC/USDT", side="BUY", amount=0.5, price=99.0)
    assert order["side"] == "buy"
    assert order["type"] == "limit"
    assert order["price"] == 99.0
    assert client.orders == [order]


def test_place_limit_order_bad_side(client: FakeExchange) -> None:
    with pytest.raises(ValueError, match="side"):
        place_limit_order(client, "BTC/USDT", side="hold", amount=1.0, price=1.0)


def test_place_limit_order_bad_amount(client: FakeExchange) -> None:
    with pytest.raises(ValueError, match="amount"):
        place_limit_order(client, "BTC/USDT", side="buy", amount=0.0, price=1.0)


def test_place_limit_order_bad_price(client: FakeExchange) -> None:
    with pytest.raises(ValueError, match="price"):
        place_limit_order(client, "BTC/USDT", side="buy", amount=1.0, price=-1.0)


def test_fetch_ohlcv_limit(client: FakeExchange) -> None:
    assert len(client.fetch_ohlcv("BTC/USDT", limit=2)) == 2


def test_fetch_balance(client: FakeExchange) -> None:
    assert client.fetch_balance()["free"]["USDT"] == 500.0
