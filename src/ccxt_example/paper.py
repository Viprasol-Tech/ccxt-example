"""A paper-trading simulator that satisfies the :class:`~ccxt_example.recipes.Exchange` Protocol.

:class:`PaperBroker` wraps any read-only price source (another ``Exchange`` —
typically a :class:`~ccxt_example.fake.FakeExchange` or a live ``ccxt`` client)
and simulates order execution against a cash balance and per-symbol positions.
Because it *is* an ``Exchange``, every recipe in :mod:`ccxt_example.recipes`
runs against it unchanged — letting you dry-run a strategy with realistic
fills, fees, and balances before risking real funds.
"""

from __future__ import annotations

import itertools
import math
from typing import Any

from ccxt_example.recipes import OHLCV, Exchange, Fill, Order, Side, Ticker, best_bid_ask


class PaperBroker:
    """Simulate trading against a live or fake price feed.

    Market orders fill immediately at the current ask (buy) or bid (sell).
    Limit orders fill only if the resting price is marketable against the book;
    otherwise they are recorded ``open`` and left unfilled. A proportional
    ``fee_rate`` is charged in the quote currency on every fill.

    Args:
        feed: any :class:`Exchange` used purely as a price oracle.
        cash: starting quote-currency balance.
        quote: the quote currency that ``cash`` is denominated in.
        fee_rate: taker fee as a fraction (e.g. ``0.001`` for 10 bps).
    """

    def __init__(
        self,
        feed: Exchange,
        *,
        cash: float = 10_000.0,
        quote: str = "USDT",
        fee_rate: float = 0.001,
    ) -> None:
        if cash < 0:
            raise ValueError(f"starting cash must be non-negative, got {cash}")
        if fee_rate < 0:
            raise ValueError(f"fee_rate must be non-negative, got {fee_rate}")
        self.feed = feed
        self.quote = quote
        self.fee_rate = fee_rate
        self.cash = cash
        self.positions: dict[str, float] = {}
        self.fills: list[Fill] = []
        self.orders: list[Order] = []
        self._ids = itertools.count(1)

    # --- Exchange Protocol (delegated read-only methods) ---------------------

    def fetch_ticker(self, symbol: str) -> Ticker:
        return self.feed.fetch_ticker(symbol)

    def fetch_ohlcv(
        self,
        symbol: str,
        timeframe: str = "1m",
        since: int | None = None,
        limit: int | None = None,
    ) -> list[OHLCV]:
        return self.feed.fetch_ohlcv(symbol, timeframe, since, limit)

    def fetch_balance(self, params: dict[str, Any] | None = None) -> dict[str, Any]:
        free: dict[str, float] = {self.quote: self.cash}
        free.update(self.positions)
        return {"free": dict(free), "used": {}, "total": dict(free)}

    # --- Exchange Protocol (simulated execution) -----------------------------

    def create_order(
        self,
        symbol: str,
        type: str,
        side: str,
        amount: float,
        price: float | None = None,
        params: dict[str, Any] | None = None,
    ) -> Order:
        normalized = side.lower()
        if normalized not in ("buy", "sell"):
            raise ValueError(f"side must be 'buy' or 'sell', got {side!r}")
        if amount <= 0:
            raise ValueError(f"amount must be positive, got {amount}")
        order_side: Side = "buy" if normalized == "buy" else "sell"

        bid, ask = best_bid_ask(self.fetch_ticker(symbol))
        fill_price = self._resolve_fill_price(order_side, type, price, bid, ask)

        order: Order = {
            "id": str(next(self._ids)),
            "symbol": symbol,
            "type": type,
            "side": order_side,
            "amount": amount,
            "status": "open",
        }
        if price is not None:
            order["price"] = price

        if fill_price is not None:
            self._execute(order, symbol, order_side, amount, fill_price)
        self.orders.append(order)
        return order

    # --- internals -----------------------------------------------------------

    def _resolve_fill_price(
        self,
        side: Side,
        type: str,
        price: float | None,
        bid: float,
        ask: float,
    ) -> float | None:
        """Return the execution price, or ``None`` if a limit order rests unfilled."""
        if type == "market":
            return ask if side == "buy" else bid
        if type == "limit":
            if price is None:
                raise ValueError("limit order requires a price")
            if price <= 0:
                raise ValueError(f"price must be positive, got {price}")
            # A buy is marketable if it crosses the ask; a sell if it crosses the bid.
            if side == "buy" and price >= ask:
                return ask
            if side == "sell" and price <= bid:
                return bid
            return None
        raise ValueError(f"unsupported order type: {type!r}")

    def _execute(
        self,
        order: Order,
        symbol: str,
        side: Side,
        amount: float,
        price: float,
    ) -> None:
        notional = amount * price
        fee = notional * self.fee_rate
        if side == "buy":
            cost = notional + fee
            if cost > self.cash:
                raise ValueError(
                    f"insufficient cash: need {cost:.2f} {self.quote}, have {self.cash:.2f}"
                )
            self.cash -= cost
            self.positions[symbol] = self.positions.get(symbol, 0.0) + amount
        else:
            held = self.positions.get(symbol, 0.0)
            # Float rounding leaves dust (0.3 - 0.1 - 0.1 < 0.1), so a sell that
            # matches the holding within tolerance closes the position.
            closes = math.isclose(amount, held, rel_tol=1e-9)
            if amount > held and not closes:
                raise ValueError(f"insufficient position: selling {amount}, hold {held}")
            self.cash += notional - fee
            if closes:
                self.positions.pop(symbol, None)
            else:
                self.positions[symbol] = held - amount
        order["status"] = "closed"
        order["price"] = price
        self.fills.append(
            Fill(id=order["id"], symbol=symbol, side=side, amount=amount, price=price, fee=fee)
        )

    def equity(self) -> float:
        """Mark-to-market account equity in the quote currency.

        Open positions are valued at each symbol's current bid (conservative,
        i.e. liquidation value), plus the free cash balance.
        """
        total = self.cash
        for symbol, amount in self.positions.items():
            bid, _ = best_bid_ask(self.fetch_ticker(symbol))
            total += amount * bid
        return total
