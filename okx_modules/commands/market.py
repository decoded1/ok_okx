from ..rest_client import OKXRestClient


def register(subparsers):
    sp = subparsers.add_parser('market', help='Market data')
    sub = sp.add_subparsers(dest='market_command', required=True)

    p = sub.add_parser('tickers', help='Get tickers for instrument type')
    p.add_argument('--instType', required=True, choices=['SPOT', 'SWAP', 'FUTURES', 'OPTION'])

    p = sub.add_parser('ticker', help='Get single ticker')
    p.add_argument('--instId', required=True, help='Instrument ID')

    p = sub.add_parser('candles', help='Get candlesticks')
    p.add_argument('--instId', required=True, help='Instrument ID')
    p.add_argument('--bar', default='1H', help='Bar size (default: 1H)')
    p.add_argument('--after', help='Pagination: return records earlier than this timestamp')
    p.add_argument('--before', help='Pagination: return records newer than this timestamp')
    p.add_argument('--limit', help='Number of results (max 300)')

    p = sub.add_parser('books', help='Get order book')
    p.add_argument('--instId', required=True, help='Instrument ID')
    p.add_argument('--sz', help='Book depth (max 400)')


def handle(args, config):
    client = OKXRestClient(config)
    cmd = args.market_command

    if cmd == 'tickers':
        return client.get("/api/v5/market/tickers", instType=args.instType, raw=args.raw)

    elif cmd == 'ticker':
        return client.get("/api/v5/market/ticker", instId=args.instId, raw=args.raw)

    elif cmd == 'candles':
        return client.get("/api/v5/market/candles", instId=args.instId, bar=args.bar,
                          after=args.after, before=args.before, limit=args.limit, raw=args.raw)

    elif cmd == 'books':
        return client.get("/api/v5/market/books", instId=args.instId, sz=args.sz, raw=args.raw)
