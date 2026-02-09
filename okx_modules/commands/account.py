import json
from ..rest_client import OKXRestClient
from ..instruments import InstrumentCache


def register(subparsers):
    sp = subparsers.add_parser('account', help='Account operations')
    sub = sp.add_subparsers(dest='account_command', required=True)

    sub.add_parser('config', help='Get account configuration')

    p = sub.add_parser('balance', help='Get account balance')
    p.add_argument('--ccy', help='Currency filter (e.g. BTC,ETH)')

    p = sub.add_parser('positions', help='Get positions')
    p.add_argument('--instType', help='Instrument type filter')
    p.add_argument('--instId', help='Instrument ID filter')

    p = sub.add_parser('instruments', help='List instruments')
    p.add_argument('--instType', required=True, choices=['SPOT', 'SWAP', 'FUTURES', 'OPTION'],
                   help='Instrument type')
    p.add_argument('--instId', help='Specific instrument ID')
    p.add_argument('--instFamily', help='Instrument family filter')

    p = sub.add_parser('trade-fee', help='Get fee rates')
    p.add_argument('--instType', required=True, choices=['SPOT', 'SWAP', 'FUTURES', 'OPTION'])
    p.add_argument('--instId', help='Instrument ID')
    p.add_argument('--instFamily', help='Instrument family filter')


def handle(args, config):
    client = OKXRestClient(config)
    cmd = args.account_command

    if cmd == 'config':
        return client.get("/api/v5/account/config", raw=args.raw)

    elif cmd == 'balance':
        return client.get("/api/v5/account/balance", ccy=args.ccy, raw=args.raw)

    elif cmd == 'positions':
        return client.get("/api/v5/account/positions",
                          instType=args.instType, instId=args.instId, raw=args.raw)

    elif cmd == 'instruments':
        return client.get("/api/v5/public/instruments",
                          instType=args.instType, instId=args.instId,
                          instFamily=getattr(args, 'instFamily', None), raw=args.raw)

    elif cmd == 'trade-fee':
        return client.get("/api/v5/account/trade-fee",
                          instType=args.instType, instId=args.instId,
                          instFamily=getattr(args, 'instFamily', None), raw=args.raw)
