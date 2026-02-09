# OKX Trading Bots — Backtesting Reference

How each OKX bot works, what parameters control it, and how to simulate it locally against historical data.

---

## 1. Grid Trading

A server-side bot that places a mesh of buy/sell limit orders across a price range. When price oscillates, grid levels fill and the spread between buy/sell is captured as profit.

### 1.1 How It Works

1. You define a **price range** (`minPx` to `maxPx`) and **grid count** (`gridNum`)
2. OKX divides the range into evenly spaced levels (arithmetic or geometric)
3. Buy orders sit below current price, sell orders sit above
4. When price drops and hits a buy level → fills → a sell order is placed one level above
5. When price rises and hits a sell level → fills → a buy order is placed one level below
6. Each completed buy→sell cycle captures the spread as **grid profit**
7. **Float profit** = unrealized PnL from held inventory vs current price
8. **Total PnL** = grid profit + float profit

### 1.2 Bot Types

| `algoOrdType` | Description | Key Differences |
|---|---|---|
| `grid` | **Spot Grid** — buy/sell the actual asset | Uses `quoteSz`/`baseSz` for investment. No leverage. |
| `contract_grid` | **Contract Grid** — trade perpetual swaps | Uses `sz` (USDT margin), `lever`, `direction` (long/short/neutral). Has liquidation risk. |

### 1.3 Place Grid Order — Full Parameters

**`POST /api/v5/tradingBot/grid/order-algo`** · Rate: 20 req/2s

#### Common Parameters (Both Spot & Contract)

| Parameter | Type | Required | Description |
|---|---|---|---|
| `instId` | String | Yes | e.g. `BTC-USDT` (spot) or `BTC-USDT-SWAP` (contract) |
| `algoOrdType` | String | Yes | `grid` or `contract_grid` |
| `maxPx` | String | Yes | Upper price of range |
| `minPx` | String | Yes | Lower price of range |
| `gridNum` | String | Yes | Number of grid levels |
| `runType` | String | No | `1`: Arithmetic (default), `2`: Geometric |
| `tpTriggerPx` | String | No | Take-profit trigger price |
| `slTriggerPx` | String | No | Stop-loss trigger price |
| `algoClOrdId` | String | No | Client-supplied ID (up to 32 chars) |
| `profitSharingRatio` | String | No | `0`, `0.1`, `0.2`, or `0.3` |
| `triggerParams` | Array | No | Delayed/conditional start/stop triggers (see below) |

#### Spot Grid Only

| Parameter | Type | Required | Description |
|---|---|---|---|
| `quoteSz` | String | Conditional | Investment in quote currency (e.g. USDT). Either `quoteSz` or `baseSz` required. |
| `baseSz` | String | Conditional | Investment in base currency (e.g. BTC). Either `quoteSz` or `baseSz` required. |
| `tradeQuoteCcy` | String | No | Quote currency for trading (defaults to pair's quote) |

#### Contract Grid Only

| Parameter | Type | Required | Description |
|---|---|---|---|
| `sz` | String | Yes | Margin in USDT |
| `direction` | String | Yes | `long`, `short`, or `neutral` |
| `lever` | String | Yes | Leverage multiplier |
| `basePos` | Boolean | No | Open position immediately on activation (default: false). Omit for `neutral`. |
| `tpRatio` | String | No | Take profit ratio (e.g. `0.1` = 10%) |
| `slRatio` | String | No | Stop loss ratio (e.g. `0.1` = 10%) |

#### Trigger Parameters (Optional Delayed Start/Stop)

| Parameter | Type | Required | Description |
|---|---|---|---|
| `triggerAction` | String | Yes | `start` or `stop` |
| `triggerStrategy` | String | Yes | `instant` (default), `price`, or `rsi` |
| `delaySeconds` | String | No | Delay after trigger fires |
| `triggerPx` | String | No | Price threshold (when `triggerStrategy=price`) |
| `timeframe` | String | No | RSI candle period: `3m`,`5m`,`15m`,`30m`,`1H`,`4H`,`1D` |
| `thold` | String | No | RSI threshold (1-100) |
| `triggerCond` | String | No | RSI condition: `cross_up`,`cross_down`,`above`,`below`,`cross` |
| `timePeriod` | String | No | RSI lookback period (default: 14) |
| `stopType` | String | No | On stop: Spot→`1`:sell base/`2`:keep. Contract→`1`:close all/`2`:keep positions. |

### 1.4 Grid State (from Order Details Response)

When querying a running grid, the response includes:

| Field | What It Means |
|---|---|
| `state` | `starting`, `running`, `stopping`, `no_close_position`, `stopped` |
| `totalPnl` | Total P&L (grid profit + float profit) |
| `pnlRatio` | P&L as ratio of investment |
| `gridProfit` | Realized profit from completed grid cycles |
| `floatProfit` | Unrealized P&L from held inventory |
| `tradeNum` | Number of individual trades executed |
| `arbitrageNum` | Number of completed buy→sell arbitrage cycles |
| `singleAmt` | Amount per grid level |
| `runPx` | Price when bot was launched |
| `annualizedRate` | Grid annualized return rate |
| `totalAnnualizedRate` | Total annualized return rate |
| `investment` | Total capital invested |
| `activeOrdNum` | Count of pending sub-orders |
| `curQuoteSz` / `curBaseSz` | Current holdings (spot only) |
| `actualLever` / `liqPx` | Actual leverage & liquidation price (contract only) |
| `fee` / `fundingFee` | Accumulated fees (contract only) |

### 1.5 Helper Endpoints (Public, No Auth)

#### AI Parameter Recommendation
**`GET /api/v5/tradingBot/grid/ai-param`**

Returns OKX's recommended grid configuration based on historical performance.

| Request | Description |
|---|---|
| `algoOrdType` | `grid` or `contract_grid` |
| `instId` | e.g. `BTC-USDT` |
| `direction` | Required for contract: `long`/`short`/`neutral` |
| `duration` | Backtest window: `7D`, `30D`, `180D` (spot). Only `7D` for contract. |

**Response includes**: `minPx`, `maxPx`, `gridNum`, `runType`, `lever`, `annualizedRate`, `perMinProfitRate`, `perMaxProfitRate`, `minInvestment`, `ccy`

#### Compute Minimum Investment
**`POST /api/v5/tradingBot/grid/min-investment`**

Given your grid config, returns the minimum capital needed.

| Request | Description |
|---|---|
| `instId`, `algoOrdType`, `maxPx`, `minPx`, `gridNum`, `runType` | Grid geometry |
| `direction`, `lever` | Contract only |
| `basePos` | Contract only |

**Response**: `minInvestmentData[].amt`, `minInvestmentData[].ccy`, `singleAmt`

#### RSI Back Testing
**`GET /api/v5/tradingBot/public/rsi-back-testing`** (Spot only)

| Request | Description |
|---|---|
| `instId` | e.g. `BTC-USDT` |
| `timeframe` | `3m`,`5m`,`15m`,`30m`,`1H`,`4H`,`1D` |
| `thold` | RSI threshold (1-100) |
| `timePeriod` | Lookback (default: 14) |
| `triggerCond` | `cross_up`,`cross_down`,`above`,`below`,`cross` |
| `duration` | `1M` (default) |

**Response**: `triggerNum` — how many times the condition was triggered in the period.

#### Max Grid Quantity
**`GET /api/v5/tradingBot/grid/grid-quantity`**

| Request | Description |
|---|---|
| `instId`, `algoOrdType`, `maxPx`, `minPx`, `runType` | Grid geometry |
| `lever` | Required for contract |

**Response**: `maxGridQty` — maximum number of grid levels allowed.

### 1.6 Lifecycle Operations

| Action | Endpoint | Key Params |
|---|---|---|
| Stop | `POST .../grid/stop-order-algo` | `algoId`, `instId`, `algoOrdType`, `stopType` (1=liquidate, 2=keep) |
| Amend basic | `POST .../grid/amend-algo-basic-param` | `algoId`, `tpTriggerPx`, `slTriggerPx`, `tpRatio`, `slRatio` |
| Amend | `POST .../grid/amend-order-algo` | `algoId`, `instId` |
| Close position | `POST .../grid/close-position` | `algoId`, `mktClose` (bool), `sz`, `px` |
| Withdraw income | `POST .../grid/withdraw-income` | `algoId` (spot only) |
| Adjust margin | `POST .../grid/margin-balance` | `algoId`, `type` (add/reduce), `amt`/`percent` |
| Add investment | `POST .../grid/adjust-investment` | `algoId`, `amt` |

### 1.7 Simulating Grid in Backtester

```
For each candle (OHLC):
  1. Check if high >= any pending sell grid level → fill sell
  2. Check if low <= any pending buy grid level → fill buy
  3. Each filled buy → place sell one level above
  4. Each filled sell → place buy one level below
  5. Track: grid_profit (realized spread), float_pnl (unrealized), fees

Grid level calculation:
  Arithmetic: level[i] = minPx + i * (maxPx - minPx) / gridNum
  Geometric:  level[i] = minPx * ((maxPx / minPx) ^ (i / gridNum))

Key metrics to match OKX:
  - singleAmt: quoteSz / gridNum (spot) or sz / gridNum in contracts (contract)
  - Per-grid profit: spread between adjacent levels minus fees
  - Total PnL = sum of completed cycles' spread + unrealized inventory value
```

**Limits**: Max 100 active spot grids + 100 contract grids.

---

## 2. Signal Bot

You are the strategist. OKX is the execution engine. Your code generates signals, OKX manages positions, margin, and order execution under a bot umbrella.

### 2.1 How It Works

1. **Create a Signal** — your strategy identity (`signalChanId`)
2. **Create a Signal Bot** — attaches capital, leverage, instruments, TP/SL rules
3. **Place Sub-Orders** — your code sends buy/sell signals in real-time
4. **OKX tracks everything** — positions, PnL, margin, order history under the bot

### 2.2 Create Signal

**`POST /api/v5/tradingBot/signal/create-signal`** · Rate: 20 req/2s

| Parameter | Type | Required | Description |
|---|---|---|---|
| `signalChanName` | String | Yes | Signal channel name |
| `signalChanDesc` | String | No | Description |

Returns: `signalChanId`, `signalChanToken`

### 2.3 Create Signal Bot

**`POST /api/v5/tradingBot/signal/order-algo`** · Rate: 20 req/2s

| Parameter | Type | Required | Description |
|---|---|---|---|
| `signalChanId` | String | Yes | From create-signal |
| `lever` | String | Yes | Leverage for contract trading |
| `investAmt` | String | Yes | Investment amount |
| `subOrdType` | String | Yes | `1`: limit order, `2`: market order, `9`: TradingView signal |
| `includeAll` | Boolean | No | Include all USDT-margined contracts (default: false) |
| `instIds` | String | No | Specific instruments, comma-separated. Ignored when `includeAll=true` |
| `ratio` | String | No | Price offset ratio for limit orders (% offset from best bid/ask) |

#### Entry Settings (`entrySettingParam`)

| Parameter | Description |
|---|---|
| `allowMultipleEntry` | Allow multiple entries same direction/pair (default: true) |
| `entryType` | `1`: TradingView signal, `2`: Fixed margin, `3`: Contracts, `4`: % of free margin, `5`: % of initial invested margin |
| `amt` | Amount per order (for entryType 2/3) |
| `ratio` | Amount ratio per order (for entryType 4/5) |

#### Exit Settings (`exitSettingParam`)

| Parameter | Description |
|---|---|
| `tpSlType` | `pnl`: TP/SL based on estimated PnL %, `price`: based on price movement |
| `tpPct` | Take-profit percentage |
| `slPct` | Stop-loss percentage |

### 2.4 Place Sub-Order (THE KEY ENDPOINT)

**`POST /api/v5/tradingBot/signal/sub-order`** · Rate: 20 req/2s

This is what your live strategy calls to execute trades:

| Parameter | Type | Required | Description |
|---|---|---|---|
| `instId` | String | Yes | e.g. `ETH-USDT-SWAP` |
| `algoId` | String | Yes | Bot ID from create-signal-bot |
| `side` | String | Yes | `buy` or `sell` |
| `ordType` | String | Yes | `market` or `limit` |
| `sz` | String | Yes | Quantity |
| `px` | String | Conditional | Limit price (only for `limit` orders) |
| `reduceOnly` | Boolean | No | Only reduce position size (default: false) |

### 2.5 Other Signal Bot Operations

| Action | Endpoint | Key Params |
|---|---|---|
| Cancel bot | `POST .../signal/stop-order-algo` | `algoId` |
| Amend TP/SL | `POST .../signal/amendTPSL` | `algoId`, `exitSettingParam.{tpSlType, tpPct, slPct}` |
| Set instruments | `POST .../signal/set-instruments` | `algoId`, `instIds[]`, `includeAll` |
| Adjust margin | `POST .../signal/margin-balance` | `algoId`, `type`, `amt`/`percent` |
| Close position | `POST .../signal/close-position` | `algoId`, `instId` |
| Cancel sub-order | `POST .../signal/cancel-sub-order` | `algoId`, `instId`, `signalOrdId` |

### 2.6 Simulating Signal Bot in Backtester

```
For each candle:
  1. Run your indicator/signal logic (RSI, MACD, ML model, etc.)
  2. If signal == BUY:
     - Record entry price (close or simulated fill with slippage)
     - Track position size, entry time, margin used
  3. If signal == SELL or reduceOnly:
     - Record exit price
     - Calculate PnL = (exit - entry) * size * leverage - fees
  4. Check TP/SL:
     - If tpSlType == "pnl": trigger when unrealized PnL % >= tpPct or <= -slPct
     - If tpSlType == "price": trigger when price moves tpPct% above or slPct% below entry
  5. Track: total PnL, win rate, max drawdown, Sharpe ratio

Deploy to live:
  - Same signal logic runs against real-time candles
  - Calls: ./okx signal place-sub-order --instId ETH-USDT-SWAP --algoId <id> --side buy --ordType market --sz 1
```

---

## 3. Algo Trading (Basic Orders)

Single-shot conditional orders — not persistent bots. They trigger once and execute.

### 3.1 Order Types

**`POST /api/v5/trade/order-algo`** · Rate: 20 req/2s

| `ordType` | Name | Description |
|---|---|---|
| `conditional` | **Stop Order** | One-way TP or SL. Triggers at price, executes market/limit. |
| `oco` | **OCO** | One-cancels-other: TP + SL paired. When one triggers, the other cancels. |
| `trigger` | **Trigger Order** | Execute when price crosses a threshold. |
| `chase` | **Chase Order** | Follows best bid/ask with configurable distance. FUTURES/SWAP only. |
| `move_order_stop` | **Trailing Stop** | Follows price by callback ratio/spread, triggers on reversal. |
| `twap` | **TWAP** | Time-weighted average price execution over intervals. |

### 3.2 Common Parameters

| Parameter | Type | Required | Description |
|---|---|---|---|
| `instId` | String | Yes | Instrument ID |
| `tdMode` | String | Yes | `cross`, `isolated`, `cash`, `spot_isolated` |
| `side` | String | Yes | `buy` or `sell` |
| `ordType` | String | Yes | See order types above |
| `sz` | String | Conditional | Size (either `sz` or `closeFraction`) |
| `closeFraction` | String | Conditional | `1` for full close. Only for `conditional`/`oco` on FUTURES/SWAP. |
| `posSide` | String | Conditional | `long`/`short` (required in long/short mode) |
| `tgtCcy` | String | No | `base_ccy` or `quote_ccy` (SPOT market buy only) |
| `reduceOnly` | Boolean | No | Only reduce position size |
| `tradeQuoteCcy` | String | No | Quote currency for SPOT |

### 3.3 Stop Order / OCO Parameters

| Parameter | Description |
|---|---|
| `tpTriggerPx` | Take-profit trigger price |
| `tpOrdPx` | TP execution price (`-1` = market) |
| `tpTriggerPxType` | `last` (default), `index`, `mark` |
| `tpOrdKind` | `condition` (default) or `limit` |
| `slTriggerPx` | Stop-loss trigger price |
| `slOrdPx` | SL execution price (`-1` = market) |
| `slTriggerPxType` | `last` (default), `index`, `mark` |
| `cxlOnClosePos` | Auto-cancel when position fully closed (default: false) |

### 3.4 Trigger Order Parameters

| Parameter | Description |
|---|---|
| `triggerPx` | Price that activates the order |
| `orderPx` | Execution price (`-1` = market) |
| `triggerPxType` | `last` (default), `index`, `mark` |
| `advanceOrdType` | `fok` or `ioc` (default: standard limit/market) |
| `attachAlgoOrds` | Attach TP/SL after fill (with nested `tpTriggerPx`, `slTriggerPx`, etc.) |

### 3.5 Chase Order Parameters (FUTURES/SWAP only)

| Parameter | Description |
|---|---|
| `chaseType` | `distance` (default) or `ratio` |
| `chaseVal` | Distance from best bid/ask or ratio (e.g. `0.1` = 10%). Default: 0 |
| `maxChaseType` | `distance` or `ratio` — max chase limit |
| `maxChaseVal` | Max chase distance/ratio |

### 3.6 Trailing Stop Parameters

| Parameter | Description |
|---|---|
| `callbackRatio` | Callback trigger ratio (e.g. `0.01` = 1%). Either this or `callbackSpread`. |
| `callbackSpread` | Callback trigger price distance |
| `activePx` | Activation price (tracking starts only after this price is reached) |

### 3.7 TWAP Parameters

| Parameter | Description |
|---|---|
| `pxVar` | Price variance by % (0.0001–0.01). Either this or `pxSpread`. |
| `pxSpread` | Price variance by constant |
| `szLimit` | Average amount per slice |
| `pxLimit` | Price limit (don't execute above/below this) |
| `timeInterval` | Seconds between slices |

### 3.8 Simulating Algo Orders in Backtester

```
Trigger/Stop/OCO:
  For each candle:
    - If high >= tpTriggerPx → TP triggered, fill at tpOrdPx (or market)
    - If low <= slTriggerPx → SL triggered, fill at slOrdPx (or market)
    - For OCO: whichever triggers first cancels the other

Trailing Stop:
  Track peak price since activation:
    - Long: peak = max(peak, high). Trigger when price drops by callbackRatio from peak.
    - Short: trough = min(trough, low). Trigger when price rises by callbackRatio from trough.
    - If activePx set: only start tracking after price crosses activePx.

TWAP:
  For each timeInterval seconds:
    - If current price within pxLimit, execute szLimit at current price ± pxVar
    - Repeat until total sz filled
```

---

## 4. Recurring Buy (DCA)

Automated dollar-cost averaging — buy a fixed amount on a schedule.

### 4.1 Place Recurring Buy Order

**`POST /api/v5/tradingBot/recurring/order-algo`** · Rate: 20 req/2s

| Parameter | Type | Required | Description |
|---|---|---|---|
| `stgyName` | String | Yes | Strategy name (max 40 chars) |
| `recurringList` | Array | Yes | Assets to buy (see below) |
| `period` | String | Yes | `monthly`, `weekly`, `daily`, `hourly` |
| `recurringDay` | String | Conditional | Day of month (1-28) for monthly, day of week (1-7) for weekly |
| `recurringHour` | String | Conditional | Hours between buys: `1`,`4`,`8`,`12` (only for `hourly`) |
| `recurringTime` | String | Yes | Hour of day (0-23). For `hourly`, this is the first buy time. |
| `timeZone` | String | Yes | UTC offset (-12 to 14). e.g. `8` = UTC+8 |
| `amt` | String | Yes | Amount per cycle |
| `investmentCcy` | String | Yes | `USDT` or `USDC` |
| `tdMode` | String | Yes | `cross` or `cash` |
| `algoClOrdId` | String | No | Client-supplied ID |
| `tradeQuoteCcy` | String | No | Quote currency for trading |

#### Recurring List Structure

```json
[
  {"ccy": "BTC", "ratio": "0.5"},
  {"ccy": "ETH", "ratio": "0.3"},
  {"ccy": "SOL", "ratio": "0.2"}
]
```

Ratios must sum to 1.0. Each `ratio` is the proportion of `amt` allocated to that asset.

### 4.2 Lifecycle Operations

| Action | Endpoint | Key Params |
|---|---|---|
| Amend | `POST .../recurring/amend-order-algo` | `algoId`, `stgyName` |
| Stop | `POST .../recurring/stop-order-algo` | `algoId` |
| List active | `GET .../recurring/orders-algo-pending` | `algoOrdType=recurring` |
| History | `GET .../recurring/orders-algo-history` | `algoOrdType=recurring` |
| Sub-orders | `GET .../recurring/sub-orders` | `algoId` |

### 4.3 Simulating DCA in Backtester

```
Given: start_date, period, recurringTime, amt, recurringList

For each scheduled timestamp:
  For each asset in recurringList:
    allocation = amt * ratio
    buy_price = candle_close_at(timestamp, asset)
    units_bought = allocation / buy_price
    total_holdings[asset] += units_bought
    total_invested += allocation

At any point:
  portfolio_value = sum(holdings[asset] * current_price[asset])
  pnl = portfolio_value - total_invested
  pnl_ratio = pnl / total_invested
```

---

## 5. WebSocket Channels (Real-Time Monitoring)

All algo bot channels are on the **Business** WebSocket: `wss://wspap.okx.com:8443/ws/v5/business`

| Channel | Bot Type | Subscribe With |
|---|---|---|
| `grid-orders-spot` | Spot Grid | `instType`, `instId` (opt), `algoId` (opt) |
| `grid-orders-contract` | Contract Grid | `instType`, `instId` (opt), `algoId` (opt) |
| `grid-positions` | Grid Positions | `algoId` |
| `grid-sub-orders` | Grid Sub-Orders | `algoId` |
| `orders-algo` | Algo Orders (basic) | `instType`, `instId` (opt) |
| `algo-advance` | Advance Algo (iceberg, twap, trailing) | `instType`, `instId` (opt) |
| `recurring-buy-orders` | Recurring Buy | `instType` (opt), `algoId` (opt) |

---

## 6. Backtesting → Deployment Mapping

| Backtest Output | Deploy Via | CLI Command |
|---|---|---|
| Grid params (minPx, maxPx, gridNum, runType) | Grid Bot | `./okx grid place --instId X --algoOrdType grid --minPx A --maxPx B --gridNum N --quoteSz S` |
| Signal logic (entry/exit rules) | Signal Bot | `./okx signal create-signal` → `./okx signal create-bot` → `./okx signal place-sub-order` per signal |
| DCA schedule + allocation | Recurring Buy | `./okx recurring place --stgyName X --period daily --amt 100 --investmentCcy USDT --recurringList '[...]'` |
| TP/SL levels for position | Algo Order | `./okx algo place --instId X --ordType conditional --side sell --tpTriggerPx P --slTriggerPx Q` |
| Trailing stop params | Algo Order | `./okx algo place --instId X --ordType move_order_stop --callbackRatio 0.02 --activePx P` |

---

## 7. Rate Limits Summary

| Endpoint Category | Limit |
|---|---|
| Grid place/stop/amend | 20 req / 2s per User ID |
| Signal create/place-sub-order | 20 req / 2s per User ID |
| Algo place/cancel/amend | 20 req / 2s per User ID + Instrument ID |
| Grid AI param / min-investment | 20 req / 2s (public) |
| Grid max quantity | 5 req / 2s (public) |
| RSI backtest | 20 req / 2s (public) |

## 8. Hard Limits

| Resource | Limit |
|---|---|
| Active Spot Grids | 100 |
| Active Contract Grids | 100 |
| TP/SL orders per instrument | 100 |
| Trigger orders per instrument | 500 |
| WebSocket connections per channel type | 30 |
| Grid stop batch size | 10 per request |
| Algo cancel batch size | 10 per request |
