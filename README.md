# ok_okx

CLI tool for the OKX V5 API. Provides complete access to account management, market data, and all algorithmic trading endpoints (Grid, Signal Bot, Recurring Buy, Algo) through a single executable.

**This tool is hard-coded to demo trading mode.** Every request includes the `x-simulated-trading: 1` header. No real funds are ever at risk.

## Quick Start

```bash
# 1. Set up credentials
cp .env.example .env
# Edit .env with your OKX demo API key, secret, and passphrase

# 2. Verify it works
./okx --pretty account config

# 3. Check your balance
./okx --pretty account balance
```

## Prerequisites

- Python 3.10+
- `requests`, `websocket-client`, `python-dotenv`

```bash
pip install requests websocket-client python-dotenv
```

## Credentials

Create a **demo trading** API key at [app.okx.com/account/my-api](https://app.okx.com/en-us/account/my-api). The key must be generated from the demo/simulated trading section. Production keys will not work with this tool.

Required permissions: **Read** + **Trade** (Withdraw is optional and unused).

Fill in `.env`:

```
OKX_API_KEY=your-api-key
OKX_SECRET_KEY=your-secret-key
OKX_PASSPHRASE=your-passphrase
```

## Usage

```
./okx [--pretty] [--raw] <command> <subcommand> [options]
```

Global flags go **before** the command:

| Flag | Effect |
|------|--------|
| `--pretty` | Indent JSON output for readability |
| `--raw` | Return the full OKX API envelope (`{"code":"0","data":[...]}`) instead of just the `data` array |

---

## Commands

### account — Account Operations

```bash
# Get account configuration (mode, permissions, UID)
./okx --pretty account config

# Get balances (all currencies or filtered)
./okx --pretty account balance
./okx --pretty account balance --ccy BTC,USDT

# Get open positions
./okx --pretty account positions
./okx --pretty account positions --instType SWAP

# List available instruments
./okx --pretty account instruments --instType SPOT
./okx --pretty account instruments --instType SWAP --instId BTC-USDT-SWAP
```

### market — Market Data

```bash
# All SPOT tickers
./okx --pretty market tickers --instType SPOT

# Single ticker
./okx --pretty market ticker --instId BTC-USDT

# Candlesticks (default 1H bars)
./okx --pretty market candles --instId BTC-USDT
./okx --pretty market candles --instId BTC-USDT --bar 15m --limit 50

# Order book
./okx --pretty market books --instId BTC-USDT --sz 5
```

Bar sizes: `1m`, `3m`, `5m`, `15m`, `30m`, `1H`, `2H`, `4H`, `6H`, `12H`, `1D`, `1W`, `1M`

### grid — Grid Trading (20 subcommands)

Grid bots place a mesh of buy/sell orders within a price range to harvest volatility.

```bash
# Check AI-recommended parameters for a spot grid
./okx --pretty grid ai-param --algoOrdType grid --instId BTC-USDT

# Compute minimum investment required
./okx --pretty grid min-investment --instId BTC-USDT --algoOrdType grid \
  --maxPx 75000 --minPx 65000 --gridNum 10 --runType 1

# Place a spot grid
./okx --pretty grid place --instId BTC-USDT --algoOrdType grid \
  --maxPx 75000 --minPx 65000 --gridNum 10 --quoteSz 100

# List active grids
./okx --pretty grid list --algoOrdType grid

# Get grid details
./okx --pretty grid details --algoOrdType grid --algoId 123456

# View sub-orders (individual fills)
./okx --pretty grid sub-orders --algoOrdType grid --algoId 123456

# Amend stop-loss/take-profit
./okx --pretty grid amend --algoId 123456 --tpTriggerPx 80000 --slTriggerPx 60000

# Stop a grid (1=keep positions, 2=close positions)
./okx --pretty grid stop --algoId 123456 --instId BTC-USDT \
  --algoOrdType grid --stopType 2

# Withdraw accumulated income from spot grid
./okx --pretty grid withdraw-income --algoId 123456
```

**Contract grid** additions (use `--algoOrdType contract_grid`):

```bash
# Place a contract grid with leverage
./okx --pretty grid place --instId BTC-USDT-SWAP --algoOrdType contract_grid \
  --maxPx 75000 --minPx 65000 --gridNum 10 --sz 1 --direction long --lever 5

# Adjust margin on a running contract grid
./okx --pretty grid margin-balance --algoId 123456 --type add --amt 50

# View contract grid positions
./okx --pretty grid positions --algoOrdType contract_grid --algoId 123456

# Close contract grid position
./okx --pretty grid close-position --algoId 123456
```

Other grid subcommands: `amend-basic`, `cancel-close`, `instant-trigger`, `history`, `compute-margin`, `adjust-investment`, `rsi-backtest`, `max-grid-quantity`

### signal — Signal Bot Trading (17 subcommands)

Signal bots execute trades based on external signals. You create a signal channel, attach a bot, then send sub-orders as your strategy dictates.

```bash
# Create a signal channel
./okx --pretty signal create-signal --signalChanName "my_alpha_strategy"

# List your signals
./okx --pretty signal list-signals

# Create a signal bot attached to a channel
./okx --pretty signal create-bot --signalChanId 12345 \
  --lever 5 --investAmt 1000 --subOrdType 2

# Place a sub-order (the actual trade)
./okx --pretty signal place-sub-order --algoId 67890 \
  --instId BTC-USDT-SWAP --side buy --ordType market --sz 1

# Place a limit sub-order
./okx --pretty signal place-sub-order --algoId 67890 \
  --instId BTC-USDT-SWAP --side sell --ordType limit --sz 1 --px 80000

# Close a position under the signal bot
./okx --pretty signal close-position --algoId 67890 --instId BTC-USDT-SWAP

# Cancel a pending sub-order
./okx --pretty signal cancel-sub-order --algoId 67890 \
  --instId BTC-USDT-SWAP --signalOrdId 11111

# View bot positions
./okx --pretty signal positions --algoId 67890

# View bot details, history, sub-orders, events
./okx --pretty signal details --algoId 67890
./okx --pretty signal list
./okx --pretty signal history
./okx --pretty signal sub-orders --algoId 67890
./okx --pretty signal event-history --algoId 67890

# Adjust margin or TP/SL on a running bot
./okx --pretty signal margin-balance --algoId 67890 --type add --amt 200
./okx --pretty signal amend-tpsl --algoId 67890 --json '{"tpTriggerPx":"85000"}'

# Stop a signal bot
./okx --pretty signal stop-bot --algoId 67890
```

### recurring — Recurring Buy / DCA (7 subcommands)

Dollar-cost averaging into one or more assets on a schedule.

```bash
# Place a daily DCA into BTC and ETH
./okx --pretty recurring place --stgyName "daily_btc_eth" \
  --period daily --amt 100 --investmentCcy USDT --tdMode cash \
  --recurringList '[{"ccy":"BTC","ratio":"0.7"},{"ccy":"ETH","ratio":"0.3"}]'

# List active recurring orders
./okx --pretty recurring list

# Get details
./okx --pretty recurring details --algoId 123456

# View sub-orders (individual purchases)
./okx --pretty recurring sub-orders --algoId 123456

# Amend strategy name
./okx --pretty recurring amend --algoId 123456 --stgyName "new_name"

# Stop
./okx --pretty recurring stop --algoId 123456

# History
./okx --pretty recurring history
```

Periods: `hourly`, `daily`, `weekly`, `monthly`

### algo — Basic Algo Orders (6 subcommands)

Stop-loss, take-profit, trigger orders, iceberg, TWAP.

```bash
# Place a trigger order (buy BTC-USDT when price drops to 65000)
./okx --pretty algo place --instId BTC-USDT --tdMode cash \
  --side buy --ordType trigger --sz 0.01 --triggerPx 65000 --orderPx -1

# Place a conditional stop-loss + take-profit
./okx --pretty algo place --instId BTC-USDT --tdMode cash \
  --side sell --ordType conditional --sz 0.01 \
  --tpTriggerPx 80000 --tpOrdPx -1 --slTriggerPx 60000 --slOrdPx -1

# List active algo orders by type
./okx --pretty algo list --ordType trigger
./okx --pretty algo list --ordType conditional

# Get algo order details
./okx --pretty algo details --algoId 123456

# Cancel an algo order
./okx --pretty algo cancel --algoId 123456 --instId BTC-USDT

# Amend an algo order
./okx --pretty algo amend --algoId 123456 --instId BTC-USDT --newSz 0.02

# History (with state filter)
./okx --pretty algo history --ordType trigger --state effective
```

Order types: `conditional`, `oco`, `trigger`, `move_order_stop`, `iceberg`, `twap`

### trade — Standard Trading (3 subcommands)

Market and Limit orders.

```bash
# Market buy BTC with 1000 USDT
./okx --pretty trade place --instId BTC-USDT --tdMode cash \
  --side buy --ordType market --sz 1000 --tgtCcy quote_ccy

# Limit sell BTC at 75000
./okx --pretty trade place --instId BTC-USDT --tdMode cash \
  --side sell --ordType limit --sz 0.01 --px 75000

# List pending orders
./okx --pretty trade list --instType SPOT

# Order history
./okx --pretty trade history --instType SPOT --limit 5
```

### asset — Funding Operations (1 subcommand)

```bash
# Simulated withdrawal (Note: Blocked in demo mode by OKX API)
./okx --pretty asset withdrawal --ccy USDT --amt 1000 \
  --dest 4 --toAddr 0x123... --chain USDT-ERC20
```

### ws — WebSocket Subscribe & Listen

Real-time streaming from OKX WebSocket channels.

```bash
# Listen to account updates (private channel, requires auth)
./okx --pretty ws subscribe --type private --channel account --timeout 30

# Listen to grid bot updates (business channel)
./okx --pretty ws subscribe --type business --channel grid-orders-spot \
  --instType SPOT --timeout 60

# Listen to market tickers (public channel, no auth needed)
./okx --pretty ws subscribe --type public --channel tickers \
  --instId BTC-USDT --count 5

# Listen to algo order updates
./okx --pretty ws subscribe --type business --channel orders-algo
```

| Type | Auth | Use Case |
|------|------|----------|
| `private` | Yes | Account balance, positions |
| `business` | Yes | Grid orders, signal orders, algo orders, candlesticks |
| `public` | No | Tickers, order book, trades, funding rates |

Options: `--timeout` (seconds, default 30), `--count` (stop after N messages), `--instId`, `--instType`, `--instFamily`

---

## The --json Escape Hatch

Every POST command accepts `--json '{...}'` to bypass named flags entirely. This gives you full access to every parameter in the OKX V5 API spec, not just the ones exposed as CLI flags.

```bash
# Named flags (convenient for common params)
./okx --pretty grid place --instId BTC-USDT --algoOrdType grid \
  --maxPx 75000 --minPx 65000 --gridNum 10 --quoteSz 100

# Equivalent using --json (full control)
./okx --pretty grid place --json '{
  "instId": "BTC-USDT",
  "algoOrdType": "grid",
  "maxPx": "75000",
  "minPx": "65000",
  "gridNum": "10",
  "quoteSz": "100",
  "runType": "1",
  "tpTriggerPx": "80000"
}'
```

When `--json` is provided, all other flags for that subcommand are ignored. The JSON body is sent directly to the OKX API.

---

## Output Behavior

- **Default**: Commands print compact JSON to stdout. Errors print to stderr as JSON with a non-zero exit code.
- **`--pretty`**: Indented JSON for human reading.
- **`--raw`**: Returns the full OKX envelope `{"code":"0","msg":"","data":[...]}` instead of unwrapping the `data` array.

Pipe-friendly:

```bash
# Extract the last price
./okx market ticker --instId BTC-USDT | jq '.[0].last'

# List all SPOT instrument IDs
./okx account instruments --instType SPOT | jq '.[].instId'

# Count active grids
./okx grid list --algoOrdType grid | jq 'length'
```

---

## Error Handling

On API errors (OKX returns `code != "0"`), the tool:

1. Prints the error to **stderr** as JSON: `{"error": true, "code": "51000", "msg": "...", "data": [...]}`
2. Exits with code **1**

Common error codes:

| Code | Meaning |
|------|---------|
| `50101` | API key doesn't match environment (production key used with demo header) |
| `50119` | API key doesn't exist (wrong domain or key not yet propagated) |
| `51000` | Parameter error |
| `51001` | Instrument not found |
| `58000` | Insufficient funds |
| `50011` | Rate limit reached |

---

## Architecture

```
ok_okx/
├── okx                          # Entry point (chmod +x)
├── .env                         # Credentials (git-ignored)
├── .env.example                 # Credential template
├── okx_modules/
│   ├── __init__.py
│   ├── config.py                # OKXConfig, URLs, demo header, .env loading
│   ├── auth.py                  # HMAC-SHA256 signing (REST + WS variants)
│   ├── rest_client.py           # Signed HTTP client (requests.Session)
│   ├── ws_client.py             # WebSocket manager (private/business/public)
│   ├── instruments.py           # instId <-> instIdCode mapping cache
│   └── commands/
│       ├── __init__.py          # Command registry
│       ├── account.py           # 4 subcommands
│       ├── market.py            # 4 subcommands
│       ├── grid.py              # 20 subcommands
│       ├── signal.py            # 17 subcommands
│       ├── recurring.py         # 7 subcommands
│       ├── algo.py              # 6 subcommands
│       ├── trade.py             # 3 subcommands
│       ├── asset.py             # 1 subcommand
│       └── ws.py                # 1 subcommand
└── okx_api_docs/                # Extracted OKX V5 API documentation
    ├── okx_v5_api.json          # Full API spec (443 endpoints, hierarchical)
    ├── okx_index.txt            # Flat grep-able endpoint index
    ├── navigating_okx_docs.md   # jq recipes for querying the JSON
    └── OKX V5 API Demo Trading Guide.md
```

### Key Design Decisions

**Demo-only safety**: The `x-simulated-trading: 1` header is hard-coded into the HTTP session in `rest_client.py`. There is no flag to disable it. Switching to production requires a conscious code change.

**Dual-signature auth**: REST uses ISO 8601 timestamps. WebSocket login uses Unix epoch seconds. Two separate functions in `auth.py`, no shared state.

**Envelope unwrapping**: By default, commands return only the `data` array from `{"code":"0","data":[...]}`. Use `--raw` to get the full envelope.

**`--json` escape hatch**: Named CLI flags cover common parameters for discoverability. `--json` bypasses them completely for full API spec access. An AI agent can construct exact payloads from the API docs without being constrained by which flags are exposed.

**Synchronous WebSocket**: `ws subscribe` connects, subscribes, prints N messages, and exits. No asyncio. Suitable for inspection and short-lived monitoring.

---

## API Documentation Reference

The `okx_api_docs/` directory contains the complete extracted OKX V5 API documentation:

```bash
# Find an endpoint by keyword
grep -i "grid" okx_api_docs/okx_index.txt

# Get full endpoint details
jq '.. | objects | select(.id? == "order-book-trading-grid-trading-post-place-grid-algo-order")' \
  okx_api_docs/okx_v5_api.json

# Get request parameters for an endpoint
jq '.. | objects | select(.http_path? == "/api/v5/tradingBot/grid/order-algo") | .request_parameters.rows[]' \
  okx_api_docs/okx_v5_api.json

# See all jq recipes
cat okx_api_docs/navigating_okx_docs.md
```

---

## Complete Subcommand Reference

| Command | Subcommand | Method | API Path |
|---------|-----------|--------|----------|
| account | config | GET | /api/v5/account/config |
| account | balance | GET | /api/v5/account/balance |
| account | positions | GET | /api/v5/account/positions |
| account | instruments | GET | /api/v5/public/instruments |
| market | tickers | GET | /api/v5/market/tickers |
| market | ticker | GET | /api/v5/market/ticker |
| market | candles | GET | /api/v5/market/candles |
| market | books | GET | /api/v5/market/books |
| grid | place | POST | /api/v5/tradingBot/grid/order-algo |
| grid | amend-basic | POST | /api/v5/tradingBot/grid/amend-algo-basic-param |
| grid | amend | POST | /api/v5/tradingBot/grid/amend-order-algo |
| grid | stop | POST | /api/v5/tradingBot/grid/stop-order-algo |
| grid | close-position | POST | /api/v5/tradingBot/grid/close-position |
| grid | cancel-close | POST | /api/v5/tradingBot/grid/cancel-close-order |
| grid | instant-trigger | POST | /api/v5/tradingBot/grid/order-instant-trigger |
| grid | list | GET | /api/v5/tradingBot/grid/orders-algo-pending |
| grid | history | GET | /api/v5/tradingBot/grid/orders-algo-history |
| grid | details | GET | /api/v5/tradingBot/grid/orders-algo-details |
| grid | sub-orders | GET | /api/v5/tradingBot/grid/sub-orders |
| grid | positions | GET | /api/v5/tradingBot/grid/positions |
| grid | withdraw-income | POST | /api/v5/tradingBot/grid/withdraw-income |
| grid | compute-margin | POST | /api/v5/tradingBot/grid/compute-margin-balance |
| grid | margin-balance | POST | /api/v5/tradingBot/grid/margin-balance |
| grid | adjust-investment | POST | /api/v5/tradingBot/grid/adjust-investment |
| grid | ai-param | GET | /api/v5/tradingBot/grid/ai-param |
| grid | min-investment | POST | /api/v5/tradingBot/grid/min-investment |
| grid | rsi-backtest | GET | /api/v5/tradingBot/public/rsi-back-testing |
| grid | max-grid-quantity | GET | /api/v5/tradingBot/grid/grid-quantity |
| signal | create-signal | POST | /api/v5/tradingBot/signal/create-signal |
| signal | list-signals | GET | /api/v5/tradingBot/signal/signals |
| signal | create-bot | POST | /api/v5/tradingBot/signal/order-algo |
| signal | stop-bot | POST | /api/v5/tradingBot/signal/stop-order-algo |
| signal | margin-balance | POST | /api/v5/tradingBot/signal/margin-balance |
| signal | amend-tpsl | POST | /api/v5/tradingBot/signal/amendTPSL |
| signal | set-instruments | POST | /api/v5/tradingBot/signal/set-instruments |
| signal | details | GET | /api/v5/tradingBot/signal/orders-algo-details |
| signal | list | GET | /api/v5/tradingBot/signal/orders-algo-pending |
| signal | history | GET | /api/v5/tradingBot/signal/orders-algo-history |
| signal | positions | GET | /api/v5/tradingBot/signal/positions |
| signal | positions-history | GET | /api/v5/tradingBot/signal/positions-history |
| signal | close-position | POST | /api/v5/tradingBot/signal/close-position |
| signal | place-sub-order | POST | /api/v5/tradingBot/signal/sub-order |
| signal | cancel-sub-order | POST | /api/v5/tradingBot/signal/cancel-sub-order |
| signal | sub-orders | GET | /api/v5/tradingBot/signal/sub-orders |
| signal | event-history | GET | /api/v5/tradingBot/signal/event-history |
| recurring | place | POST | /api/v5/tradingBot/recurring/order-algo |
| recurring | amend | POST | /api/v5/tradingBot/recurring/amend-order-algo |
| recurring | stop | POST | /api/v5/tradingBot/recurring/stop-order-algo |
| recurring | list | GET | /api/v5/tradingBot/recurring/orders-algo-pending |
| recurring | history | GET | /api/v5/tradingBot/recurring/orders-algo-history |
| recurring | details | GET | /api/v5/tradingBot/recurring/orders-algo-details |
| recurring | sub-orders | GET | /api/v5/tradingBot/recurring/sub-orders |
| algo | place | POST | /api/v5/trade/order-algo |
| algo | cancel | POST | /api/v5/trade/cancel-algos |
| algo | amend | POST | /api/v5/trade/amend-algos |
| algo | details | GET | /api/v5/trade/order-algo |
| algo | list | GET | /api/v5/trade/orders-algo-pending |
| algo | history | GET | /api/v5/trade/orders-algo-history |
| trade | place | POST | /api/v5/trade/order |
| trade | list | GET | /api/v5/trade/orders-pending |
| trade | history | GET | /api/v5/trade/orders-history |
| asset | withdrawal | POST | /api/v5/asset/withdrawal |
| ws | subscribe | WS | /ws/v5/{private,business,public} |
