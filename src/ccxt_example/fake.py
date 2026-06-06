"""An in-memory fake exchange that satisfies the :class:`~ccxt_example.recipes.Exchange` Protocol.

It mirrors the shapes of the CCXT unified API closely enough to exercise every
recipe offline — no network, no API keys, fully deterministic.
"""

from __future__ import annotations

import itertools
from typing import Any

from ccxt_example.recipes import OHLCV, Order, Ticker


class FakeExchange:
    """Deterministic, in-memory stand-in for a ``ccxt`` exchange.

    Args:
        tickers: mapping of symbol -> ticker dict returned by ``fetch_ticker``.
        ohlcv: mapping of symbol -> list of OHLCV candles returned by ``fetch_ohlcv``.
        balance: free/used/total balance dict returned by ``fetch_balance``.
    """

    def __init__(
        self,
        tickers: dict[str, Ticker] | None = None,
        ohlcv: dict[str, list[OHLCV]] | None = None,
        balance: dict[str, Any] | None = None,
    ) -> None:
        self.tickers: dict[str, Ticker] = tickers or {}
        self.ohlcv: dict[str, list[OHLCV]] = ohlcv or {}
        self.balance: dict[str, Any] = balance or {"free": {}, "used": {}, "total": {}}
        # Every order created is recorded so tests can assert on side effects.
        self.orders: list[Order] = []
        self._ids = itertools.count(1)

    def fetch_ticker(self, symbol: str) -> Ticker:
        if symbol not in self.tickers:
            raise KeyError(f"no ticker configured for {symbol!r}")
        return self.tickers[symbol]

    def fetch_ohlcv(
        self,
        symbol: str,
        timeframe: str = "1m",
        since: int | None = None,
        limit: int | None = None,
    ) -> list[OHLCV]:
        if symbol not in self.ohlcv:
            raise KeyError(f"no ohlcv configured for {symbol!r}")
        candles = self.ohlcv[symbol]
        if limit is not None:
            candles = candles[-limit:]
        return candles

    def create_order(
        self,
        symbol: str,
        type: str,
        side: str,
        amount: float,
        price: float | None = None,
        params: dict[str, Any] | None = None,
    ) -> Order:
        order: Order = {
            "id": str(next(self._ids)),
            "symbol": symbol,
            "type": type,
            "side": side,
            "amount": amount,
            "status": "open",
        }
        if price is not None:
            order["price"] = price
        self.orders.append(order)
        return order

    def fetch_balance(self, params: dict[str, Any] | None = None) -> dict[str, Any]:
        return self.balance
