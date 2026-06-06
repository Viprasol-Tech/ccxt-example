"""CCXT recipes — testable trading helpers over an exchange client.

The recipes in :mod:`ccxt_example.recipes` operate over a small
:class:`~ccxt_example.recipes.Exchange` Protocol, so they can be exercised
offline against :class:`~ccxt_example.fake.FakeExchange`, dry-run through the
:class:`~ccxt_example.paper.PaperBroker` simulator, and run unchanged against a
real ``ccxt`` exchange built via :mod:`ccxt_example.live`.
"""

from ccxt_example.fake import FakeExchange
from ccxt_example.paper import PaperBroker
from ccxt_example.recipes import (
    Candle,
    Exchange,
    Fill,
    Order,
    PortfolioValuation,
    SpreadOpportunity,
    Ticker,
    best_bid_ask,
    place_limit_order,
    portfolio_value,
    scan_spread,
    simple_ohlcv_rsi,
    simple_ohlcv_sma,
    spread_pct,
)

__version__ = "0.2.0"

__all__ = [
    "Candle",
    "Exchange",
    "FakeExchange",
    "Fill",
    "Order",
    "PaperBroker",
    "PortfolioValuation",
    "SpreadOpportunity",
    "Ticker",
    "best_bid_ask",
    "place_limit_order",
    "portfolio_value",
    "scan_spread",
    "simple_ohlcv_rsi",
    "simple_ohlcv_sma",
    "spread_pct",
]
