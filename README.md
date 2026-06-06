<div align="center">

<img src="docs/assets/logo.png" alt="Viprasol Tech" width="120" />

# ccxt-example

**Practical CCXT recipes — fetch tickers/OHLCV and place orders, with an offline-testable layer.**

_Built and maintained by Viprasol Tech._

[![CI](https://github.com/Viprasol-Tech/ccxt-example/actions/workflows/ci.yml/badge.svg)](https://github.com/Viprasol-Tech/ccxt-example/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/python-3.11%2B-blue.svg)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Code style: ruff](https://img.shields.io/badge/lint-ruff-261230.svg)](https://github.com/astral-sh/ruff)

</div>

---

## Why this repo

Most CCXT examples are throwaway scripts wired straight to a live exchange — impossible
to test, easy to break. This repo shows the alternative: **trading logic written against a
tiny `Exchange` Protocol** so the *same functions* run against a real `ccxt` exchange in
production and against an in-memory `FakeExchange` in your test-suite. No network, no API
keys, fully deterministic tests.

## Features

- **Testable recipes** in `ccxt_example.recipes` over an `Exchange` Protocol
  (`fetch_ticker`, `fetch_ohlcv`, `create_order`, `fetch_balance`).
- `best_bid_ask` / `spread_pct` — validate a ticker and compute the spread.
- `simple_ohlcv_sma` — close-price SMA over the last *N* CCXT candles.
- `place_limit_order` — validated limit-order helper (side / amount / price checks).
- **`FakeExchange`** — deterministic, in-memory exchange that records orders.
- **`live.py`** — build a real `ccxt` exchange (lazy import, env-var credentials, sandbox).
- **Offline CLI demo** and a green `ruff` + `mypy` + `pytest` gate.

## Quickstart

```bash
# 1. Install (dev tools only — the core has zero runtime deps)
pip install -e ".[dev]"

# 2. Run the offline demo (FakeExchange, no keys, no network)
python -m ccxt_example.cli

# 3. Run the checks
ruff check .
mypy src/ccxt_example/recipes.py src/ccxt_example/fake.py
pytest -q
```

## Usage — offline (testable)

```python
from ccxt_example import FakeExchange, best_bid_ask, place_limit_order, simple_ohlcv_sma

client = FakeExchange(
    tickers={"BTC/USDT": {"bid": 60_000.0, "ask": 60_030.0}},
    ohlcv={"BTC/USDT": [[0, 0, 0, 0, 100.0 + i, 1.0] for i in range(20)]},
)

bid, ask = best_bid_ask(client.fetch_ticker("BTC/USDT"))
sma = simple_ohlcv_sma(client.fetch_ohlcv("BTC/USDT", limit=10), period=10)
order = place_limit_order(client, "BTC/USDT", side="buy", amount=0.001, price=bid)
```

## Usage — live with real CCXT

Install the live extra and provide credentials (read-only recipes need none):

```bash
pip install -e ".[live]"
export CCXT_API_KEY=...   # or copy .env.example -> .env
export CCXT_SECRET=...
```

```python
from ccxt_example.live import build_exchange
from ccxt_example.recipes import best_bid_ask, place_limit_order, simple_ohlcv_sma

exchange = build_exchange("binance", sandbox=True)   # any ccxt exchange id

bid, ask = best_bid_ask(exchange.fetch_ticker("BTC/USDT"))
sma = simple_ohlcv_sma(exchange.fetch_ohlcv("BTC/USDT", timeframe="1h", limit=50), period=20)
order = place_limit_order(exchange, "BTC/USDT", side="buy", amount=0.001, price=bid)
print(order["id"], sma)
```

Because every recipe takes the `Exchange` Protocol, the live `exchange` and the
`FakeExchange` are interchangeable — write tests once, ship with confidence.

## Project layout

```
src/ccxt_example/
  recipes.py   # Exchange Protocol + pure, testable recipes
  fake.py      # in-memory FakeExchange for offline tests
  live.py      # build a real ccxt exchange (lazy import)
  cli.py       # offline demo over FakeExchange
tests/         # pytest suite over FakeExchange
```

## Disclaimer

This project is provided for **educational purposes only** and is **not financial advice**.
Trading cryptocurrencies carries substantial risk. Test on a sandbox/testnet first and never
trade with funds you cannot afford to lose. You are solely responsible for your own decisions.

## Contributing

Issues and pull requests are welcome. Please run `ruff check .`, `ruff format .`,
`mypy`, and `pytest -q` before opening a PR.

## Contact — Viprasol Tech Private Limited

- Website: [viprasol.com](https://viprasol.com)
- Email: [support@viprasol.com](mailto:support@viprasol.com)
- Telegram: [t.me/viprasol_help](https://t.me/viprasol_help) | WhatsApp: +91 96336 52112
- GitHub: [@Viprasol-Tech](https://github.com/Viprasol-Tech) | [LinkedIn](https://www.linkedin.com/in/viprasol/) | X [@viprasol](https://twitter.com/viprasol)

## License

[MIT](LICENSE) (c) 2025 Viprasol Tech Private Limited
