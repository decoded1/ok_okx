import json
from ..rest_client import OKXRestClient


def register(subparsers):
    sp = subparsers.add_parser('recurring', help='Recurring buy (DCA) operations')
    sub = sp.add_subparsers(dest='recurring_command', required=True)

    # Place recurring buy
    p = sub.add_parser('place', help='Place recurring buy order')
    p.add_argument('--stgyName', required=True, help='Strategy name')
    p.add_argument('--recurringList', required=True,
                   help='JSON array of {ccy, ratio} objects')
    p.add_argument('--period', required=True,
                   choices=['monthly', 'weekly', 'daily', 'hourly'],
                   help='Recurring period')
    p.add_argument('--recurringDay', help='Day of month/week (for monthly/weekly)')
    p.add_argument('--recurringTime', help='Time of day (UTC, 0-23)')
    p.add_argument('--timeZone', help='Timezone (e.g. 8 for UTC+8)')
    p.add_argument('--amt', required=True, help='Amount per purchase')
    p.add_argument('--investmentCcy', required=True, help='Investment currency (e.g. USDT)')
    p.add_argument('--tdMode', required=True, choices=['cash', 'cross'],
                   help='Trade mode')
    p.add_argument('--json', dest='json_body', help='Raw JSON body')

    # Amend recurring buy
    p = sub.add_parser('amend', help='Amend recurring buy order')
    p.add_argument('--algoId', required=True, help='Algo order ID')
    p.add_argument('--stgyName', help='New strategy name')
    p.add_argument('--json', dest='json_body', help='Raw JSON body')

    # Stop recurring buy
    p = sub.add_parser('stop', help='Stop recurring buy order')
    p.add_argument('--algoId', required=True, help='Algo order ID')
    p.add_argument('--json', dest='json_body', help='Raw JSON body')

    # List active
    p = sub.add_parser('list', help='Recurring buy order list')
    p.add_argument('--algoId', help='Filter by algo ID')
    p.add_argument('--after', help='Pagination cursor')
    p.add_argument('--before', help='Pagination cursor')
    p.add_argument('--limit', help='Results limit')

    # History
    p = sub.add_parser('history', help='Recurring buy order history')
    p.add_argument('--algoId', help='Filter by algo ID')
    p.add_argument('--after', help='Pagination cursor')
    p.add_argument('--before', help='Pagination cursor')
    p.add_argument('--limit', help='Results limit')

    # Details
    p = sub.add_parser('details', help='Recurring buy order details')
    p.add_argument('--algoId', required=True, help='Algo order ID')

    # Sub orders
    p = sub.add_parser('sub-orders', help='Recurring buy sub orders')
    p.add_argument('--algoId', required=True, help='Algo order ID')
    p.add_argument('--ordId', help='Order ID filter')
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
            if k == 'recurringList':
                body[k] = json.loads(v)
            else:
                body[k] = v
    return body


def handle(args, config):
    client = OKXRestClient(config)
    cmd = args.recurring_command
    raw = args.raw

    if cmd == 'place':
        body = _build_body(args, ['stgyName', 'recurringList', 'period', 'recurringDay',
                                   'recurringTime', 'timeZone', 'amt', 'investmentCcy', 'tdMode'])
        return client.post("/api/v5/tradingBot/recurring/order-algo", body=body, raw=raw)

    elif cmd == 'amend':
        body = _build_body(args, ['algoId', 'stgyName'])
        return client.post("/api/v5/tradingBot/recurring/amend-order-algo", body=body, raw=raw)

    elif cmd == 'stop':
        body = [_build_body(args, ['algoId'])]
        return client.post("/api/v5/tradingBot/recurring/stop-order-algo", body=body, raw=raw)

    elif cmd == 'list':
        return client.get("/api/v5/tradingBot/recurring/orders-algo-pending",
                          algoId=args.algoId, after=args.after, before=args.before,
                          limit=args.limit, raw=raw)

    elif cmd == 'history':
        return client.get("/api/v5/tradingBot/recurring/orders-algo-history",
                          algoId=args.algoId, after=args.after, before=args.before,
                          limit=args.limit, raw=raw)

    elif cmd == 'details':
        return client.get("/api/v5/tradingBot/recurring/orders-algo-details",
                          algoId=args.algoId, raw=raw)

    elif cmd == 'sub-orders':
        return client.get("/api/v5/tradingBot/recurring/sub-orders",
                          algoId=args.algoId, ordId=getattr(args, 'ordId', None),
                          after=args.after, before=args.before, limit=args.limit, raw=raw)
