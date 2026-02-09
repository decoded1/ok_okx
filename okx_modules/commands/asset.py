import json
from ..rest_client import OKXRestClient


def register(subparsers):
    sp = subparsers.add_parser('asset', help='Asset/Funding operations')
    sub = sp.add_subparsers(dest='asset_command', required=True)

    # Withdrawal
    p = sub.add_parser('withdrawal', help='Withdrawal assets')
    p.add_argument('--ccy', required=True, help='Currency (e.g. USDT)')
    p.add_argument('--amt', required=True, help='Amount')
    p.add_argument('--dest', required=True, choices=['3', '4'], 
                   help='3: internal transfer, 4: on-chain')
    p.add_argument('--toAddr', required=True, help='Recipient address')
    p.add_argument('--chain', help='Chain name (e.g. USDT-ERC20)')
    p.add_argument('--json', dest='json_body', help='Raw JSON body')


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
    cmd = args.asset_command
    raw = args.raw

    if cmd == 'withdrawal':
        body = _build_body(args, ['ccy', 'amt', 'dest', 'toAddr', 'chain'])
        return client.post("/api/v5/asset/withdrawal", body=body, raw=raw)
