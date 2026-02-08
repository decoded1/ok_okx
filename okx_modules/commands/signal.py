import json
from ..rest_client import OKXRestClient


def register(subparsers):
    sp = subparsers.add_parser('signal', help='Signal bot trading operations')
    sub = sp.add_subparsers(dest='signal_command', required=True)

    # Create signal
    p = sub.add_parser('create-signal', help='Create signal')
    p.add_argument('--signalChanName', required=True, help='Signal channel name')
    p.add_argument('--signalChanDesc', help='Signal channel description')
    p.add_argument('--json', dest='json_body', help='Raw JSON body')

    # List signals
    p = sub.add_parser('list-signals', help='List signals')
    p.add_argument('--signalSourceType', help='Signal source type')

    # Create signal bot
    p = sub.add_parser('create-bot', help='Create signal bot')
    p.add_argument('--signalChanId', required=True, help='Signal channel ID')
    p.add_argument('--lever', required=True, help='Leverage')
    p.add_argument('--investAmt', required=True, help='Investment amount')
    p.add_argument('--subOrdType', required=True, choices=['1', '2', '9'],
                   help='Sub order type: 1=limit, 2=market, 9=tradingView')
    p.add_argument('--instIds', help='Instrument IDs (comma-separated)')
    p.add_argument('--json', dest='json_body', help='Raw JSON body')

    # Stop signal bot
    p = sub.add_parser('stop-bot', help='Cancel signal bots')
    p.add_argument('--algoId', required=True, help='Algo order ID')
    p.add_argument('--json', dest='json_body', help='Raw JSON body')

    # Adjust margin
    p = sub.add_parser('margin-balance', help='Adjust margin balance')
    p.add_argument('--algoId', required=True, help='Algo order ID')
    p.add_argument('--type', required=True, choices=['add', 'reduce'])
    p.add_argument('--amt', required=True, help='Amount')
    p.add_argument('--json', dest='json_body', help='Raw JSON body')

    # Amend TP/SL
    p = sub.add_parser('amend-tpsl', help='Amend TP/SL')
    p.add_argument('--algoId', required=True, help='Algo order ID')
    p.add_argument('--json', dest='json_body', help='Raw JSON body')

    # Set instruments
    p = sub.add_parser('set-instruments', help='Set instruments')
    p.add_argument('--algoId', required=True, help='Algo order ID')
    p.add_argument('--instIds', required=True, help='Instrument IDs (comma-separated)')
    p.add_argument('--json', dest='json_body', help='Raw JSON body')

    # Details
    p = sub.add_parser('details', help='Signal bot order details')
    p.add_argument('--algoId', required=True, help='Algo order ID')

    # List active
    p = sub.add_parser('list', help='Active signal bots')
    p.add_argument('--algoOrdType', help='Algo order type')
    p.add_argument('--after', help='Pagination cursor')
    p.add_argument('--before', help='Pagination cursor')
    p.add_argument('--limit', help='Results limit')

    # History
    p = sub.add_parser('history', help='Signal bot history')
    p.add_argument('--algoOrdType', help='Algo order type')
    p.add_argument('--after', help='Pagination cursor')
    p.add_argument('--before', help='Pagination cursor')
    p.add_argument('--limit', help='Results limit')

    # Positions
    p = sub.add_parser('positions', help='Signal bot order positions')
    p.add_argument('--algoId', required=True, help='Algo order ID')

    # Position history
    p = sub.add_parser('positions-history', help='Position history')
    p.add_argument('--algoId', required=True, help='Algo order ID')
    p.add_argument('--after', help='Pagination cursor')
    p.add_argument('--before', help='Pagination cursor')
    p.add_argument('--limit', help='Results limit')

    # Close position
    p = sub.add_parser('close-position', help='Close position')
    p.add_argument('--algoId', required=True, help='Algo order ID')
    p.add_argument('--instId', required=True, help='Instrument ID')
    p.add_argument('--json', dest='json_body', help='Raw JSON body')

    # Place sub order
    p = sub.add_parser('place-sub-order', help='Place sub order')
    p.add_argument('--algoId', required=True, help='Algo order ID')
    p.add_argument('--instId', required=True, help='Instrument ID')
    p.add_argument('--side', required=True, choices=['buy', 'sell'])
    p.add_argument('--ordType', required=True, choices=['market', 'limit'])
    p.add_argument('--sz', required=True, help='Size')
    p.add_argument('--px', help='Price (limit orders)')
    p.add_argument('--reduceOnly', choices=['true', 'false'], help='Reduce only')
    p.add_argument('--json', dest='json_body', help='Raw JSON body')

    # Cancel sub order
    p = sub.add_parser('cancel-sub-order', help='Cancel sub order')
    p.add_argument('--algoId', required=True, help='Algo order ID')
    p.add_argument('--instId', required=True, help='Instrument ID')
    p.add_argument('--signalOrdId', required=True, help='Signal order ID')
    p.add_argument('--json', dest='json_body', help='Raw JSON body')

    # Sub orders
    p = sub.add_parser('sub-orders', help='Signal bot sub orders')
    p.add_argument('--algoId', required=True, help='Algo order ID')
    p.add_argument('--signalOrdId', help='Signal order ID')
    p.add_argument('--after', help='Pagination cursor')
    p.add_argument('--before', help='Pagination cursor')
    p.add_argument('--limit', help='Results limit')

    # Event history
    p = sub.add_parser('event-history', help='Signal bot event history')
    p.add_argument('--algoId', required=True, help='Algo order ID')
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
    cmd = args.signal_command
    raw = args.raw

    if cmd == 'create-signal':
        body = _build_body(args, ['signalChanName', 'signalChanDesc'])
        return client.post("/api/v5/tradingBot/signal/create-signal", body=body, raw=raw)

    elif cmd == 'list-signals':
        return client.get("/api/v5/tradingBot/signal/signals",
                          signalSourceType=getattr(args, 'signalSourceType', None), raw=raw)

    elif cmd == 'create-bot':
        body = _build_body(args, ['signalChanId', 'lever', 'investAmt', 'subOrdType', 'instIds'])
        return client.post("/api/v5/tradingBot/signal/order-algo", body=body, raw=raw)

    elif cmd == 'stop-bot':
        body = _build_body(args, ['algoId'])
        return client.post("/api/v5/tradingBot/signal/stop-order-algo", body=[body], raw=raw)

    elif cmd == 'margin-balance':
        body = _build_body(args, ['algoId', 'type', 'amt'])
        return client.post("/api/v5/tradingBot/signal/margin-balance", body=body, raw=raw)

    elif cmd == 'amend-tpsl':
        body = _build_body(args, ['algoId'])
        return client.post("/api/v5/tradingBot/signal/amendTPSL", body=body, raw=raw)

    elif cmd == 'set-instruments':
        body = _build_body(args, ['algoId', 'instIds'])
        return client.post("/api/v5/tradingBot/signal/set-instruments", body=body, raw=raw)

    elif cmd == 'details':
        return client.get("/api/v5/tradingBot/signal/orders-algo-details",
                          algoId=args.algoId, raw=raw)

    elif cmd == 'list':
        return client.get("/api/v5/tradingBot/signal/orders-algo-pending",
                          algoOrdType=getattr(args, 'algoOrdType', None),
                          after=args.after, before=args.before, limit=args.limit, raw=raw)

    elif cmd == 'history':
        return client.get("/api/v5/tradingBot/signal/orders-algo-history",
                          algoOrdType=getattr(args, 'algoOrdType', None),
                          after=args.after, before=args.before, limit=args.limit, raw=raw)

    elif cmd == 'positions':
        return client.get("/api/v5/tradingBot/signal/positions",
                          algoId=args.algoId, raw=raw)

    elif cmd == 'positions-history':
        return client.get("/api/v5/tradingBot/signal/positions-history",
                          algoId=args.algoId, after=args.after, before=args.before,
                          limit=args.limit, raw=raw)

    elif cmd == 'close-position':
        body = _build_body(args, ['algoId', 'instId'])
        return client.post("/api/v5/tradingBot/signal/close-position", body=body, raw=raw)

    elif cmd == 'place-sub-order':
        body = _build_body(args, ['algoId', 'instId', 'side', 'ordType', 'sz', 'px', 'reduceOnly'])
        return client.post("/api/v5/tradingBot/signal/sub-order", body=body, raw=raw)

    elif cmd == 'cancel-sub-order':
        body = _build_body(args, ['algoId', 'instId', 'signalOrdId'])
        return client.post("/api/v5/tradingBot/signal/cancel-sub-order", body=body, raw=raw)

    elif cmd == 'sub-orders':
        return client.get("/api/v5/tradingBot/signal/sub-orders",
                          algoId=args.algoId, signalOrdId=getattr(args, 'signalOrdId', None),
                          after=args.after, before=args.before, limit=args.limit, raw=raw)

    elif cmd == 'event-history':
        return client.get("/api/v5/tradingBot/signal/event-history",
                          algoId=args.algoId, after=args.after, before=args.before,
                          limit=args.limit, raw=raw)
