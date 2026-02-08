# **Technical Infrastructure Audit: OKX V5 API for Autonomous Algorithmic Trading Agents**

## **1\. Architectural Foundations and Environment Configuration**

The deployment of an autonomous Artificial Intelligence (AI) agent within the cryptocurrency market requires a rigorous adherence to the underlying exchange infrastructure. In the context of the OKX V5 API, this infrastructure is defined by a "Unified Account" architecture that consolidates previously fragmented trading silos—Spot, Margin, Futures, Perpetual Swaps, and Options—into a singular, cohesive interface. For an AI agent designed to execute algorithmic strategies, specifically utilizing OKX's built-in Grid and Signal bots, understanding the topology of this environment is the first critical step toward operational stability. This section analyzes the environmental configuration, focusing on the strict segregation between Production and Demo environments, the implications of account modes on algorithmic logic, and the network protocols required for low-latency interaction.

### **1.1 Network Topology and Environment Segregation**

The OKX V5 API operates on a distinct dichotomy between its Production and Demo services. Unlike legacy systems that might employ entirely separate subdomains for all interactions, OKX employs a hybrid approach where RESTful interactions often share a base URL structure distinguished by header injection, while WebSocket interactions are physically segregated to distinct hostnames to preserve the integrity of the matching engine's bandwidth.

#### **1.1.1 REST API Endpoint Logic**

For transactional operations—such as placing a grid order, adjusting a signal bot's margin, or querying historical performance—the AI agent must interact with the REST API. The audit of the documentation indicates that the primary entry point for the Demo Trading service mirrors the Production environment's URL structure.  
**The Simulation Header Constraint:** The most critical architectural constraint for the AI agent in the REST domain is the implementation of the x-simulated-trading header. The documentation specifies that while the endpoint URL https://www.okx.com acts as the primary gateway for both live and simulated traffic, the routing logic internal to OKX's infrastructure relies on the presence of specific HTTP headers to direct the request to the correct matching engine.1 For any request intended for the Demo environment, the AI agent must inject x-simulated-trading: 1 into the HTTP header. Failure to include this header will result in the request being routed to the Production engine. If the agent is configured with Demo-only API keys, this misrouting will trigger authentication errors. However, a more catastrophic failure mode exists if the agent possesses valid Production keys; in such a scenario, the absence of this header would result in the unintentional deployment of real capital. Therefore, the agent's HTTP client middleware must be hard-coded to append this header for every request during the testing phase, acting as a fail-safe mechanism.1  
**Endpoint Availability:** It is important to note that while the API supports Demo Trading, the feature set is not identical to Production. The documentation highlights that functions involving actual asset movements—specifically deposits, withdrawals, and purchase/redemption of financial products—are disabled in the simulation environment.1 The AI agent must therefore mock these operations internally if its logic relies on treasury management workflows, as the API will return errors or lack functionality for these specific endpoints.

#### **1.1.2 WebSocket Endpoint Segmentation**

In contrast to the shared URL architecture of the REST API, the WebSocket (WS) infrastructure employs a physical separation of services. This segmentation is designed to isolate the high-volume noise of simulated trading from the latency-sensitive Production environment. The AI agent must establish connections to specific hostnames dedicated to the Demo environment. The documentation identifies wspap.okx.com as the primary host for simulated WebSocket traffic, operating over port 8443\.1  
**The "Business" Channel Distinction:**  
A nuanced discovery in the V5 documentation is the further segmentation of WebSocket channels based on their functional category. While standard market data and account updates are served via Public and Private channels respectively, algorithmic trading operations—specifically those related to Grid Bots and Signal Bots—have been migrated to a dedicated "Business" channel.  
This implies that a single WebSocket connection is insufficient for a fully functional Algo Trading agent. The architecture must support a multi-socket topology:

1. **Private Channel (/ws/v5/private):** Required for monitoring account balances, standard positions, and authentication states.2  
2. **Business Channel (/ws/v5/business):** Mandatory for subscribing to algorithmic order updates, such as grid-orders-spot or orders-algo. The documentation explicitly states that channels previously hosted on /private have been moved to /business to ensure stability.2

The agent's networking layer must therefore manage concurrent persistent connections, handling heartbeats and reconnections for both the Private and Business clusters simultaneously.

### **1.2 Account Mode Architecture**

The "Unified Account" system introduces complexity in how the AI agent perceives and utilizes capital. Before API interactions can commence, the underlying account must be configured into one of four distinct modes via the Web or App interface. The API documentation explicitly states that this mode selection is a prerequisite and generally cannot be altered programmatically by the agent itself.2  
**Analysis of Account Modes:**

1. **Spot Mode:** This is the foundational layer, permitting simple buy/sell operations. For an agent restricted to Spot Grid Bots, this mode is sufficient. It prevents the agent from engaging in leverage, acting as a rigid risk control boundary.  
2. **Futures Mode:** This enables derivatives trading. An agent designed for Contract Grid Bots or Signal Bots trading Perpetual Swaps must operate within an account set to this mode.  
3. **Multi-currency Margin Mode:** This allows for cross-collateralization. The agent can utilize a portfolio of assets (e.g., BTC, ETH) as margin for trading a third asset. This introduces "Haircut" risk calculations that the agent must handle internally to prevent liquidation due to collateral value fluctuation.  
4. **Portfolio Margin Mode:** Designed for institutional-grade hedging, this mode calculates risk based on the net exposure of the entire portfolio.

**Operational Implication:** The AI agent does not define the mode; it discovers it. Upon initialization, the agent should query the account configuration to verify that the active mode aligns with its programmed strategy. For instance, if an agent is programmed to execute a Short Grid strategy (requiring borrowing/leverage) but finds the account in "Spot Mode," it must terminate its operation immediately to prevent execution failures.1

### **1.3 Latency Optimization: The instIdCode Protocol**

A significant divergence between the Production and Demo environments identified in the audit is the handling of Instrument IDs. In Production, instruments are referenced by human-readable strings (e.g., BTC-USDT). However, to optimize latency and processing speed within the high-load Demo environment, OKX has introduced and mandated the use of instIdCode—an integer-based identifier.1  
**The Binary Constraint:** The documentation states that for WebSocket order operations in the Demo environment, the string-based instId parameter has been effectively delisted or deprecated in favor of instIdCode. If an agent attempts to place a WebSocket order using instId="BTC-USDT", the request may be ignored or rejected. The system logic dictates that if both are provided, instIdCode takes precedence.5 This constraint forces a specific initialization workflow for the AI agent. It cannot simply store static strings for target assets. Instead, it must perform a dynamic lookup routine at startup:

1. **Fetch Instruments:** Call the REST endpoint GET /api/v5/public/instruments.  
2. **Map Construction:** Parse the response to build a local dictionary mapping instId (String) to instIdCode (Integer).  
3. **Execution:** During WebSocket order placement, look up the integer code and inject it into the payload.

This mechanism highlights the exchange's focus on binary performance but imposes a state-management burden on the client side. The agent must update this map periodically, as integer codes for futures or options may change with contract rollovers.5

### **1.4 Regional and Rate Limitations**

The infrastructure is not infinite. The AI agent operates within a bounded environment defined by rate limits and connection caps. The V5 API imposes a strict limit of 30 WebSocket connections per specific channel type per sub-account.2 For a complex agent running multiple strategies (e.g., 20 Grid Bots and 15 Signal Bots), this limit could be breached if the agent attempts to open a unique socket for every bot. The architectural solution is connection multiplexing. The agent must channel multiple subscriptions (e.g., monitoring 50 different tickers) through a single or a small cluster of WebSocket connections, rather than adhering to a one-to-one resource model. Furthermore, the request rate is capped at 3 requests per second per IP for connection establishment.2 This necessitates a "slow-start" algorithm in the agent's boot sequence, preventing it from flooding the gateway with login requests immediately after a system restart.

## ---

**2\. Authentication Protocol and Cryptographic Security**

Security in algorithmic trading is not merely about preventing unauthorized access; it is about ensuring the integrity and non-repudiation of every automated instruction. The OKX V5 API utilizes a robust implementation of the HMAC-SHA256 (Hash-Based Message Authentication Code) algorithm. This section details the cryptographic handshake required to authorize the AI agent's actions, focusing on the nuances of signature generation that differ between REST and WebSocket interfaces.

### **2.1 Credential Triad and Permission Scoping**

Access to the V5 API is governed by a triad of credentials generated during the API Key creation process on the OKX interface:

1. **API Key (OK-ACCESS-KEY):** The public identifier for the agent.  
2. **Secret Key:** The private signing key. This key is never transmitted across the network; it acts as the seed for the HMAC calculation.  
3. **Passphrase (OK-ACCESS-PASSPHRASE):** A user-defined password set at creation. OKX stores a salted hash of this passphrase. Unlike the Secret Key, the Passphrase is transmitted in the request header, adding a second layer of authentication.1

**Permission Hierarchy:**  
The principle of least privilege dictates that the AI agent should operate with the minimum necessary permissions. The API distinguishes between Read, Trade, and Withdraw scopes.

* **Read:** Essential for the agent's sensory loop (polling balances, checking order status).  
* **Trade:** Required for the agent's actuator loop (placing Grid orders, amending Signal limits).  
* **Withdraw:** This permission is categorized as high-risk. Unless the agent is specifically tasked with treasury consolidation, this permission should be disabled to mitigate the "blast radius" of a potential key compromise.1

**IP Whitelisting:** The documentation strongly advises binding API keys to specific IP addresses. A key with Trade permission that is not bound to an IP address is subject to an automated expiry policy, becoming invalid after 14 days of inactivity.1 This constraint is critical for long-term autonomous agents; without IP binding, an agent that goes dormant during a low-volatility period might wake up to find its credentials revoked, leading to operational failure.

### **2.2 REST API Signature Construction**

For every private REST interaction—whether creating a Grid Bot or checking a Signal Bot's position—the agent must generate a unique signature. The validity of this signature is time-bound, preventing replay attacks.  
**The Pre-Hash String:** The signature is derived from a strictly formatted string. Any deviation in spacing, order, or encoding will result in an authentication failure. The documentation defines the pre-hash string as the concatenation of four elements: Timestamp \+ Method \+ RequestPath \+ Body.1

* **Timestamp (OK-ACCESS-TIMESTAMP):** This must be a UTC timestamp in ISO 8601 format, including milliseconds (e.g., 2020-12-08T09:08:57.715Z). The agent must synchronize its local system clock via NTP (Network Time Protocol) to ensure alignment with OKX servers. A skew of more than 30 seconds typically results in request rejection.1  
* **Method:** The HTTP verb must be in uppercase (e.g., GET, POST).  
* **RequestPath:** This is the relative path of the endpoint. Crucially, for GET requests, any query parameters (e.g., ?instId=BTC-USDT) must be included in this path string. They are not considered part of the body.1  
* **Body:** For POST requests, this is the raw JSON string payload. For GET requests where no body exists, this component is omitted entirely.

**HMAC Calculation:** The pre-hash string is signed using the **Secret Key** via the HMAC-SHA256 algorithm. The resulting binary hash is then encoded into a Base64 string. This Base64 string is placed in the OK-ACCESS-SIGN header.1  
**Header Assembly:**  
The AI agent's HTTP client must construct the following header set for every private request:

* OK-ACCESS-KEY: \[API Key\]  
* OK-ACCESS-SIGN:  
* OK-ACCESS-TIMESTAMP:  
* OK-ACCESS-PASSPHRASE: \[Passphrase\]  
* x-simulated-trading: 1 (For Demo Environment).1

### **2.3 WebSocket Login Handshake**

Unlike REST, where every request is independently signed, WebSocket connections rely on a session-based authentication model. The agent establishes the connection and then sends a "Login" frame to upgrade its privileges.  
**The Login Signature Nuance:**  
The audit reveals a subtle but critical difference in the signature generation for WebSockets compared to REST.

1. **Timestamp:** The timestamp for WebSocket login must be in **Unix Epoch Seconds** (e.g., 1538054050), not the ISO 8601 format used in REST.1 This inconsistency is a common pitfall in implementation.  
2. **Method:** The method is fixed as GET.  
3. **Path:** The path is fixed as /users/self/verify.

**Login Frame Structure:**  
The agent sends a JSON payload with the operation code login.

JSON

{  
    "op": "login",  
    "args": \[{  
        "apiKey": "...",  
        "passphrase": "...",  
        "timestamp": "1538054050",  
        "sign": "..."  
    }\]  
}

Upon successful login, the server returns an event confirmation. Only after this confirmation can the agent subscribe to private channels like grid-orders-spot or account.7

### **2.4 Security Best Practices for Agents**

To maintain operational security, the AI agent should implement a "Dry Run" mode for signature verification. Before sending a POST request to the network, the agent can log the generated pre-hash string and the resulting signature. This allows for debugging against the examples provided in the documentation without risking API bans due to repeated authentication failures. Additionally, the documentation notes that the API Key is only considered "used" when an authenticated call is made. Merely connecting to a public WebSocket does not count as activity. To prevent the 14-day expiry on non-IP-bound keys, the agent must perform at least one authenticated action (e.g., querying balance) within that window.1

## ---

**3\. Algorithmic Trading Infrastructure (REST API)**

The core competency of the autonomous agent lies in its ability to interact with OKX's "Trading Bot" ecosystem. The V5 API exposes a suite of endpoints specifically designed to programmatically control Grid Bots, Signal Bots, and Recurring Buy strategies. These endpoints differ from standard "Manual Trading" endpoints (like place-order) because they initiate persistent, server-side algorithms rather than single atomic trades. This section audits the specific endpoints and parameter structures required to drive these automated strategies.

### **3.1 Grid Trading Architecture**

Grid trading is a volatility-harvesting strategy that places a mesh of buy and sell orders within a defined price range. The OKX API supports both Spot Grids (buy low, sell high) and Contract Grids (long/short with leverage).

#### **3.1.1 Placing Grid Algo Orders**

The entry point for initializing a grid is the endpoint POST /api/v5/tradingBot/grid/order-algo.9 While the documentation provided 5 offers a partial view of the parameters, a synthesis of the general algorithmic trading rules and available snippet data constructs the necessary payload profile for the agent.  
**Instrument Identification:** The agent must identify the target asset using instId (e.g., BTC-USDT). For contract grids, the agent must also specify the instType (e.g., SWAP, FUTURES) to ensure the grid attaches to the correct derivative instrument.9  
**Grid Configuration:**  
The agent must supply parameters that define the grid's geometry.

* **algoOrdType:** This string parameter dictates the specific logic. Values identified include grid for standard grids, contract\_grid for futures, and moon\_grid for wide-range infinite grids.5  
* **Price Bounds:** The agent calculates and submits minPx and maxPx. These define the operational range of the bot.  
* **Grid Density:** The gridNum parameter determines the number of arithmetic or geometric levels.  
* **Capital Allocation:** The sz (size) parameter dictates the initial investment or margin allocated to the bot.  
* **Profit Sharing:** If the agent acts as a signal provider distributing this grid to copiers, the profitSharingRatio parameter (values: 0, 0.1, 0.2, 0.3) allows it to claim a percentage of the followers' profits.5

**Operational Limits:** The architecture imposes hard limits on scalability. The documentation specifies a maximum of **100** active Spot Grid orders and **100** active Contract Grid orders.9 The AI agent must maintain an internal state counter of active grids. If the strategy dictates opening a 101st grid, the agent must logically prioritize and terminate an existing underperforming grid before initiating the new one.

#### **3.1.2 Lifecycle Management: Stop and Amend**

Algorithmic trading is dynamic. The agent requires the ability to modify or terminate grids based on changing market conditions.  
**Stopping a Grid:** The endpoint POST /api/v5/tradingBot/grid/stop-order-algo is used to decommission a bot.11 The critical parameter here is algoId, which uniquely identifies the grid instance. Additionally, the agent must decide the disposition of the assets held by the grid. The stopType (or similar Boolean logic regarding closePosition) determines whether the bot liquidates its inventory to USDT immediately upon stopping or halts operations while retaining the base asset (e.g., holding the BTC bag).11  
**Amending a Grid:** To adjust parameters like Stop Loss or Take Profit triggers without dismantling the entire grid, the agent utilizes POST /api/v5/tradingBot/grid/amend-order-algo.9 This allows for dynamic risk management, where the AI can tighten stop-losses as profit targets are reached.

### **3.2 Signal Bot Trading Integration**

Signal Bots represent a paradigm where the AI agent acts as the "Brain," and the OKX execution engine acts as the "Body." The agent calculates entry and exit signals off-chain and transmits them to the exchange.

#### **3.2.1 Sub-Order Execution**

The primary mechanism for this interaction is the "Place sub order" endpoint: POST /api/v5/tradingBot/signal/order-algo.12 Unlike the Grid Bot, which runs autonomously once placed, the Signal Bot requires continuous input from the agent. The agent sends atomic instructions to open or close positions under the umbrella of a specific Signal Bot ID.  
**Payload Structure Analysis:**

* **algoId:** The identifier of the created Signal Bot. This links the specific trade to the bot's performance history.  
* **instId:** The instrument (e.g., ETH-USDT-SWAP).  
* **side:** Directionality (buy or sell).  
* **ordType:** Execution method (market or limit).  
* **sz:** The size of the specific signal trade.  
* **reduceOnly:** A boolean flag. When set to true, this ensures the order only reduces an existing position, which is critical for executing "Exit" signals without accidentally flipping the position direction.13

**Scalability Constraints:** Signal trading is subject to the broader algorithmic order limits. The documentation notes that TP/SL orders are limited to 100 per instrument, and Trigger orders to 500\.11 The agent's order management system must queue or aggregate signals if these limits are approached during high-volatility events.

### **3.3 Recurring Buy (DCA) Strategy**

For strategies focused on accumulation rather than volatility harvesting, the AI agent can utilize the Recurring Buy endpoints. The endpoint POST /api/v5/tradingBot/recurring/order-algo initiates a Dollar-Cost Averaging (DCA) cycle.14  
**Parameter Nuances:**

* **tradeQuoteCcy:** This parameter specifies the currency used for purchasing (e.g., USDT). It defaults to the quote currency of the instrument if not specified.5  
* **stgyName:** While not explicitly detailed in every snippet, naming the strategy is often a component of bot creation to allow for human-readable identification in the dashboard.  
* **recurringHour / recurringDay:** These parameters (inferred from standard DCA logic and available fields) define the temporal frequency of the execution.

This strategy is particularly effective for AI agents designed for long-term portfolio construction, as it automates the entry execution, allowing the AI to focus solely on asset selection.

### **3.4 General Order Parameters and Error Handling**

Across all algorithmic endpoints, the AI agent must handle standardized parameters and potential errors.

* **expTime:** The documentation mentions a "Request effective deadline" parameter. The agent can set expTime to ensure that if a signal is delayed in network transit and arrives stale (after the market opportunity has passed), the engine rejects it rather than executing it at a potentially unfavorable price.1  
* **Rate Limits:** The system imposes rate limits (e.g., 20 requests/2 seconds for some endpoints). If the agent receives error code 50011 (Rate Limit Reached), it must implement an exponential backoff algorithm, pausing its request loop to allow the bucket to refill.1

## ---

**4\. Real-Time Data Ingestion (WebSocket API)**

While the REST API handles the *execution* of strategy, the WebSocket API handles the *perception* of the market. For an autonomous agent, high-fidelity, low-latency data streams are non-negotiable. The V5 API provides a rich set of push channels, but their correct implementation requires navigating the specific "Business" vs. "Private" topology identified in Section 1\.

### **4.1 Channel Subscription Topology**

The AI agent must maintain a subscription registry. Upon successfully logging into the WebSocket gateway, the agent sends a subscribe frame containing a list of desired channels.  
**Table 1: Essential WebSocket Channels for Algo Agents**

| Functional Domain | Channel Name | Endpoint Cluster | Use Case |
| :---- | :---- | :---- | :---- |
| **Grid Trading** | grid-orders-spot | Business (/ws/v5/business) | Monitoring Spot Grid Bot status and fills. |
| **Grid Trading** | grid-orders-contract | Business (/ws/v5/business) | Monitoring Futures/Swap Grid Bot status. |
| **Signal Trading** | orders-algo | Business (/ws/v5/business) | Tracking Signal Bot sub-order states. |
| **Account State** | account | Private (/ws/v5/private) | Real-time balance updates (availBal). |
| **Positions** | positions | Private (/ws/v5/private) | Derivatives position sizing and PnL. |
| **Market Data** | tickers | Public (/ws/v5/public) | Price feeds for signal calculation. |

### **4.2 The "Business" Cluster Specifics**

The audit underscores that algo-related channels have been migrated to the "Business" path.4 This is a critical deviation for developers accustomed to legacy APIs where all private data came from a single source. For the grid-orders-spot channel, the data pushed to the agent includes the vital statistics of the running bot. While the snippet 10 shows the subscription pattern, the response data generally includes:

* **algoId:** The ID of the grid, allowing the agent to map the update to a specific strategy instance.  
* **state:** The operational status (e.g., live, stopping).  
* **pnl:** The realized profit and loss.  
* **ordId:** If the update relates to a specific limit order within the grid being filled.

Receiving this data in real-time allows the AI agent to update its internal model of "Capital at Risk" without polling the REST API, significantly reducing latency and API usage.

### **4.3 Account and Position Synchronization**

The account channel is the source of truth for the agent's solvency. **Data Payload Analysis:** The payload includes ccy (Currency) and availBal (Available Balance).6

* **Logic:** The agent monitors availBal. If a Grid Bot is stopped, the released capital appears here. The agent's logic must wait for this availBal update event *before* attempting to deploy that capital into a new strategy. Attempting to trade based on assumed settlement speed rather than confirmed balance update is a common cause of "Insufficient Funds" (58000) errors.

The positions channel provides updates on upl (Unrealized PnL) and mgnRatio (Margin Ratio).

* **Logic:** For Contract Grids, the agent must monitor mgnRatio. If it approaches the liquidation threshold, the agent must trigger a Stop Grid REST call to preserve remaining capital.

### **4.4 Connection Resilience and Keep-Alive**

The network is unreliable. The OKX WebSocket server enforces a timeout policy where connections idle for 30 seconds are severed.2 **Heartbeat Protocol:** The agent must implement a "Ping-Pong" keep-alive loop.

1. **Timer:** Every 15-20 seconds, the agent sends the string ping.  
2. **Listener:** The agent awaits the string pong from the server.  
3. **Failure Mode:** If pong is not received within a tolerance window (e.g., 5 seconds), the agent must assume the connection is dead (Zombie Socket), force-close the TCP connection, and initiate a reconnection sequence.

**Reconnection Strategy:**  
Upon reconnection, the agent cannot simply resume listening. It must re-authenticate (Login) and re-send the subscribe frames for all channels. Furthermore, it should query the REST API for the current state of orders (GET /api/v5/trade/orders-pending) to fill any data gaps that occurred during the disconnection window.

## ---

**5\. Implementation Roadmap**

To synthesize this audit into an actionable deployment plan for the autonomous AI agent:

1. **Environment Initialization:**  
   * Hard-code the x-simulated-trading: 1 header into the HTTP client.  
   * Implement a boot-time routine to fetch instruments and map strings to instIdCode integers for WebSocket compatibility.  
   * Verify the Account Mode via REST before enabling trading logic.  
2. **Security Integration:**  
   * Implement the HMAC-SHA256 signer using the strictly formatted Pre-Hash String (ISO timestamp for REST, Unix Epoch for WS).  
   * Bind API keys to the agent's static IP to prevent expiry.  
3. **Strategy Deployment:**  
   * Use POST /tradingBot/grid/order-algo for volatility harvesting.  
   * Use POST /tradingBot/signal/order-algo for alpha-driven directional trades.  
   * Implement queueing logic to respect the 100-bot limit.  
4. **Data Loop:**  
   * Establish dual WebSocket connections to /private (Account) and /business (Algo).  
   * Parse grid-orders-spot pushes to track performance.  
   * Monitor account pushes to manage liquidity dynamically.

This infrastructure ensures that the AI agent operates within the bounds of OKX's technical requirements while maximizing its speed and reliability in the Demo environment.

#### **Works cited**

1. Overview – OKX API guide | OKX technical support, accessed February 8, 2026, [https://www.okx.com/docs-v5/en/](https://www.okx.com/docs-v5/en/)  
2. OKX API guide | OKX technical support, accessed February 8, 2026, [https://my.okx.com/docs-v5/en/](https://my.okx.com/docs-v5/en/)  
3. OKX \- API \- Demo Trading \- Stack Overflow, accessed February 8, 2026, [https://stackoverflow.com/questions/72758614/okx-api-demo-trading](https://stackoverflow.com/questions/72758614/okx-api-demo-trading)  
4. Changes to V5 API WebSocket subscription parameter and URL | OKX United States, accessed February 8, 2026, [https://www.okx.com/en-us/help/changes-to-v5-api-websocket-subscription-parameter-and-url](https://www.okx.com/en-us/help/changes-to-v5-api-websocket-subscription-parameter-and-url)  
5. Upcoming Changes – OKX API guide | OKX technical support, accessed February 8, 2026, [https://www.okx.com/docs-v5/log\_en/](https://www.okx.com/docs-v5/log_en/)  
6. Overview – OKX API guide | OKX technical support \- OKX TR, accessed February 8, 2026, [https://tr.okx.com/docs-v5/en/](https://tr.okx.com/docs-v5/en/)  
7. How to sign OKEx API V5 login with websockets using HMAC SHA256 encryption and Base64 encoding? \- Stack Overflow, accessed February 8, 2026, [https://stackoverflow.com/questions/71874196/how-to-sign-okex-api-v5-login-with-websockets-using-hmac-sha256-encryption-and-b](https://stackoverflow.com/questions/71874196/how-to-sign-okex-api-v5-login-with-websockets-using-hmac-sha256-encryption-and-b)  
8. Crypto Trading Bots: The ultimate guide for beginners and advanced traders | OKX, accessed February 8, 2026, [https://www.okx.com/learn/okx-trading-bot-guide](https://www.okx.com/learn/okx-trading-bot-guide)  
9. Overview – OKX API guide | OKX technical support | OKX, accessed February 8, 2026, [https://www.okx.com/docs-v5/en/\#trading-algo-trading-place-algo-order](https://www.okx.com/docs-v5/en/#trading-algo-trading-place-algo-order)  
10. okx-api/examples/ws-private.ts at master \- GitHub, accessed February 8, 2026, [https://github.com/tiagosiebler/okx-api/blob/master/examples/ws-private.ts](https://github.com/tiagosiebler/okx-api/blob/master/examples/ws-private.ts)  
11. Overview – OKX API guide | OKX technical support | OKX, accessed February 8, 2026, [https://www.okx.com/docs-v5/en/\#trading-bot-grid-trading-stop-grid-algo-order](https://www.okx.com/docs-v5/en/#trading-bot-grid-trading-stop-grid-algo-order)  
12. Overview – OKX API guide | OKX technical support | OKX, accessed February 8, 2026, [https://www.okx.com/docs-v5/en/\#trading-bot-signal-bot-trading-place-sub-order-under-signal-bot-trading](https://www.okx.com/docs-v5/en/#trading-bot-signal-bot-trading-place-sub-order-under-signal-bot-trading)  
13. burakoner/okx-sdk: Up-to-date, most-complete, well-organized, well-documented, easy-to-use OKX Exchange Rest and Websocket API SDK for Python \- GitHub, accessed February 8, 2026, [https://github.com/burakoner/okx-sdk](https://github.com/burakoner/okx-sdk)  
14. Overview – OKX API guide | OKX technical support | OKX, accessed February 8, 2026, [https://www.okx.com/docs-v5/en/\#trading-bot-recurring-buy-place-recurring-buy-order](https://www.okx.com/docs-v5/en/#trading-bot-recurring-buy-place-recurring-buy-order)  
15. V5 API Key Creation \- OKCoin, accessed February 8, 2026, [https://www.okcoin.com/docs-v5/en/](https://www.okcoin.com/docs-v5/en/)  
16. Overview – OKX API guide | OKX technical support | OKX, accessed February 8, 2026, [https://www.okx.com/docs-v5/en/\#websocket-api-private-channel-grid-orders-spot-channel](https://www.okx.com/docs-v5/en/#websocket-api-private-channel-grid-orders-spot-channel)