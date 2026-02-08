import json
from ..ws_client import OKXWebSocketManager


def register(subparsers):
    sp = subparsers.add_parser('ws', help='WebSocket operations')
    sub = sp.add_subparsers(dest='ws_command', required=True)

    p = sub.add_parser('subscribe', help='Subscribe to a channel and listen')
    p.add_argument('--type', required=True, choices=['private', 'business', 'public'],
                   help='WebSocket endpoint type')
    p.add_argument('--channel', required=True,
                   help='Channel name (e.g. account, grid-orders-spot, tickers)')
    p.add_argument('--instId', help='Instrument ID')
    p.add_argument('--instType', help='Instrument type')
    p.add_argument('--instFamily', help='Instrument family')
    p.add_argument('--timeout', type=int, default=30, help='Listen timeout in seconds (default: 30)')
    p.add_argument('--count', type=int, help='Number of messages to receive before stopping')


def handle(args, config):
    cmd = args.ws_command

    if cmd == 'subscribe':
        mgr = OKXWebSocketManager(config)
        try:
            mgr.connect(args.type)

            sub_kwargs = {}
            if args.instId:
                sub_kwargs['instId'] = args.instId
            if args.instType:
                sub_kwargs['instType'] = args.instType
            if args.instFamily:
                sub_kwargs['instFamily'] = args.instFamily

            conf = mgr.subscribe(args.type, args.channel, **sub_kwargs)

            messages = []
            for msg in mgr.listen(args.type, timeout=args.timeout, count=args.count):
                messages.append(msg)

            return messages
        finally:
            mgr.close_all()
