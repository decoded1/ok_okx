import json
from ..rest_client import OKXRestClient


def register(subparsers):
    sp = subparsers.add_parser('trade', help='Standard trading operations (Market/Limit)')
    sub = sp.add_subparsers(dest='trade_command', required=True)

    # Place order
    p = sub.add_parser('place', help='Place standard order')
    p.add_argument('--instId', required=True, help='Instrument ID (e.g. BTC-USDT)')
    p.add_argument('--tdMode', required=True, choices=['cash', 'cross', 'isolated'], 
                   help='Trade mode')
    p.add_argument('--side', required=True, choices=['buy', 'sell'])
    p.add_argument('--ordType', required=True, 
                   choices=['market', 'limit', 'post_only', 'fok', 'ioc'],
                   help='Order type')
    p.add_argument('--sz', required=True, help='Quantity to buy or sell')
    p.add_argument('--px', help='Order price (required for limit orders)')
    p.add_argument('--tgtCcy', choices=['base_ccy', 'quote_ccy'], 
                   help='Target currency for SPOT market orders (base_ccy or quote_ccy)')
    p.add_argument('--posSide', choices=['long', 'short', 'net'], help='Position side')
    p.add_argument('--reduceOnly', choices=['true', 'false'], help='Reduce only')
    p.add_argument('--json', dest='json_body', help='Raw JSON body (overrides flags)')

    # List pending orders
    p = sub.add_parser('list', help='List pending orders')
    p.add_argument('--instType', choices=['SPOT', 'MARGIN', 'SWAP', 'FUTURES', 'OPTION'], help='Instrument type')
    p.add_argument('--instId', help='Instrument ID')
    p.add_argument('--ordType', help='Order type')
    p.add_argument('--after', help='Pagination cursor')
    p.add_argument('--before', help='Pagination cursor')
    p.add_argument('--limit', help='Results limit')

    # Order history
    p = sub.add_parser('history', help='Order history (last 7 days)')
    p.add_argument('--instType', required=True, choices=['SPOT', 'MARGIN', 'SWAP', 'FUTURES', 'OPTION'])
    p.add_argument('--instId', help='Instrument ID')
    p.add_argument('--ordType', help='Order type')
    p.add_argument('--state', help='Order state')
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
            if k == 'reduceOnly':
                body[k] = (v.lower() == 'true')
            else:
                body[k] = v
    return body


def handle(args, config):
    client = OKXRestClient(config)
    cmd = args.trade_command
    raw = args.raw

    if cmd == 'place':
        body = _build_body(args, ['instId', 'tdMode', 'side', 'ordType', 'sz', 'px', 
                                   'tgtCcy', 'posSide', 'reduceOnly'])
        return client.post("/api/v5/trade/order", body=body, raw=raw)

    elif cmd == 'list':
        return client.get("/api/v5/trade/orders-pending", 
                          instType=args.instType, instId=args.instId, 
                          ordType=args.ordType, after=args.after, 
                          before=args.before, limit=args.limit, raw=raw)

    elif cmd == 'history':
        return client.get("/api/v5/trade/orders-history", 
                          instType=args.instType, instId=args.instId, 
                          ordType=args.ordType, state=args.state, 
                          after=args.after, before=args.before, 
                          limit=args.limit, raw=raw)
