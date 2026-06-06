"""Offline CLI demo driving the recipes against fakes and the paper broker.

Run it with::

    python -m ccxt_example.cli

No network, no API keys — it builds deterministic fake exchanges, prints the
best bid/ask and spread, computes SMA and RSI, values a portfolio, scans a
cross-exchange spread, and dry-runs a round-trip through the paper broker.
"""

from __future__ import annotations

from ccxt_example.fake import FakeExchange
from ccxt_example.paper import PaperBroker
from ccxt_example.recipes import (
    best_bid_ask,
    place_limit_order,
    portfolio_value,
    scan_spread,
    simple_ohlcv_rsi,
    simple_ohlcv_sma,
    spread_pct,
)


def _demo_exchange() -> FakeExchange:
    """Build a fake exchange seeded with deterministic demo data."""
    candles = [[1_700_000_000_000 + i * 60_000, 0, 0, 0, 100.0 + i, 10.0] for i in range(20)]
    return FakeExchange(
        tickers={"BTC/USDT": {"symbol": "BTC/USDT", "bid": 60_000.0, "ask": 60_030.0}},
        ohlcv={"BTC/USDT": candles},
        balance={"free": {"USDT": 1_000.0}, "used": {}, "total": {"USDT": 1_000.0}},
    )


def main() -> int:
    """Entry point for the ``ccxt-example`` console script."""
    client = _demo_exchange()
    symbol = "BTC/USDT"

    ticker = client.fetch_ticker(symbol)
    bid, ask = best_bid_ask(ticker)
    print(f"[{symbol}] best bid={bid:,.2f} ask={ask:,.2f} spread={spread_pct(ticker):.4f}%")

    ohlcv = client.fetch_ohlcv(symbol, timeframe="1m", limit=15)
    sma = simple_ohlcv_sma(ohlcv, period=5)
    rsi = simple_ohlcv_rsi(ohlcv, period=14)
    print(f"[{symbol}] 5-candle close SMA = {sma:,.2f}  RSI(14) = {rsi:.2f}")

    order = place_limit_order(client, symbol, side="buy", amount=0.001, price=bid)
    print(
        f"[{symbol}] placed order id={order['id']} {order['side']} "
        f"{order['amount']} @ {order['price']:,.2f} status={order['status']}"
    )

    # Portfolio valuation across a multi-asset balance.
    valuation = portfolio_value(
        {"USDT": 1_000.0, "BTC": 0.05},
        {"BTC": 60_015.0},
    )
    print(f"[portfolio] total = {valuation.total:,.2f} {valuation.quote} {valuation.breakdown}")

    # Cross-exchange spread scan: one venue quotes a cheaper ask.
    venue_a = FakeExchange(tickers={symbol: {"bid": 60_000.0, "ask": 60_030.0}})
    venue_b = FakeExchange(tickers={symbol: {"bid": 60_050.0, "ask": 60_080.0}})
    opp = scan_spread({"alpha": venue_a, "beta": venue_b}, symbol)
    print(
        f"[scan] buy {opp.symbol} on {opp.buy_venue} @ {opp.buy_price:,.2f} -> "
        f"sell on {opp.sell_venue} @ {opp.sell_price:,.2f} ({opp.spread_pct:+.4f}%)"
    )

    # Paper-trade a round trip through the simulator (it *is* an Exchange).
    broker = PaperBroker(client, cash=5_000.0, fee_rate=0.001)
    broker.create_order(symbol, "market", "buy", 0.05)
    broker.create_order(symbol, "market", "sell", 0.05)
    print(
        f"[paper] fills={len(broker.fills)} cash={broker.cash:,.2f} "
        f"equity={broker.equity():,.2f} USDT"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
