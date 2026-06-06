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

import itertools
from dataclasses import dataclass, field
from typing import Any, Literal, Protocol, TypedDict, runtime_checkable

# A single CCXT OHLCV candle: [timestamp_ms, open, high, low, close, volume].
OHLCV = list[float]

# CCXT candle column indices, named for readability.
TS, OPEN, HIGH, LOW, CLOSE, VOLUME = range(6)

Side = Literal["buy", "sell"]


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


@dataclass(frozen=True, slots=True)
class Candle:
    """A strongly-typed view over a raw CCXT OHLCV row."""

    timestamp: int
    open: float
    high: float
    low: float
    close: float
    volume: float

    @classmethod
    def from_row(cls, row: OHLCV) -> Candle:
        """Build a :class:`Candle` from a ``[ts, o, h, l, c, v]`` CCXT row."""
        if len(row) < 6:
            raise ValueError(f"OHLCV row needs 6 values, got {len(row)}: {row!r}")
        return cls(
            timestamp=int(row[TS]),
            open=float(row[OPEN]),
            high=float(row[HIGH]),
            low=float(row[LOW]),
            close=float(row[CLOSE]),
            volume=float(row[VOLUME]),
        )


@dataclass(frozen=True, slots=True)
class PortfolioValuation:
    """Result of valuing a balance against quote-denominated prices."""

    total: float
    quote: str
    breakdown: dict[str, float] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class SpreadOpportunity:
    """A cross-venue arbitrage candidate for one symbol.

    ``buy_*`` is the cheapest ask (where you would buy) and ``sell_*`` is the
    richest bid (where you would sell). ``spread_pct`` is positive when the
    sell venue's bid exceeds the buy venue's ask.
    """

    symbol: str
    buy_venue: str
    buy_price: float
    sell_venue: str
    sell_price: float
    spread_pct: float


@dataclass(frozen=True, slots=True)
class Fill:
    """A single simulated fill produced by :class:`ccxt_example.paper.PaperBroker`."""

    id: str
    symbol: str
    side: Side
    amount: float
    price: float
    fee: float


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
    closes = [candle[CLOSE] for candle in ohlcv[-period:]]
    return sum(closes) / period


def simple_ohlcv_rsi(ohlcv: list[OHLCV], period: int = 14) -> float:
    """Wilder's Relative Strength Index over the *close* price.

    Uses the classic simple-average-of-gains/losses formulation over the most
    recent ``period`` price changes (so ``period + 1`` candles are required).
    The result is bounded to ``[0, 100]``; an all-up move returns ``100`` and an
    all-down move returns ``0``.

    Raises:
        ValueError: if ``period`` is not positive or there are too few candles.
    """
    if period <= 0:
        raise ValueError("period must be a positive integer")
    needed = period + 1
    if len(ohlcv) < needed:
        raise ValueError(f"need at least {needed} candles for RSI({period}), got {len(ohlcv)}")
    closes = [candle[CLOSE] for candle in ohlcv[-needed:]]
    gains = 0.0
    losses = 0.0
    for prev, curr in itertools.pairwise(closes):
        change = curr - prev
        if change >= 0:
            gains += change
        else:
            losses -= change
    if losses == 0:
        return 100.0 if gains > 0 else 50.0
    avg_gain = gains / period
    avg_loss = losses / period
    rs = avg_gain / avg_loss
    return 100.0 - (100.0 / (1.0 + rs))


def portfolio_value(
    balances: dict[str, float],
    prices: dict[str, float],
    *,
    quote: str = "USDT",
) -> PortfolioValuation:
    """Value a ``currency -> amount`` balance map in a single quote currency.

    ``prices`` maps each held currency to its price *in the quote currency*.
    The quote currency itself is valued 1:1 and need not appear in ``prices``.
    Zero-amount holdings are ignored.

    Raises:
        ValueError: if a non-zero, non-quote holding has no price, or a price is
            non-positive.
    """
    breakdown: dict[str, float] = {}
    total = 0.0
    for currency, amount in balances.items():
        if amount == 0:
            continue
        if currency == quote:
            price = 1.0
        else:
            if currency not in prices:
                raise ValueError(f"no {quote} price for {currency!r}")
            price = prices[currency]
            if price <= 0:
                raise ValueError(f"non-positive price for {currency!r}: {price}")
        value = amount * price
        breakdown[currency] = value
        total += value
    return PortfolioValuation(total=total, quote=quote, breakdown=breakdown)


def scan_spread(
    venues: dict[str, Exchange],
    symbol: str,
) -> SpreadOpportunity:
    """Scan a set of venues for the best cross-exchange spread on ``symbol``.

    Fetches the ticker for ``symbol`` from every venue, then pairs the lowest
    ask (cheapest place to buy) with the highest bid (richest place to sell).

    Raises:
        ValueError: if fewer than two venues are supplied, or no venue can
            quote the symbol with a valid book.
    """
    if len(venues) < 2:
        raise ValueError("need at least two venues to scan a spread")
    best_bid: tuple[str, float] | None = None
    best_ask: tuple[str, float] | None = None
    for name, exchange in venues.items():
        try:
            bid, ask = best_bid_ask(exchange.fetch_ticker(symbol))
        except (KeyError, ValueError):
            continue
        if best_bid is None or bid > best_bid[1]:
            best_bid = (name, bid)
        if best_ask is None or ask < best_ask[1]:
            best_ask = (name, ask)
    if best_bid is None or best_ask is None:
        raise ValueError(f"no venue could quote a valid book for {symbol!r}")
    sell_venue, sell_price = best_bid
    buy_venue, buy_price = best_ask
    spread = (sell_price - buy_price) / buy_price * 100.0
    return SpreadOpportunity(
        symbol=symbol,
        buy_venue=buy_venue,
        buy_price=buy_price,
        sell_venue=sell_venue,
        sell_price=sell_price,
        spread_pct=spread,
    )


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
