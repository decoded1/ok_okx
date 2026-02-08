from . import account, grid, signal, recurring, algo, market, ws

COMMAND_REGISTRY = {
    'account': account,
    'grid': grid,
    'signal': signal,
    'recurring': recurring,
    'algo': algo,
    'market': market,
    'ws': ws,
}
