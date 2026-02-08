import json
from ..rest_client import OKXRestClient


def register(subparsers):
    sp = subparsers.add_parser('grid', help='Grid trading operations')
    sub = sp.add_subparsers(dest='grid_command', required=True)

    # Place grid
    p = sub.add_parser('place', help='Place grid algo order')
    p.add_argument('--instId', required=True, help='Instrument ID')
    p.add_argument('--algoOrdType', required=True, choices=['grid', 'contract_grid'],
                   help='Grid type')
    p.add_argument('--maxPx', required=True, help='Upper price bound')
    p.add_argument('--minPx', required=True, help='Lower price bound')
    p.add_argument('--gridNum', required=True, help='Number of grid levels')
    p.add_argument('--runType', default='1', choices=['1', '2'],
                   help='1=arithmetic, 2=geometric')
    p.add_argument('--quoteSz', help='Quote currency investment (spot grids)')
    p.add_argument('--baseSz', help='Base currency investment (spot grids)')
    p.add_argument('--sz', help='Size (contract grids)')
    p.add_argument('--direction', choices=['long', 'short', 'neutral'],
                   help='Direction (contract grids)')
    p.add_argument('--lever', help='Leverage (contract grids)')
    p.add_argument('--tpTriggerPx', help='Take-profit trigger price')
    p.add_argument('--slTriggerPx', help='Stop-loss trigger price')
    p.add_argument('--tpRatio', help='Take-profit ratio')
    p.add_argument('--slRatio', help='Stop-loss ratio')
    p.add_argument('--profitSharingRatio', help='Profit sharing ratio (0, 0.1, 0.2, 0.3)')
    p.add_argument('--json', dest='json_body', help='Raw JSON body (overrides flags)')

    # Amend basic param
    p = sub.add_parser('amend-basic', help='Amend grid algo order basic param')
    p.add_argument('--algoId', required=True, help='Algo order ID')
    p.add_argument('--json', dest='json_body', help='Raw JSON body')

    # Amend grid
    p = sub.add_parser('amend', help='Amend grid algo order')
    p.add_argument('--algoId', required=True, help='Algo order ID')
    p.add_argument('--instId', help='Instrument ID')
    p.add_argument('--tpTriggerPx', help='Take-profit trigger price')
    p.add_argument('--slTriggerPx', help='Stop-loss trigger price')
    p.add_argument('--tpRatio', help='Take-profit ratio')
    p.add_argument('--slRatio', help='Stop-loss ratio')
    p.add_argument('--json', dest='json_body', help='Raw JSON body')

    # Stop grid
    p = sub.add_parser('stop', help='Stop grid algo order')
    p.add_argument('--algoId', required=True, help='Algo order ID')
    p.add_argument('--instId', required=True, help='Instrument ID')
    p.add_argument('--algoOrdType', required=True, choices=['grid', 'contract_grid'])
    p.add_argument('--stopType', required=True, choices=['1', '2'],
                   help='1=keep positions, 2=close positions')
    p.add_argument('--json', dest='json_body', help='Raw JSON body')

    # Close position (contract grid)
    p = sub.add_parser('close-position', help='Close position for contract grid')
    p.add_argument('--algoId', required=True, help='Algo order ID')
    p.add_argument('--mktClose', default='true', choices=['true', 'false'],
                   help='Market close')
    p.add_argument('--json', dest='json_body', help='Raw JSON body')

    # Cancel close position order
    p = sub.add_parser('cancel-close', help='Cancel close position order for contract grid')
    p.add_argument('--algoId', required=True, help='Algo order ID')
    p.add_argument('--ordId', required=True, help='Order ID')
    p.add_argument('--json', dest='json_body', help='Raw JSON body')

    # Instant trigger
    p = sub.add_parser('instant-trigger', help='Instant trigger grid algo order')
    p.add_argument('--algoId', required=True, help='Algo order ID')
    p.add_argument('--json', dest='json_body', help='Raw JSON body')

    # List active grids
    p = sub.add_parser('list', help='List active grid algo orders')
    p.add_argument('--algoOrdType', required=True, choices=['grid', 'contract_grid'])
    p.add_argument('--algoId', help='Filter by algo ID')
    p.add_argument('--instId', help='Filter by instrument ID')
    p.add_argument('--after', help='Pagination cursor')
    p.add_argument('--before', help='Pagination cursor')
    p.add_argument('--limit', help='Results limit')

    # History
    p = sub.add_parser('history', help='Grid algo order history')
    p.add_argument('--algoOrdType', required=True, choices=['grid', 'contract_grid'])
    p.add_argument('--algoId', help='Filter by algo ID')
    p.add_argument('--instId', help='Filter by instrument ID')
    p.add_argument('--after', help='Pagination cursor')
    p.add_argument('--before', help='Pagination cursor')
    p.add_argument('--limit', help='Results limit')

    # Details
    p = sub.add_parser('details', help='Grid algo order details')
    p.add_argument('--algoOrdType', required=True, choices=['grid', 'contract_grid'])
    p.add_argument('--algoId', required=True, help='Algo order ID')

    # Sub orders
    p = sub.add_parser('sub-orders', help='Grid algo sub orders')
    p.add_argument('--algoOrdType', required=True, choices=['grid', 'contract_grid'])
    p.add_argument('--algoId', required=True, help='Algo order ID')
    p.add_argument('--type', choices=['live', 'filled'], help='Sub order type filter')
    p.add_argument('--after', help='Pagination cursor')
    p.add_argument('--before', help='Pagination cursor')
    p.add_argument('--limit', help='Results limit')

    # Positions
    p = sub.add_parser('positions', help='Grid algo order positions')
    p.add_argument('--algoOrdType', required=True, choices=['grid', 'contract_grid'])
    p.add_argument('--algoId', required=True, help='Algo order ID')

    # Withdraw income
    p = sub.add_parser('withdraw-income', help='Spot grid withdraw income')
    p.add_argument('--algoId', required=True, help='Algo order ID')
    p.add_argument('--json', dest='json_body', help='Raw JSON body')

    # Compute margin balance
    p = sub.add_parser('compute-margin', help='Compute margin balance')
    p.add_argument('--algoId', required=True, help='Algo order ID')
    p.add_argument('--type', required=True, choices=['add', 'reduce'], help='Add or reduce')
    p.add_argument('--amt', help='Amount')
    p.add_argument('--json', dest='json_body', help='Raw JSON body')

    # Adjust margin balance
    p = sub.add_parser('margin-balance', help='Adjust margin balance')
    p.add_argument('--algoId', required=True, help='Algo order ID')
    p.add_argument('--type', required=True, choices=['add', 'reduce'], help='Add or reduce')
    p.add_argument('--amt', required=True, help='Amount')
    p.add_argument('--json', dest='json_body', help='Raw JSON body')

    # Add investment
    p = sub.add_parser('adjust-investment', help='Add investment')
    p.add_argument('--algoId', required=True, help='Algo order ID')
    p.add_argument('--amt', required=True, help='Amount')
    p.add_argument('--json', dest='json_body', help='Raw JSON body')

    # AI param (public)
    p = sub.add_parser('ai-param', help='Grid AI parameter (public)')
    p.add_argument('--algoOrdType', required=True, choices=['grid', 'contract_grid'])
    p.add_argument('--instId', required=True, help='Instrument ID')
    p.add_argument('--direction', choices=['long', 'short', 'neutral'], help='Direction')
    p.add_argument('--duration', help='Backtest duration')

    # Min investment (public)
    p = sub.add_parser('min-investment', help='Compute min investment (public)')
    p.add_argument('--instId', required=True, help='Instrument ID')
    p.add_argument('--algoOrdType', required=True, choices=['grid', 'contract_grid'])
    p.add_argument('--maxPx', required=True, help='Upper price')
    p.add_argument('--minPx', required=True, help='Lower price')
    p.add_argument('--gridNum', required=True, help='Grid levels')
    p.add_argument('--runType', required=True, choices=['1', '2'], help='1=arith, 2=geo')
    p.add_argument('--direction', choices=['long', 'short', 'neutral'])
    p.add_argument('--lever', help='Leverage')
    p.add_argument('--json', dest='json_body', help='Raw JSON body')

    # RSI backtest (public)
    p = sub.add_parser('rsi-backtest', help='RSI back testing (public)')
    p.add_argument('--instId', required=True, help='Instrument ID')
    p.add_argument('--timeframe', required=True, help='Timeframe (e.g. 30m, 1H)')
    p.add_argument('--thold', required=True, help='Threshold')
    p.add_argument('--timePeriod', required=True, help='Time period')
    p.add_argument('--triggerCond', required=True, help='Trigger condition')
    p.add_argument('--duration', help='Duration')

    # Max grid quantity (public)
    p = sub.add_parser('max-grid-quantity', help='Max grid quantity (public)')
    p.add_argument('--instId', required=True, help='Instrument ID')
    p.add_argument('--algoOrdType', required=True, choices=['grid', 'contract_grid'])


def _build_body(args, keys):
    """Build body dict from args, only including non-None values."""
    if hasattr(args, 'json_body') and args.json_body:
        return json.loads(args.json_body)
    body = {}
    for k in keys:
        v = getattr(args, k, None)
        if v is not None:
            body[k] = v
    return body


def handle(args, config):
    client = OKXRestClient(config)
    cmd = args.grid_command
    raw = args.raw

    if cmd == 'place':
        body = _build_body(args, ['instId', 'algoOrdType', 'maxPx', 'minPx', 'gridNum',
                                   'runType', 'quoteSz', 'baseSz', 'sz', 'direction', 'lever',
                                   'tpTriggerPx', 'slTriggerPx', 'tpRatio', 'slRatio',
                                   'profitSharingRatio'])
        return client.post("/api/v5/tradingBot/grid/order-algo", body=body, raw=raw)

    elif cmd == 'amend-basic':
        body = _build_body(args, ['algoId'])
        return client.post("/api/v5/tradingBot/grid/amend-algo-basic-param", body=body, raw=raw)

    elif cmd == 'amend':
        body = _build_body(args, ['algoId', 'instId', 'tpTriggerPx', 'slTriggerPx',
                                   'tpRatio', 'slRatio'])
        return client.post("/api/v5/tradingBot/grid/amend-order-algo", body=body, raw=raw)

    elif cmd == 'stop':
        body = [_build_body(args, ['algoId', 'instId', 'algoOrdType', 'stopType'])]
        return client.post("/api/v5/tradingBot/grid/stop-order-algo", body=body, raw=raw)

    elif cmd == 'close-position':
        body = _build_body(args, ['algoId', 'mktClose'])
        return client.post("/api/v5/tradingBot/grid/close-position", body=body, raw=raw)

    elif cmd == 'cancel-close':
        body = _build_body(args, ['algoId', 'ordId'])
        return client.post("/api/v5/tradingBot/grid/cancel-close-order", body=body, raw=raw)

    elif cmd == 'instant-trigger':
        body = _build_body(args, ['algoId'])
        return client.post("/api/v5/tradingBot/grid/order-instant-trigger", body=body, raw=raw)

    elif cmd == 'list':
        return client.get("/api/v5/tradingBot/grid/orders-algo-pending",
                          algoOrdType=args.algoOrdType, algoId=args.algoId,
                          instId=args.instId, after=args.after, before=args.before,
                          limit=args.limit, raw=raw)

    elif cmd == 'history':
        return client.get("/api/v5/tradingBot/grid/orders-algo-history",
                          algoOrdType=args.algoOrdType, algoId=args.algoId,
                          instId=args.instId, after=args.after, before=args.before,
                          limit=args.limit, raw=raw)

    elif cmd == 'details':
        return client.get("/api/v5/tradingBot/grid/orders-algo-details",
                          algoOrdType=args.algoOrdType, algoId=args.algoId, raw=raw)

    elif cmd == 'sub-orders':
        return client.get("/api/v5/tradingBot/grid/sub-orders",
                          algoOrdType=args.algoOrdType, algoId=args.algoId,
                          type=getattr(args, 'type', None), after=args.after,
                          before=args.before, limit=args.limit, raw=raw)

    elif cmd == 'positions':
        return client.get("/api/v5/tradingBot/grid/positions",
                          algoOrdType=args.algoOrdType, algoId=args.algoId, raw=raw)

    elif cmd == 'withdraw-income':
        body = _build_body(args, ['algoId'])
        return client.post("/api/v5/tradingBot/grid/withdraw-income", body=body, raw=raw)

    elif cmd == 'compute-margin':
        body = _build_body(args, ['algoId', 'type', 'amt'])
        return client.post("/api/v5/tradingBot/grid/compute-margin-balance", body=body, raw=raw)

    elif cmd == 'margin-balance':
        body = _build_body(args, ['algoId', 'type', 'amt'])
        return client.post("/api/v5/tradingBot/grid/margin-balance", body=body, raw=raw)

    elif cmd == 'adjust-investment':
        body = _build_body(args, ['algoId', 'amt'])
        return client.post("/api/v5/tradingBot/grid/adjust-investment", body=body, raw=raw)

    elif cmd == 'ai-param':
        return client.get("/api/v5/tradingBot/grid/ai-param",
                          algoOrdType=args.algoOrdType, instId=args.instId,
                          direction=args.direction, duration=args.duration, raw=raw)

    elif cmd == 'min-investment':
        body = _build_body(args, ['instId', 'algoOrdType', 'maxPx', 'minPx', 'gridNum',
                                   'runType', 'direction', 'lever'])
        return client.post("/api/v5/tradingBot/grid/min-investment", body=body, raw=raw)

    elif cmd == 'rsi-backtest':
        return client.get("/api/v5/tradingBot/public/rsi-back-testing",
                          instId=args.instId, timeframe=args.timeframe,
                          thold=args.thold, timePeriod=args.timePeriod,
                          triggerCond=args.triggerCond,
                          duration=getattr(args, 'duration', None), raw=raw)

    elif cmd == 'max-grid-quantity':
        return client.get("/api/v5/tradingBot/grid/grid-quantity",
                          instId=args.instId, algoOrdType=args.algoOrdType, raw=raw)
