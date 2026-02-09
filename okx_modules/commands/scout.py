import json
import sys
import time
import math
from ..rest_client import OKXRestClient


# Demo environment tradeable whitelist (verified 2026-02-08).
# OKX demo shows all instruments as "live" but rejects trades on
# non-whitelisted pairs with error 51155 ("local compliance restrictions").
# This is a demo sandbox limitation, not geographic.
DEMO_TRADEABLE = {
    'AAVE-USDT', 'AI16Z-USDT', 'ALPHA-USDT', 'ANIME-USDT', 'APT-USDT',
    'ARB-USDT', 'ATOM-USDT', 'AVAX-USDT', 'BABYDOGE-USDT', 'BTC-USDT',
    'CRV-USDT', 'DOGE-USDT', 'ETH-USDT', 'FITFI-USDT', 'H-USDT',
    'KLAY-USDT', 'LDO-USDT', 'LINK-USDT', 'LTC-USDT', 'MON-USDT',
    'MYRIA-USDT', 'NIL-USDT', 'OAS-USDT', 'OP-USDT', 'ROAD-USDT',
    'SFG-USDT', 'SHIB-USDT', 'SLERF-USDT', 'SOL-USDT', 'SOLV-USDT',
    'SSWP-USDT', 'SUI-USDT', 'SYRUP-USDT', 'TMTG-USDT', 'TUSD-USDT',
    'UNI-USDT', 'USDC-USDT', 'USDG-USDT', 'VELA-USDT', 'XPL-USDT',
    'XTZ-USDT', 'YOU-USDT',
    # USD pairs
    'BTC-USD', 'ETH-USD', 'SOL-USD', 'USDT-USD',
}


def register(subparsers):
    sp = subparsers.add_parser('scout', help='Opportunity scout — market screener for grid bot targets')
    sub = sp.add_subparsers(dest='scout_command', required=True)

    # filter — quick liquid universe
    p = sub.add_parser('filter', help='Filter liquid tradeable pairs')
    p.add_argument('--instType', default='SPOT', choices=['SPOT', 'SWAP'])
    p.add_argument('--minVol', type=float, default=1000000,
                   help='Min 24h volume in quote currency (default: 1M)')
    p.add_argument('--maxSpread', type=float, default=0.15,
                   help='Max bid-ask spread %% (default: 0.15)')
    p.add_argument('--limit', type=int, default=80,
                   help='Max results (default: 80)')

    # profile — deep dive one pair
    p = sub.add_parser('profile', help='Deep-dive a specific pair')
    p.add_argument('--instId', required=True, help='Instrument ID')
    p.add_argument('--bar', default='1H', help='Candle size (default: 1H)')
    p.add_argument('--days', type=int, default=7, help='Lookback days (default: 7)')

    # score — grid-fit simulation across filtered pairs
    p = sub.add_parser('score', help='Grid-fit scoring for filtered pairs')
    p.add_argument('--instType', default='SPOT', choices=['SPOT', 'SWAP'])
    p.add_argument('--minVol', type=float, default=1000000)
    p.add_argument('--maxSpread', type=float, default=0.15)
    p.add_argument('--gridNum', type=int, default=10, help='Grid levels (default: 10)')
    p.add_argument('--days', type=int, default=7, help='Lookback days (default: 7)')
    p.add_argument('--limit', type=int, default=30, help='Top N to return (default: 30)')
    p.add_argument('--candidates', type=int, default=60,
                   help='Max pairs to fetch candles for (default: 60)')

    # forecast — real-time volatility scan using recent 1m candles
    p = sub.add_parser('forecast', help='Real-time volatility scan (1m candles)')
    p.add_argument('--minutes', type=int, default=60,
                   help='Lookback minutes (default: 60)')
    p.add_argument('--instType', default='SPOT', choices=['SPOT', 'SWAP'])
    p.add_argument('--limit', type=int, default=30,
                   help='Top N results (default: 30)')

    # snapshot — raw dump of everything
    p = sub.add_parser('snapshot', help='Raw ticker dump with computed metrics')
    p.add_argument('--instType', default='SPOT', choices=['SPOT', 'SWAP', 'FUTURES'])


def handle(args, config):
    client = OKXRestClient(config)
    cmd = args.scout_command

    if cmd == 'filter':
        return _filter(client, args)
    elif cmd == 'profile':
        return _profile(client, args)
    elif cmd == 'score':
        return _score(client, args)
    elif cmd == 'forecast':
        return _forecast(client, args)
    elif cmd == 'snapshot':
        return _snapshot(client, args)


# ---------------------------------------------------------------------------
# filter
# ---------------------------------------------------------------------------

def _filter(client, args):
    tickers = client.get('/api/v5/market/tickers', instType=args.instType)
    results = []
    skipped_demo = 0

    for t in tickers:
        inst_id = t['instId']
        if inst_id not in DEMO_TRADEABLE:
            skipped_demo += 1
            continue

        last = _f(t['last'])
        if last == 0:
            continue
        ask = _f(t['askPx'])
        bid = _f(t['bidPx'])
        vol = _f(t['volCcy24h'])
        open24h = _f(t['open24h'])
        high24h = _f(t['high24h'])
        low24h = _f(t['low24h'])

        if vol < args.minVol:
            continue

        spread_pct = ((ask - bid) / ask * 100) if ask > 0 else 999
        if spread_pct > args.maxSpread:
            continue

        change_pct = ((last - open24h) / open24h * 100) if open24h > 0 else 0
        range_pct = ((high24h - low24h) / low24h * 100) if low24h > 0 else 0

        results.append({
            'instId': inst_id,
            'last': last,
            'change24h_pct': _r(change_pct, 3),
            'range24h_pct': _r(range_pct, 3),
            'spread_pct': _r(spread_pct, 4),
            'volCcy24h': _r(vol, 2),
            'high24h': high24h,
            'low24h': low24h,
        })

    results.sort(key=lambda x: x['volCcy24h'], reverse=True)

    return {
        'ts': _now_ms(),
        'instType': args.instType,
        'total_scanned': len(tickers),
        'demo_restricted': skipped_demo,
        'passed_filter': len(results),
        'filters': {'minVol': args.minVol, 'maxSpread': args.maxSpread},
        'pairs': results[:args.limit],
    }


# ---------------------------------------------------------------------------
# profile
# ---------------------------------------------------------------------------

def _profile(client, args):
    ticker_data = client.get('/api/v5/market/ticker', instId=args.instId)
    if not ticker_data:
        return {'error': f'No ticker for {args.instId}'}
    ticker = ticker_data[0]

    candles = _fetch_candles(client, args.instId, args.bar, args.days)
    if len(candles) < 24:
        return {'error': f'Insufficient candle data ({len(candles)} candles)'}

    closes = [float(c[4]) for c in candles]
    highs = [float(c[2]) for c in candles]
    lows = [float(c[3]) for c in candles]
    volumes = [float(c[7]) for c in candles if len(c) > 7]

    n = len(closes)
    mean_px = sum(closes) / n
    sorted_c = sorted(closes)
    median_px = sorted_c[n // 2]
    overall_high = max(highs)
    overall_low = min(lows)
    price_range = overall_high - overall_low
    range_pct = (price_range / overall_low * 100) if overall_low > 0 else 0

    variance = sum((c - mean_px) ** 2 for c in closes) / n
    stddev = math.sqrt(variance)
    cv = (stddev / mean_px * 100) if mean_px > 0 else 0

    # percentiles for grid boundary suggestions
    p5 = sorted_c[max(0, int(n * 0.05))]
    p10 = sorted_c[max(0, int(n * 0.10))]
    p25 = sorted_c[max(0, int(n * 0.25))]
    p75 = sorted_c[min(n - 1, int(n * 0.75))]
    p90 = sorted_c[min(n - 1, int(n * 0.90))]
    p95 = sorted_c[min(n - 1, int(n * 0.95))]

    # returns & autocorrelation
    returns = _calc_returns(closes)
    autocorr = _autocorrelation(returns)

    # trend: first-half vs second-half
    half = n // 2
    fh_mean = sum(closes[:half]) / half if half > 0 else 0
    sh_mean = sum(closes[half:]) / (n - half) if (n - half) > 0 else 0
    trend_pct = ((sh_mean - fh_mean) / fh_mean * 100) if fh_mean > 0 else 0

    # range-boundedness: % of closes within 1 stddev of mean
    in_band = sum(1 for c in closes if abs(c - mean_px) <= stddev)
    range_bound_pct = in_band / n * 100

    # support/resistance via price-bin histogram
    sr_levels = _compute_sr_levels(highs, lows, overall_high, overall_low, n_bins=20)

    # average volume per bar
    avg_vol = sum(volumes) / len(volumes) if volumes else 0

    current = _f(ticker['last'])

    return {
        'instId': args.instId,
        'current_price': current,
        'lookback': f'{args.days}d @ {args.bar}',
        'candles': n,
        'price': {
            'mean': _r(mean_px, 8),
            'median': _r(median_px, 8),
            'stddev': _r(stddev, 8),
            'cv_pct': _r(cv, 3),
            'high': _r(overall_high, 8),
            'low': _r(overall_low, 8),
            'range_pct': _r(range_pct, 3),
            'p5': _r(p5, 8), 'p10': _r(p10, 8), 'p25': _r(p25, 8),
            'p75': _r(p75, 8), 'p90': _r(p90, 8), 'p95': _r(p95, 8),
        },
        'trend': {
            'first_half_avg': _r(fh_mean, 8),
            'second_half_avg': _r(sh_mean, 8),
            'trend_pct': _r(trend_pct, 3),
            'direction': 'up' if trend_pct > 1 else ('down' if trend_pct < -1 else 'sideways'),
        },
        'mean_reversion': {
            'autocorrelation': _r(autocorr, 4),
            'signal': 'mean-reverting' if autocorr < -0.1 else ('trending' if autocorr > 0.1 else 'neutral'),
            'range_bound_pct': _r(range_bound_pct, 2),
        },
        'grid_suggestion': {
            'conservative': {'minPx': _r(p25, 8), 'maxPx': _r(p75, 8)},
            'moderate': {'minPx': _r(p10, 8), 'maxPx': _r(p90, 8)},
            'aggressive': {'minPx': _r(p5, 8), 'maxPx': _r(p95, 8)},
        },
        'volume_avg_per_bar': _r(avg_vol, 2),
        'support_resistance': sr_levels[:6],
    }


# ---------------------------------------------------------------------------
# score
# ---------------------------------------------------------------------------

def _score(client, args):
    # 1. filter the universe (demo whitelist + volume/spread)
    tickers = client.get('/api/v5/market/tickers', instType=args.instType)
    candidates = []
    for t in tickers:
        if t['instId'] not in DEMO_TRADEABLE:
            continue
        last = _f(t['last'])
        if last == 0:
            continue
        ask = _f(t['askPx'])
        bid = _f(t['bidPx'])
        vol = _f(t['volCcy24h'])
        if vol < args.minVol:
            continue
        spread_pct = ((ask - bid) / ask * 100) if ask > 0 else 999
        if spread_pct > args.maxSpread:
            continue
        candidates.append({
            'instId': t['instId'],
            'last': last,
            'spread_pct': spread_pct,
            'volCcy24h': vol,
        })

    candidates.sort(key=lambda x: x['volCcy24h'], reverse=True)
    to_score = candidates[:args.candidates]

    # 2. fetch candles + simulate for each
    scored = []
    errors = 0
    for i, cand in enumerate(to_score):
        try:
            candles = client.get('/api/v5/market/candles',
                                 instId=cand['instId'], bar='1H',
                                 limit=str(min(24 * args.days, 300)))
            if not candles or len(candles) < 24:
                continue

            candles = candles[:24 * args.days]
            candles.reverse()

            result = _simulate_grid(candles, args.gridNum)
            result['instId'] = cand['instId']
            result['last'] = cand['last']
            result['volCcy24h'] = _r(cand['volCcy24h'], 2)
            result['spread_pct'] = _r(cand['spread_pct'], 4)
            scored.append(result)

        except Exception:
            errors += 1

        # rate limiter: ~10 req/sec
        if (i + 1) % 10 == 0:
            time.sleep(1.0)
            print(f"  scored {i + 1}/{len(to_score)}...", file=sys.stderr)
        else:
            time.sleep(0.1)

    # sort by net daily ROI descending
    scored.sort(key=lambda x: x.get('net_daily_roi_pct', 0), reverse=True)

    return {
        'ts': _now_ms(),
        'params': {
            'instType': args.instType,
            'gridNum': args.gridNum,
            'days': args.days,
            'bar': '1H',
            'minVol': args.minVol,
            'maxSpread': args.maxSpread,
        },
        'summary': {
            'total_tickers': len(tickers),
            'passed_filter': len(candidates),
            'scored': len(scored),
            'errors': errors,
        },
        'rankings': scored[:args.limit],
    }


def _simulate_grid(candles, grid_num):
    """Simulate grid bot fills on historical candles. Returns raw metrics."""
    closes = [float(c[4]) for c in candles]
    highs = [float(c[2]) for c in candles]
    lows = [float(c[3]) for c in candles]
    n = len(closes)

    if n < 24:
        return _empty_score()

    # grid range from 5th–95th percentile
    sorted_c = sorted(closes)
    p5 = sorted_c[max(0, int(n * 0.05))]
    p95 = sorted_c[min(n - 1, int(n * 0.95))]

    if p5 >= p95 or p5 == 0:
        return _empty_score()

    grid_spacing = (p95 - p5) / grid_num
    levels = [p5 + i * grid_spacing for i in range(grid_num + 1)]
    avg_price = (p5 + p95) / 2

    # walk candles, simulate fills
    initial = closes[0]
    state = {}
    for i, lv in enumerate(levels):
        state[i] = 'buy' if lv < initial else 'sell'

    round_trips = 0
    total_fills = 0
    for h, l in zip(highs, lows):
        for i, lv in enumerate(levels):
            if l <= lv <= h:
                if state[i] == 'buy':
                    state[i] = 'sell'
                    total_fills += 1
                elif state[i] == 'sell':
                    state[i] = 'buy'
                    total_fills += 1
                    round_trips += 1

    days = n / 24
    daily_rts = round_trips / days if days > 0 else 0

    # ROI: each RT earns grid_spacing on 1/grid_num of investment
    gross_per_rt = grid_spacing / (avg_price * grid_num)
    fee_per_rt = 0.0008 * 2  # 0.08% maker each side
    net_per_rt = gross_per_rt - fee_per_rt

    gross_daily_roi = daily_rts * gross_per_rt * 100
    net_daily_roi = daily_rts * max(0, net_per_rt) * 100

    # mean reversion
    returns = _calc_returns(closes)
    autocorr = _autocorrelation(returns)

    # utilization: fraction of candles touching at least one level
    active = sum(1 for h, l in zip(highs, lows) if any(l <= lv <= h for lv in levels))
    utilization = active / n * 100

    return {
        'round_trips': round_trips,
        'total_fills': total_fills,
        'daily_round_trips': _r(daily_rts, 2),
        'gross_daily_roi_pct': _r(gross_daily_roi, 4),
        'net_daily_roi_pct': _r(net_daily_roi, 4),
        'grid_range': {
            'minPx': _r(p5, 8),
            'maxPx': _r(p95, 8),
            'range_pct': _r((p95 - p5) / p5 * 100, 3),
            'spacing': _r(grid_spacing, 8),
        },
        'utilization_pct': _r(utilization, 2),
        'autocorrelation': _r(autocorr, 4),
        'mean_reversion': 'yes' if autocorr < -0.1 else ('no' if autocorr > 0.1 else 'neutral'),
        'candles': n,
    }


def _empty_score():
    return {
        'round_trips': 0, 'total_fills': 0,
        'daily_round_trips': 0, 'gross_daily_roi_pct': 0, 'net_daily_roi_pct': 0,
        'grid_range': {'minPx': 0, 'maxPx': 0, 'range_pct': 0, 'spacing': 0},
        'utilization_pct': 0, 'autocorrelation': 0, 'mean_reversion': 'neutral', 'candles': 0,
    }


# ---------------------------------------------------------------------------
# forecast — real-time volatility scan
# ---------------------------------------------------------------------------

def _forecast(client, args):
    # Get all tradeable tickers for current price + volume context
    tickers = client.get('/api/v5/market/tickers', instType=args.instType)
    ticker_map = {}
    for t in tickers:
        iid = t['instId']
        if iid not in DEMO_TRADEABLE:
            continue
        last = _f(t['last'])
        if last == 0:
            continue
        vol24h = _f(t['volCcy24h'])
        # Skip stablecoins, stale/broken demo pairs
        if iid in ('USDC-USDT', 'USDT-USD', 'USDG-USDT', 'TUSD-USDT'):
            continue
        if vol24h < 1000:  # dead pairs with no real activity
            continue
        ticker_map[iid] = {'last': last, 'vol24h': vol24h}

    # Fetch 1m candles for each tradeable pair
    reports = []
    for i, (inst_id, tdata) in enumerate(ticker_map.items()):
        try:
            candles = client.get('/api/v5/market/candles',
                                 instId=inst_id, bar='1m',
                                 limit=str(min(args.minutes, 300)))
            if not candles or len(candles) < 5:
                continue

            candles = candles[:args.minutes]
            candles.reverse()  # chronological

            report = _analyze_forecast(candles, inst_id, tdata)
            if report:
                reports.append(report)

        except Exception:
            pass

        # Rate limit: ~10/sec
        if (i + 1) % 10 == 0:
            time.sleep(1.0)
        else:
            time.sleep(0.1)

    # Sort by grid_opportunity score descending
    reports.sort(key=lambda x: x['grid_opportunity'], reverse=True)

    return {
        'ts': _now_ms(),
        'lookback_minutes': args.minutes,
        'pairs_scanned': len(ticker_map),
        'pairs_analyzed': len(reports),
        'conditions': reports[:args.limit],
    }


def _analyze_forecast(candles, inst_id, tdata):
    """Analyze 1m candle data to produce real-time volatility metrics."""
    closes = [float(c[4]) for c in candles]
    highs = [float(c[2]) for c in candles]
    lows = [float(c[3]) for c in candles]
    opens = [float(c[1]) for c in candles]
    volumes = [float(c[7]) for c in candles if len(c) > 7]  # quote volume
    n = len(closes)

    if n < 5 or closes[-1] == 0:
        return None

    current = closes[-1]

    # --- ATR (Average True Range) ---
    true_ranges = []
    for i in range(1, n):
        tr = max(
            highs[i] - lows[i],
            abs(highs[i] - closes[i - 1]),
            abs(lows[i] - closes[i - 1])
        )
        true_ranges.append(tr)
    atr = sum(true_ranges) / len(true_ranges) if true_ranges else 0
    atr_pct = (atr / current * 100) if current > 0 else 0

    # --- Range ---
    period_high = max(highs)
    period_low = min(lows)
    range_pct = ((period_high - period_low) / period_low * 100) if period_low > 0 else 0

    # --- Oscillation count (direction reversals) ---
    # Count how many times price changed direction
    reversals = 0
    for i in range(2, n):
        prev_move = closes[i - 1] - closes[i - 2]
        curr_move = closes[i] - closes[i - 1]
        if prev_move != 0 and curr_move != 0:
            if (prev_move > 0 and curr_move < 0) or (prev_move < 0 and curr_move > 0):
                reversals += 1
    oscillation_rate = reversals / (n - 2) if n > 2 else 0  # 0-1, higher = more bouncy

    # --- Trend contamination (linear regression slope) ---
    # Simple: compare first third avg to last third avg
    third = max(1, n // 3)
    first_avg = sum(closes[:third]) / third
    last_avg = sum(closes[-third:]) / third
    trend_pct = ((last_avg - first_avg) / first_avg * 100) if first_avg > 0 else 0
    trend_strength = abs(trend_pct)

    # --- Volume analysis ---
    total_vol = sum(volumes) if volumes else 0
    # Volume trend: is volume increasing? (second half vs first half)
    if volumes and len(volumes) > 4:
        vhalf = len(volumes) // 2
        vol_first = sum(volumes[:vhalf]) / vhalf
        vol_second = sum(volumes[vhalf:]) / (len(volumes) - vhalf)
        vol_surge = (vol_second / vol_first) if vol_first > 0 else 1
    else:
        vol_surge = 1.0

    # --- Mean reversion on 1m returns ---
    returns = _calc_returns(closes)
    autocorr = _autocorrelation(returns)

    # --- Micro grid simulation ---
    # Quick check: if we dropped a 10-level grid on this hour, how many fills?
    if period_low > 0 and range_pct > 0.05:
        grid_num = 10
        spacing = (period_high - period_low) / grid_num
        levels = [period_low + i * spacing for i in range(grid_num + 1)]
        # Count level crossings
        crossings = 0
        for h, l in zip(highs, lows):
            for lv in levels:
                if l <= lv <= h:
                    crossings += 1
        crossings_per_min = crossings / n if n > 0 else 0
    else:
        crossings = 0
        crossings_per_min = 0

    # --- Grid Opportunity Score ---
    # What we want: high oscillation, high ATR, low trend, high volume
    # Oscillation rate: 0-1, where 0.5+ is very bouncy
    osc_score = min(oscillation_rate / 0.5, 1.0)  # normalize: 0.5 rate = max
    # ATR: higher = more movement per candle
    atr_score = min(atr_pct / 0.3, 1.0)  # normalize: 0.3% per 1m candle = max
    # Trend penalty: strong trend = bad for grids
    trend_penalty = min(trend_strength / 2.0, 1.0)  # 2% trend over period = max penalty
    # Volume surge bonus
    surge_bonus = min(max(0, vol_surge - 1) / 2.0, 1.0)  # 3x surge = max bonus
    # Crossings: direct measure of grid fill potential
    cross_score = min(crossings_per_min / 5.0, 1.0)  # 5 crossings/min = max

    grid_opportunity = _r(
        osc_score * 25 +          # bouncing is king
        atr_score * 25 +          # movement amplitude matters
        cross_score * 25 +        # direct grid fill indicator
        (1 - trend_penalty) * 15 + # trending kills grids
        surge_bonus * 10,          # rising volume = more to come
        2
    )

    return {
        'instId': inst_id,
        'grid_opportunity': grid_opportunity,
        'price': current,
        'atr': _r(atr, 8),
        'atr_pct': _r(atr_pct, 4),
        'range_pct': _r(range_pct, 4),
        'range': {'high': _r(period_high, 8), 'low': _r(period_low, 8)},
        'oscillation_rate': _r(oscillation_rate, 4),
        'reversals': reversals,
        'trend_pct': _r(trend_pct, 4),
        'trend_direction': 'up' if trend_pct > 0.3 else ('down' if trend_pct < -0.3 else 'flat'),
        'autocorrelation': _r(autocorr, 4),
        'mean_reversion': autocorr < -0.1,
        'volume': _r(total_vol, 2),
        'vol24h': _r(tdata['vol24h'], 2),
        'vol_surge': _r(vol_surge, 3),
        'grid_crossings': crossings,
        'crossings_per_min': _r(crossings_per_min, 2),
        'candles': n,
    }


# ---------------------------------------------------------------------------
# snapshot
# ---------------------------------------------------------------------------

def _snapshot(client, args):
    tickers = client.get('/api/v5/market/tickers', instType=args.instType)
    results = []

    for t in tickers:
        last = _f(t['last'])
        if last == 0:
            continue
        ask = _f(t['askPx'])
        bid = _f(t['bidPx'])
        open24h = _f(t['open24h'])
        high24h = _f(t['high24h'])
        low24h = _f(t['low24h'])
        vol = _f(t['volCcy24h'])

        spread_pct = ((ask - bid) / ask * 100) if ask > 0 else 0
        change_pct = ((last - open24h) / open24h * 100) if open24h > 0 else 0
        range_pct = ((high24h - low24h) / low24h * 100) if low24h > 0 else 0

        results.append({
            'instId': t['instId'],
            'last': last,
            'askPx': ask,
            'bidPx': bid,
            'spread_pct': _r(spread_pct, 4),
            'open24h': open24h,
            'high24h': high24h,
            'low24h': low24h,
            'change24h_pct': _r(change_pct, 3),
            'range24h_pct': _r(range_pct, 3),
            'volCcy24h': _r(vol, 2),
            'vol24h': _f(t.get('vol24h', 0)),
            'ts': t['ts'],
        })

    results.sort(key=lambda x: x['volCcy24h'], reverse=True)

    return {
        'instType': args.instType,
        'total': len(results),
        'ts': _now_ms(),
        'pairs': results,
    }


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------

def _f(v):
    """Safe float conversion."""
    try:
        return float(v or 0)
    except (ValueError, TypeError):
        return 0.0


def _r(v, decimals):
    """Round helper."""
    return round(v, decimals)


def _now_ms():
    return int(time.time() * 1000)


def _calc_returns(closes):
    """Compute period-over-period returns."""
    return [(closes[i] - closes[i - 1]) / closes[i - 1]
            for i in range(1, len(closes)) if closes[i - 1] > 0]


def _autocorrelation(returns):
    """Lag-1 autocorrelation. Negative = mean-reverting, positive = trending."""
    if len(returns) < 3:
        return 0
    mean_r = sum(returns) / len(returns)
    num = sum((returns[i] - mean_r) * (returns[i - 1] - mean_r)
              for i in range(1, len(returns)))
    den = sum((r - mean_r) ** 2 for r in returns)
    return (num / den) if den > 0 else 0


def _compute_sr_levels(highs, lows, overall_high, overall_low, n_bins=20):
    """Find support/resistance via price-bin touch frequency."""
    price_range = overall_high - overall_low
    if price_range == 0:
        return []
    bin_size = price_range / n_bins
    counts = [0] * n_bins
    for h, l in zip(highs, lows):
        for b in range(n_bins):
            bl = overall_low + b * bin_size
            bh = bl + bin_size
            if l <= bh and h >= bl:
                counts[b] += 1
    levels = []
    for b in range(n_bins):
        mid = overall_low + (b + 0.5) * bin_size
        levels.append({'price': _r(mid, 8), 'touches': counts[b]})
    levels.sort(key=lambda x: x['touches'], reverse=True)
    return levels


def _fetch_candles(client, inst_id, bar, days):
    """Fetch candles with pagination, return in chronological order."""
    bar_per_day = {
        '1m': 1440, '5m': 288, '15m': 96, '30m': 48,
        '1H': 24, '2H': 12, '4H': 6, '1D': 1,
    }
    needed = bar_per_day.get(bar, 24) * days
    all_candles = []
    after = None

    while len(all_candles) < needed:
        kwargs = {'instId': inst_id, 'bar': bar, 'limit': '300'}
        if after:
            kwargs['after'] = after
        batch = client.get('/api/v5/market/candles', **kwargs)
        if not batch:
            break
        all_candles.extend(batch)
        after = batch[-1][0]
        if len(batch) < 300:
            break
        time.sleep(0.1)

    all_candles = all_candles[:needed]
    all_candles.reverse()
    return all_candles
