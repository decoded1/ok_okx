from . import account, grid, signal, recurring, algo, market, ws, trade, asset, scout

COMMAND_REGISTRY = {
    'account': account,
    'grid': grid,
    'signal': signal,
    'recurring': recurring,
    'algo': algo,
    'market': market,
    'ws': ws,
    'trade': trade,
    'asset': asset,
    'scout': scout,
}
