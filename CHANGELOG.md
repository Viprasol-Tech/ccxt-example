# Changelog

All notable changes to this project are documented here.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.2.0] - 2025-06-06

### Added

- `simple_ohlcv_rsi` — Wilder's Relative Strength Index over close prices, bounded to `[0, 100]`.
- `portfolio_value` — value a multi-asset balance map in a single quote currency, returning a typed `PortfolioValuation`.
- `scan_spread` — cross-exchange spread scanner that pairs the cheapest ask with the richest bid across venues, returning a typed `SpreadOpportunity`.
- `PaperBroker` — a paper-trading simulator (`ccxt_example.paper`) that satisfies the `Exchange` Protocol, so every recipe dry-runs against it with realistic fills, fees, cash, positions, and mark-to-market `equity()`.
- New typed models: `Candle` (named OHLCV accessor with `from_row`), `PortfolioValuation`, `SpreadOpportunity`, `Fill`, plus a `Side` literal and named OHLCV column constants.
- Expanded offline CLI demo covering RSI, portfolio valuation, spread scanning, and a paper-traded round trip.

### Changed

- Recipes now reference named OHLCV column indices instead of magic numbers.
- Roughly doubled the test-suite with real assertions across indicators, models, valuation, spread scanning, and the paper broker.

## [0.1.0] - 2025-06-06

### Added

- `Exchange` Protocol and pure recipes: `best_bid_ask`, `spread_pct`, `simple_ohlcv_sma`, `place_limit_order`.
- `FakeExchange` in-memory test double and `live.build_exchange` for real `ccxt` clients.
- Offline CLI demo and CI gate (`ruff` + `mypy` + `pytest`).

[0.2.0]: https://github.com/Viprasol-Tech/ccxt-example/releases/tag/v0.2.0
[0.1.0]: https://github.com/Viprasol-Tech/ccxt-example/releases/tag/v0.1.0
