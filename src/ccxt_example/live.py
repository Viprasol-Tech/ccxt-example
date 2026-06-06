"""Helpers for building a *real* ``ccxt`` exchange client.

``ccxt`` is imported lazily inside :func:`build_exchange` so that the rest of
the package (and the entire test-suite) works without ``ccxt`` installed.  The
object returned by :func:`build_exchange` satisfies the
:class:`ccxt_example.recipes.Exchange` Protocol, so every recipe runs against it
unchanged.

This module is intentionally **not** imported by the tests.
"""

from __future__ import annotations

import os
from typing import Any

from ccxt_example.recipes import Exchange


def build_exchange(
    exchange_id: str = "binance",
    *,
    api_key: str | None = None,
    secret: str | None = None,
    sandbox: bool = False,
    enable_rate_limit: bool = True,
    options: dict[str, Any] | None = None,
) -> Exchange:
    """Construct and return a configured ``ccxt`` exchange instance.

    Credentials fall back to the ``CCXT_API_KEY`` / ``CCXT_SECRET`` environment
    variables when not passed explicitly. Read-only recipes (tickers, OHLCV)
    work without any credentials.

    Args:
        exchange_id: any ``ccxt`` exchange id, e.g. ``"binance"``, ``"kraken"``.
        api_key: API key; defaults to ``$CCXT_API_KEY``.
        secret: API secret; defaults to ``$CCXT_SECRET``.
        sandbox: enable the exchange testnet/sandbox if it supports one.
        enable_rate_limit: let ``ccxt`` throttle requests (recommended).
        options: extra ``ccxt`` options merged into the config.

    Returns:
        A configured exchange satisfying the :class:`Exchange` Protocol.

    Raises:
        ImportError: if ``ccxt`` is not installed (``pip install ccxt``).
        ValueError: if ``exchange_id`` is not a known ``ccxt`` exchange.
    """
    try:
        import ccxt
    except ImportError as exc:  # pragma: no cover - exercised only without ccxt
        raise ImportError(
            "ccxt is required for live trading. Install it with: pip install ccxt"
        ) from exc

    if not hasattr(ccxt, exchange_id):
        raise ValueError(f"unknown ccxt exchange id: {exchange_id!r}")

    config: dict[str, Any] = {
        "apiKey": api_key or os.environ.get("CCXT_API_KEY"),
        "secret": secret or os.environ.get("CCXT_SECRET"),
        "enableRateLimit": enable_rate_limit,
    }
    if options:
        config["options"] = options

    exchange = getattr(ccxt, exchange_id)(config)
    if sandbox:
        exchange.set_sandbox_mode(True)
    return exchange  # type: ignore[no-any-return]
