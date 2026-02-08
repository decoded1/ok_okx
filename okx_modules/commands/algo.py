import json
from ..rest_client import OKXRestClient


def register(subparsers):
    sp = subparsers.add_parser('algo', help='Basic algo trading (stop-loss, take-profit, trigger, etc.)')
    sub = sp.add_subparsers(dest='algo_command', required=True)

    # Place algo order
    p = sub.add_parser('place', help='Place algo order')
    p.add_argument('--instId', required=True, help='Instrument ID')
    p.add_argument('--tdMode', required=True, choices=['cash', 'cross', 'isolated'],
                   help='Trade mode')
    p.add_argument('--side', required=True, choices=['buy', 'sell'])
    p.add_argument('--ordType', required=True,
                   choices=['conditional', 'oco', 'trigger', 'move_order_stop', 'iceberg', 'twap'],
                   help='Algo order type')
    p.add_argument('--sz', required=True, help='Size')
    p.add_argument('--posSide', choices=['long', 'short', 'net'], help='Position side')
    p.add_argument('--tpTriggerPx', help='Take-profit trigger price')
    p.add_argument('--tpOrdPx', help='Take-profit order price (-1 for market)')
    p.add_argument('--slTriggerPx', help='Stop-loss trigger price')
    p.add_argument('--slOrdPx', help='Stop-loss order price (-1 for market)')
    p.add_argument('--triggerPx', help='Trigger price (for trigger orders)')
    p.add_argument('--orderPx', help='Order price (-1 for market)')
    p.add_argument('--reduceOnly', choices=['true', 'false'], help='Reduce only')
    p.add_argument('--json', dest='json_body', help='Raw JSON body')

    # Cancel algo order
    p = sub.add_parser('cancel', help='Cancel algo order')
    p.add_argument('--algoId', required=True, help='Algo order ID')
    p.add_argument('--instId', required=True, help='Instrument ID')
    p.add_argument('--json', dest='json_body', help='Raw JSON body')

    # Amend algo order
    p = sub.add_parser('amend', help='Amend algo order')
    p.add_argument('--algoId', required=True, help='Algo order ID')
    p.add_argument('--instId', required=True, help='Instrument ID')
    p.add_argument('--newSz', help='New size')
    p.add_argument('--newTpTriggerPx', help='New TP trigger price')
    p.add_argument('--newTpOrdPx', help='New TP order price')
    p.add_argument('--newSlTriggerPx', help='New SL trigger price')
    p.add_argument('--newSlOrdPx', help='New SL order price')
    p.add_argument('--json', dest='json_body', help='Raw JSON body')

    # Algo order details
    p = sub.add_parser('details', help='Algo order details')
    p.add_argument('--algoId', required=True, help='Algo order ID')

    # List active algo orders
    p = sub.add_parser('list', help='Active algo orders')
    p.add_argument('--ordType', required=True,
                   choices=['conditional', 'oco', 'trigger', 'move_order_stop', 'iceberg', 'twap'])
    p.add_argument('--instId', help='Instrument ID filter')
    p.add_argument('--instType', help='Instrument type filter')
    p.add_argument('--after', help='Pagination cursor')
    p.add_argument('--before', help='Pagination cursor')
    p.add_argument('--limit', help='Results limit')

    # Algo order history
    p = sub.add_parser('history', help='Algo order history')
    p.add_argument('--ordType', required=True,
                   choices=['conditional', 'oco', 'trigger', 'move_order_stop', 'iceberg', 'twap'])
    p.add_argument('--state', choices=['effective', 'canceled', 'order_failed'],
                   help='State filter')
    p.add_argument('--instId', help='Instrument ID filter')
    p.add_argument('--instType', help='Instrument type filter')
    p.add_argument('--after', help='Pagination cursor')
    p.add_argument('--before', help='Pagination cursor')
    p.add_argument('--limit', help='Results limit')


def _build_body(args, keys):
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
    cmd = args.algo_command
    raw = args.raw

    if cmd == 'place':
        body = _build_body(args, ['instId', 'tdMode', 'side', 'ordType', 'sz', 'posSide',
                                   'tpTriggerPx', 'tpOrdPx', 'slTriggerPx', 'slOrdPx',
                                   'triggerPx', 'orderPx', 'reduceOnly'])
        return client.post("/api/v5/trade/order-algo", body=body, raw=raw)

    elif cmd == 'cancel':
        body = [_build_body(args, ['algoId', 'instId'])]
        return client.post("/api/v5/trade/cancel-algos", body=body, raw=raw)

    elif cmd == 'amend':
        body = _build_body(args, ['algoId', 'instId', 'newSz', 'newTpTriggerPx',
                                   'newTpOrdPx', 'newSlTriggerPx', 'newSlOrdPx'])
        return client.post("/api/v5/trade/amend-algos", body=body, raw=raw)

    elif cmd == 'details':
        return client.get("/api/v5/trade/order-algo", algoId=args.algoId, raw=raw)

    elif cmd == 'list':
        return client.get("/api/v5/trade/orders-algo-pending",
                          ordType=args.ordType, instId=args.instId,
                          instType=args.instType, after=args.after,
                          before=args.before, limit=args.limit, raw=raw)

    elif cmd == 'history':
        return client.get("/api/v5/trade/orders-algo-history",
                          ordType=args.ordType, state=args.state,
                          instId=args.instId, instType=args.instType,
                          after=args.after, before=args.before, limit=args.limit, raw=raw)
