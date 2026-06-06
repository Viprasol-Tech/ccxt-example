<div align="center">

<img src="docs/assets/logo.png" alt="Viprasol Tech" width="120" />

# ccxt-example

**Testable CCXT recipes — tickers & OHLCV, SMA/RSI indicators, portfolio valuation, cross-exchange spread scanning, and a paper-trading simulator — all runnable offline.**

_Built and maintained by Viprasol Tech._

[![CI](https://github.com/Viprasol-Tech/ccxt-example/actions/workflows/ci.yml/badge.svg)](https://github.com/Viprasol-Tech/ccxt-example/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/python-3.11%2B-blue.svg)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Code style: ruff](https://img.shields.io/badge/lint-ruff-261230.svg)](https://github.com/astral-sh/ruff)
[![Typed: mypy strict](https://img.shields.io/badge/typed-mypy%20strict-2a6db2.svg)](https://mypy-lang.org/)
[![Tests](https://img.shields.io/badge/tests-54%20passing-brightgreen.svg)](#testing)
[![Zero runtime deps](https://img.shields.io/badge/runtime%20deps-0-success.svg)](#)

</div>

---

## Why this repo

Most CCXT examples are throwaway scripts wired straight to a live exchange — impossible
to test, easy to break. This repo shows the alternative: **trading logic written against a
tiny `Exchange` Protocol** so the *same functions* run against a real `ccxt` exchange in
production, a deterministic `FakeExchange` in your tests, and a `PaperBroker` simulator for
realistic dry-runs. No network, no API keys, fully deterministic.

## ✨ Features

- 🧩 **`Exchange` Protocol** — recipes depend on a 4-method slice (`fetch_ticker`, `fetch_ohlcv`, `create_order`, `fetch_balance`), not a concrete client.
- 📊 **Indicators** — `simple_ohlcv_sma` and `simple_ohlcv_rsi` (Wilder's RSI, bounded `[0, 100]`).
- 💰 **Portfolio valuation** — `portfolio_value` values a multi-asset balance in any quote currency.
- 🔀 **Cross-exchange spread scan** — `scan_spread` pairs the cheapest ask with the richest bid across venues.
- 📈 **Best bid/ask & spread** — `best_bid_ask` and `spread_pct` validate and measure a book.
- 🛡️ **Validated orders** — `place_limit_order` enforces side / amount / price.
- 🧪 **`PaperBroker` simulator** — *is* an `Exchange`: simulates fills, fees, cash, positions, and mark-to-market `equity()`.
- 🤖 **`FakeExchange`** — deterministic in-memory exchange that records orders.
- 🔌 **`live.build_exchange`** — build a real `ccxt` exchange (lazy import, env-var creds, sandbox).
- ✅ **Typed models** — `Candle`, `PortfolioValuation`, `SpreadOpportunity`, `Fill`, plus a green `ruff` + `mypy --strict` + `pytest` gate.

## 🚀 Quickstart

```bash
# 1. Install (dev tools only — the core has zero runtime deps)
pip install -e ".[dev]"

# 2. Run the offline demo (fakes + paper broker, no keys, no network)
python -m ccxt_example.cli

# 3. Run the checks
ruff check . && mypy src && pytest -q
```

## 🧑‍💻 Usage — offline (testable)

```python
from ccxt_example import (
    FakeExchange,
    best_bid_ask,
    portfolio_value,
    scan_spread,
    simple_ohlcv_rsi,
    simple_ohlcv_sma,
)

client = FakeExchange(
    tickers={"BTC/USDT": {"bid": 60_000.0, "ask": 60_030.0}},
    ohlcv={"BTC/USDT": [[0, 0, 0, 0, 100.0 + i, 1.0] for i in range(20)]},
)

bid, ask = best_bid_ask(client.fetch_ticker("BTC/USDT"))
sma = simple_ohlcv_sma(client.fetch_ohlcv("BTC/USDT", limit=10), period=10)
rsi = simple_ohlcv_rsi(client.fetch_ohlcv("BTC/USDT"), period=14)

# Value a multi-asset balance in USDT.
value = portfolio_value({"USDT": 1_000.0, "BTC": 0.05}, {"BTC": 60_015.0})
print(value.total, value.breakdown)

# Find the best cross-exchange edge.
other = FakeExchange(tickers={"BTC/USDT": {"bid": 60_120.0, "ask": 60_150.0}})
opp = scan_spread({"alpha": client, "beta": other}, "BTC/USDT")
print(opp.buy_venue, opp.sell_venue, opp.spread_pct)
```

## 🧪 Usage — paper trading (dry-run a strategy)

`PaperBroker` satisfies the `Exchange` Protocol, so every recipe drives it unchanged:

```python
from ccxt_example import FakeExchange, PaperBroker

feed = FakeExchange(tickers={"BTC/USDT": {"bid": 100.0, "ask": 101.0}})
broker = PaperBroker(feed, cash=10_000.0, fee_rate=0.001)

broker.create_order("BTC/USDT", "market", "buy", 1.0)   # fills at the ask
broker.create_order("BTC/USDT", "limit", "sell", 1.0, price=200.0)  # rests (not marketable)

print(broker.cash, broker.positions, broker.equity())
print([f.price for f in broker.fills])
```

## 🌐 Usage — live with real CCXT

```bash
pip install -e ".[live]"
export CCXT_API_KEY=...   # or copy .env.example -> .env
export CCXT_SECRET=...
```

```python
from ccxt_example.live import build_exchange
from ccxt_example.recipes import best_bid_ask, simple_ohlcv_rsi

exchange = build_exchange("binance", sandbox=True)   # any ccxt exchange id
bid, ask = best_bid_ask(exchange.fetch_ticker("BTC/USDT"))
rsi = simple_ohlcv_rsi(exchange.fetch_ohlcv("BTC/USDT", timeframe="1h", limit=50))
```

Because every recipe takes the `Exchange` Protocol, the live `exchange`, the `FakeExchange`,
and the `PaperBroker` are interchangeable — write tests once, ship with confidence.

## 🏗️ Architecture

```mermaid
flowchart LR
    R[recipes.py<br/>pure functions + models] -->|depends on| P{{Exchange Protocol}}
    F[FakeExchange] -. satisfies .-> P
    B[PaperBroker<br/>simulated fills] -. satisfies .-> P
    L[live.build_exchange<br/>real ccxt] -. satisfies .-> P
    B -->|price oracle| F
    C[cli.py demo] --> R
    C --> B
    T[pytest suite] --> R
    T --> B
```

## 📚 API reference

| Symbol | Kind | Purpose |
| --- | --- | --- |
| `Exchange` | Protocol | 4-method slice of the ccxt API the recipes depend on |
| `best_bid_ask(ticker)` | function | Validate a book and return `(bid, ask)` |
| `spread_pct(ticker)` | function | Bid/ask spread as a percent of mid |
| `simple_ohlcv_sma(ohlcv, period)` | function | Close-price simple moving average |
| `simple_ohlcv_rsi(ohlcv, period=14)` | function | Wilder's RSI, bounded `[0, 100]` |
| `portfolio_value(balances, prices, quote=)` | function | Value a balance map → `PortfolioValuation` |
| `scan_spread(venues, symbol)` | function | Best cross-venue edge → `SpreadOpportunity` |
| `place_limit_order(client, ...)` | function | Validated limit-order helper |
| `FakeExchange` | class | Deterministic in-memory exchange |
| `PaperBroker` | class | Simulator with fills, fees, positions, `equity()` |
| `Candle` / `PortfolioValuation` / `SpreadOpportunity` / `Fill` | dataclass | Typed result models |
| `live.build_exchange(...)` | function | Build a real ccxt exchange (lazy import) |

## 🗺️ Roadmap

- [x] `Exchange` Protocol + `FakeExchange`
- [x] SMA / RSI indicators
- [x] Portfolio valuation
- [x] Cross-exchange spread scan
- [x] Paper-trading simulator with fees & positions
- [ ] EMA / MACD / Bollinger indicators
- [ ] Order-book depth modelling in the paper broker
- [ ] Async (`ccxt.pro`) feed adapter

## ❓ FAQ

**Do I need API keys to try it?** No. The demo, fakes, and paper broker are fully offline.

**Why a Protocol instead of subclassing a ccxt exchange?** It keeps the trading logic pure and
swappable — the exact same recipe runs against fake, paper, and live exchanges.

**Is the paper broker realistic?** It models the spread (buys fill at the ask, sells at the bid),
proportional taker fees, cash/position accounting, and resting limit orders. It does not model
partial fills against depth — that is on the roadmap.

## 🤝 Contributing

Issues and pull requests are welcome. Please run `ruff check .`, `ruff format .`,
`mypy src`, and `pytest -q` before opening a PR.

## ⚠️ Disclaimer

This project is provided for **educational purposes only** and is **not financial advice**.
Trading cryptocurrencies carries substantial risk. Test on a sandbox/testnet first and never
trade with funds you cannot afford to lose. You are solely responsible for your own decisions.

## Contact — Viprasol Tech Private Limited

- Website: [viprasol.com](https://viprasol.com)
- Email: [support@viprasol.com](mailto:support@viprasol.com)
- Telegram: [t.me/viprasol_help](https://t.me/viprasol_help) | WhatsApp: +91 96336 52112
- GitHub: [@Viprasol-Tech](https://github.com/Viprasol-Tech) | [LinkedIn](https://www.linkedin.com/in/viprasol/) | X [@viprasol](https://twitter.com/viprasol)

## License

[MIT](LICENSE) (c) 2025 Viprasol Tech Private Limited
