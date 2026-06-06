"""CCXT recipes — testable trading helpers over an exchange client.

The recipes in :mod:`ccxt_example.recipes` operate over a small
:class:`~ccxt_example.recipes.Exchange` Protocol, so they can be exercised
offline against :class:`~ccxt_example.fake.FakeExchange` and against a real
``ccxt`` exchange built via :mod:`ccxt_example.live`.
"""

from ccxt_example.fake import FakeExchange
from ccxt_example.recipes import (
    Exchange,
    Order,
    Ticker,
    best_bid_ask,
    place_limit_order,
    simple_ohlcv_sma,
    spread_pct,
)

__version__ = "0.1.0"

__all__ = [
    "Exchange",
    "FakeExchange",
    "Order",
    "Ticker",
    "best_bid_ask",
    "place_limit_order",
    "simple_ohlcv_sma",
    "spread_pct",
]
