# Strategy Blueprint: Phase 11 - Auto-Adaptive Volatility (AAV)

## 1. Overview
The AAV strategy is designed to harvest "Micro-Elasticity" in high-liquidity crypto assets (e.g., ETH-USDT). Unlike static strategies, AAV dynamically recalibrates its sensitivity based on the **Average True Range (ATR)**, allowing it to survive both high-volatility "Fat Tail" events and low-volatility "Grinds."

## 2. Core Logic (The "Elastic Band" Theory)
The strategy treats price action as a rubber band. When the price "stretches" significantly beyond its recent average movement (ATR) within a single minute, the statistical probability of a mean-reverting "snap back" increases.

### A. Market Regime Detection
- **Indicator:** Rolling 14-period ATR (Average True Range).
- **Function:** Normalizes the definition of a "spike." In a calm market, a 0.2% move is a spike. In a wild market, only a 1.0% move is a spike.

### B. Dynamic Entry Triggers (Bidirectional)
Entries are triggered when a 1-minute candle's return exceeds a multiple of the current ATR:
- **Long Entry:** 1m Return < **-(2.5 * ATR / Price)**
- **Short Entry:** 1m Return > **+(2.5 * ATR / Price)**
- **Confirmation:** Volume must be **> 1.1x** the rolling 20-period Volume SMA.

### C. The "Breakout Shield" (Risk Mitigation)
To avoid "catching a falling knife" during a total market collapse or a parabolic breakout:
- **Rule:** If the current candle size is **> 3.0x the ATR**, it is classified as a **Breakout**, not a stretch.
- **Action:** **DO NOT ENTER.** The rubber band has snapped; joining the trade is too risky.

## 3. Risk & Exit Management
The strategy uses asymmetric, ATR-linked exits to ensure profits are captured quickly while losses are capped.

- **Dynamic Take Profit (TP):** Target a price move of **1.5x ATR** in favor.
- **Dynamic Stop Loss (SL):** Exit if price moves **4.0x ATR** against entry.
- **Time Exit:** If neither TP nor SL is hit within **60 minutes**, close at market price to avoid trend-shift exposure.
- **Leverage:** Optimized for **5x Isolated Leverage**.
- **Fee Target:** **0.14% Maker Fees** (Strictly use Limit/Post-Only orders).

## 4. Mathematical Goal
The objective is to maintain a **Win Rate > 75%**. Because the Stop Loss (4x ATR) is larger than the Take Profit (1.5x ATR), the strategy relies on the high-frequency mean-reversion characteristic of the 1-minute chart to compound small, consistent gains.

## 5. Performance Context
- **Best Performance:** Mean-reverting, range-bound, or "stair-stepping" markets.
- **Weakness:** Clean, low-volume "Marubozu" trends where price moves steadily in one direction without any 1-minute over-extensions.

---
**Status:** Validated in Phase 10 & 11 Simulations.
**Regime:** ETH-USDT 2025-2026.
