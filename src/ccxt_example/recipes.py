"""Practical, testable CCXT recipes.

Every recipe operates over the :class:`Exchange` Protocol rather than a
concrete ``ccxt`` client.  This keeps the trading logic pure and lets us run
the full test-suite offline against :class:`ccxt_example.fake.FakeExchange`
while the *same* code runs unchanged against a live ``ccxt`` exchange.

CCXT's data shapes are mirrored here:

* ``fetch_ticker`` -> a ticker dict with at least ``bid`` / ``ask`` / ``last``.
* ``fetch_ohlcv`` -> a list of ``[timestamp, open, high, low, close, volume]``.
* ``create_order`` -> an order dict echoing the submitted parameters.
* ``fetch_balance`` -> a balance dict keyed by currency code.
"""

from __future__ import annotations

from typing import Any, Protocol, TypedDict, runtime_checkable

# A single CCXT OHLCV candle: [timestamp_ms, open, high, low, close, volume].
OHLCV = list[float]


class Ticker(TypedDict, total=False):
    """Subset of the CCXT unified ticker structure used by the recipes."""

    symbol: str
    bid: float
    ask: float
    last: float
    baseVolume: float


class Order(TypedDict, total=False):
    """Subset of the CCXT unified order structure returned by ``create_order``."""

    id: str
    symbol: str
    type: str
    side: str
    price: float
    amount: float
    status: str


@runtime_checkable
class Exchange(Protocol):
    """Minimal slice of the ``ccxt`` exchange API that the recipes depend on.

    A real ``ccxt.binance()`` instance satisfies this Protocol, and so does
    :class:`ccxt_example.fake.FakeExchange`.
    """

    def fetch_ticker(self, symbol: str) -> Ticker: ...

    def fetch_ohlcv(
        self,
        symbol: str,
        timeframe: str = "1m",
        since: int | None = None,
        limit: int | None = None,
    ) -> list[OHLCV]: ...

    def create_order(
        self,
        symbol: str,
        type: str,
        side: str,
        amount: float,
        price: float | None = None,
        params: dict[str, Any] | None = None,
    ) -> Order: ...

    def fetch_balance(self, params: dict[str, Any] | None = None) -> dict[str, Any]: ...


def best_bid_ask(ticker: Ticker) -> tuple[float, float]:
    """Return ``(bid, ask)`` from a ticker, validating both are present and sane.

    Raises:
        ValueError: if ``bid`` or ``ask`` is missing/non-positive, or if the
            book is crossed (``bid > ask``).
    """
    bid = ticker.get("bid")
    ask = ticker.get("ask")
    if bid is None or ask is None:
        raise ValueError("ticker is missing 'bid' or 'ask'")
    if bid <= 0 or ask <= 0:
        raise ValueError(f"non-positive bid/ask: bid={bid}, ask={ask}")
    if bid > ask:
        raise ValueError(f"crossed book: bid={bid} > ask={ask}")
    return float(bid), float(ask)


def spread_pct(ticker: Ticker) -> float:
    """Return the bid/ask spread as a percentage of the mid price."""
    bid, ask = best_bid_ask(ticker)
    mid = (bid + ask) / 2.0
    return (ask - bid) / mid * 100.0


def simple_ohlcv_sma(ohlcv: list[OHLCV], period: int) -> float:
    """Simple moving average of the *close* price over the last ``period`` candles.

    A CCXT candle is ``[timestamp, open, high, low, close, volume]`` so the
    close is index ``4``.

    Raises:
        ValueError: if ``period`` is not positive or there are fewer than
            ``period`` candles.
    """
    if period <= 0:
        raise ValueError("period must be a positive integer")
    if len(ohlcv) < period:
        raise ValueError(f"need at least {period} candles, got {len(ohlcv)}")
    closes = [candle[4] for candle in ohlcv[-period:]]
    return sum(closes) / period


def place_limit_order(
    client: Exchange,
    symbol: str,
    side: str,
    amount: float,
    price: float,
    *,
    params: dict[str, Any] | None = None,
) -> Order:
    """Place a validated limit order through ``client``.

    Args:
        client: any object satisfying the :class:`Exchange` Protocol.
        symbol: unified market symbol, e.g. ``"BTC/USDT"``.
        side: ``"buy"`` or ``"sell"``.
        amount: order size in base currency (must be positive).
        price: limit price (must be positive).
        params: optional exchange-specific parameters forwarded verbatim.

    Raises:
        ValueError: on an invalid side, non-positive amount, or non-positive price.
    """
    normalized = side.lower()
    if normalized not in ("buy", "sell"):
        raise ValueError(f"side must be 'buy' or 'sell', got {side!r}")
    if amount <= 0:
        raise ValueError(f"amount must be positive, got {amount}")
    if price <= 0:
        raise ValueError(f"price must be positive, got {price}")
    return client.create_order(
        symbol=symbol,
        type="limit",
        side=normalized,
        amount=amount,
        price=price,
        params=params or {},
    )
