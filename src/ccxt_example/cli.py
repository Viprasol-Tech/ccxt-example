"""Offline CLI demo driving the recipes against :class:`FakeExchange`.

Run it with::

    python -m ccxt_example.cli

No network, no API keys — it builds a deterministic fake exchange, prints the
best bid/ask and spread, computes an SMA, and places a limit order.
"""

from __future__ import annotations

from ccxt_example.fake import FakeExchange
from ccxt_example.recipes import best_bid_ask, place_limit_order, simple_ohlcv_sma, spread_pct


def _demo_exchange() -> FakeExchange:
    """Build a fake exchange seeded with deterministic demo data."""
    candles = [[1_700_000_000_000 + i * 60_000, 0, 0, 0, 100.0 + i, 10.0] for i in range(10)]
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

    ohlcv = client.fetch_ohlcv(symbol, timeframe="1m", limit=5)
    sma = simple_ohlcv_sma(ohlcv, period=5)
    print(f"[{symbol}] 5-candle close SMA = {sma:,.2f}")

    order = place_limit_order(client, symbol, side="buy", amount=0.001, price=bid)
    print(
        f"[{symbol}] placed order id={order['id']} {order['side']} "
        f"{order['amount']} @ {order['price']:,.2f} status={order['status']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
