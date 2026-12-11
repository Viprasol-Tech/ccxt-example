"""Offline tests for the PaperBroker trading simulator."""

from __future__ import annotations

import pytest

from ccxt_example.fake import FakeExchange
from ccxt_example.paper import PaperBroker
from ccxt_example.recipes import Exchange, place_limit_order


@pytest.fixture
def feed() -> FakeExchange:
    candles = [[i, 0.0, 0.0, 0.0, 100.0 + i, 1.0] for i in range(20)]
    return FakeExchange(
        tickers={"BTC/USDT": {"symbol": "BTC/USDT", "bid": 100.0, "ask": 101.0}},
        ohlcv={"BTC/USDT": candles},
    )


def test_paper_broker_is_an_exchange(feed: FakeExchange) -> None:
    assert isinstance(PaperBroker(feed), Exchange)


def test_market_buy_fills_at_ask_and_charges_fee(feed: FakeExchange) -> None:
    broker = PaperBroker(feed, cash=1_000.0, fee_rate=0.001)
    order = broker.create_order("BTC/USDT", "market", "buy", 1.0)
    assert order["status"] == "closed"
    assert order["price"] == 101.0
    # cash = 1000 - 101 - (101 * 0.001)
    assert broker.cash == pytest.approx(1_000.0 - 101.0 - 0.101)
    assert broker.positions["BTC/USDT"] == pytest.approx(1.0)
    assert len(broker.fills) == 1
    assert broker.fills[0].fee == pytest.approx(0.101)


def test_market_sell_fills_at_bid(feed: FakeExchange) -> None:
    broker = PaperBroker(feed, cash=1_000.0, fee_rate=0.0)
    broker.create_order("BTC/USDT", "market", "buy", 1.0)
    cash_after_buy = broker.cash
    broker.create_order("BTC/USDT", "market", "sell", 1.0)
    assert broker.cash == pytest.approx(cash_after_buy + 100.0)
    assert "BTC/USDT" not in broker.positions


def test_round_trip_loses_spread_and_fees(feed: FakeExchange) -> None:
    broker = PaperBroker(feed, cash=1_000.0, fee_rate=0.001)
    broker.create_order("BTC/USDT", "market", "buy", 1.0)
    broker.create_order("BTC/USDT", "market", "sell", 1.0)
    # Bought at 101, sold at 100, plus two fees -> equity below start.
    assert broker.equity() < 1_000.0
    assert broker.equity() == pytest.approx(broker.cash)


def test_limit_buy_rests_when_below_ask(feed: FakeExchange) -> None:
    broker = PaperBroker(feed, cash=1_000.0)
    order = broker.create_order("BTC/USDT", "limit", "buy", 1.0, price=50.0)
    assert order["status"] == "open"
    assert broker.fills == []
    assert broker.cash == 1_000.0


def test_limit_buy_fills_when_marketable(feed: FakeExchange) -> None:
    broker = PaperBroker(feed, cash=1_000.0, fee_rate=0.0)
    order = broker.create_order("BTC/USDT", "limit", "buy", 1.0, price=200.0)
    assert order["status"] == "closed"
    # Filled at the resting ask (101), not the aggressive limit price.
    assert order["price"] == 101.0


def test_limit_sell_fills_when_marketable(feed: FakeExchange) -> None:
    broker = PaperBroker(feed, cash=1_000.0, fee_rate=0.0)
    broker.create_order("BTC/USDT", "market", "buy", 1.0)
    order = broker.create_order("BTC/USDT", "limit", "sell", 1.0, price=10.0)
    assert order["status"] == "closed"
    assert order["price"] == 100.0


def test_insufficient_cash_raises(feed: FakeExchange) -> None:
    broker = PaperBroker(feed, cash=50.0)
    with pytest.raises(ValueError, match="insufficient cash"):
        broker.create_order("BTC/USDT", "market", "buy", 1.0)


def test_insufficient_position_raises(feed: FakeExchange) -> None:
    broker = PaperBroker(feed, cash=1_000.0)
    with pytest.raises(ValueError, match="insufficient position"):
        broker.create_order("BTC/USDT", "market", "sell", 1.0)


def test_bad_side_raises(feed: FakeExchange) -> None:
    broker = PaperBroker(feed)
    with pytest.raises(ValueError, match="side"):
        broker.create_order("BTC/USDT", "market", "hold", 1.0)


def test_bad_amount_raises(feed: FakeExchange) -> None:
    broker = PaperBroker(feed)
    with pytest.raises(ValueError, match="amount"):
        broker.create_order("BTC/USDT", "market", "buy", 0.0)


def test_unsupported_order_type_raises(feed: FakeExchange) -> None:
    broker = PaperBroker(feed)
    with pytest.raises(ValueError, match="unsupported order type"):
        broker.create_order("BTC/USDT", "stop", "buy", 1.0)


def test_negative_cash_construction_raises(feed: FakeExchange) -> None:
    with pytest.raises(ValueError, match="non-negative"):
        PaperBroker(feed, cash=-1.0)


def test_negative_fee_construction_raises(feed: FakeExchange) -> None:
    with pytest.raises(ValueError, match="fee_rate"):
        PaperBroker(feed, fee_rate=-0.01)


def test_fetch_balance_reflects_positions(feed: FakeExchange) -> None:
    broker = PaperBroker(feed, cash=1_000.0, fee_rate=0.0)
    broker.create_order("BTC/USDT", "market", "buy", 1.0)
    balance = broker.fetch_balance()
    assert balance["free"]["BTC/USDT"] == pytest.approx(1.0)
    assert balance["free"]["USDT"] == pytest.approx(899.0)


def test_fetch_ohlcv_delegates_to_feed(feed: FakeExchange) -> None:
    broker = PaperBroker(feed)
    assert len(broker.fetch_ohlcv("BTC/USDT", limit=3)) == 3


def test_recipe_runs_against_paper_broker(feed: FakeExchange) -> None:
    # place_limit_order is a recipe written against the Exchange protocol;
    # it should drive the simulator unchanged.
    broker = PaperBroker(feed, cash=1_000.0, fee_rate=0.0)
    order = place_limit_order(broker, "BTC/USDT", side="buy", amount=1.0, price=200.0)
    assert order["status"] == "closed"
    assert broker.positions["BTC/USDT"] == pytest.approx(1.0)


def test_partial_sell_keeps_remaining_position(feed: FakeExchange) -> None:
    broker = PaperBroker(feed, cash=1_000.0, fee_rate=0.0)
    broker.create_order("BTC/USDT", "market", "buy", 2.0)
    broker.create_order("BTC/USDT", "market", "sell", 0.5)
    assert broker.positions["BTC/USDT"] == pytest.approx(1.5)


def test_selling_a_position_in_slices_closes_it(feed: FakeExchange) -> None:
    broker = PaperBroker(feed, cash=1_000.0, fee_rate=0.0)
    broker.create_order("BTC/USDT", "market", "buy", 0.3)
    for _ in range(3):
        broker.create_order("BTC/USDT", "market", "sell", 0.1)
    assert "BTC/USDT" not in broker.positions
    assert broker.cash == pytest.approx(1_000.0 - 0.3 * 101.0 + 0.3 * 100.0)
