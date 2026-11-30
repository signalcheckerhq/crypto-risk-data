"""Monthly leverage study: every closed hour of a month (and the month before) as an entry,
long and short, 2x-100x; share liquidated within 24 h (isolated margin, 0.5% maintenance,
Coinbase 1-hour lows/highs; fees and funding not included). Same method as nov2026_analyze.py.

Usage:
  python3 month_study.py 2026-12            # fetch candles, analyze Dec vs Nov, write files
  python3 month_study.py 2026-11 --cutoff 2026-11-29T12   # rebuild the November study exactly
Writes: candles/<COIN>.json, results-<YYYY-MM>.json, leverage-<prev>-vs-<month>.csv
"""
import json, os, sys, time, urllib.request, datetime as dt

COINS = ['BTC','ETH','SOL','XRP','DOGE','ADA','AVAX','LINK','DOT','LTC','XLM','SUI']
MM = 0.005; H = 24; LEVS = [2,3,5,10,20,25,50,100]
UTC = dt.timezone.utc

def month_bounds(ym):
    y, m = map(int, ym.split('-'))
    a = dt.datetime(y, m, 1, tzinfo=UTC)
    b = dt.datetime(y + (m == 12), m % 12 + 1, 1, tzinfo=UTC)
    return a, b

def prev_month(ym):
    y, m = map(int, ym.split('-'))
    return f'{y - (m == 1)}-{(m - 2) % 12 + 1:02d}'

def fetch(c, start, end, folder):
    out = {}; t = start
    while t < end:
        t2 = min(t + dt.timedelta(hours=300), end)
        u = (f'https://api.exchange.coinbase.com/products/{c}-USD/candles?granularity=3600'
             f'&start={t:%Y-%m-%dT%H:%M:%SZ}&end={t2:%Y-%m-%dT%H:%M:%SZ}')
        a = []
        for _ in range(4):
            try:
                a = json.load(urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'schq-research'}), timeout=30)); break
            except Exception:
                time.sleep(2)
        for x in a: out[x[0]] = x
        t = t2; time.sleep(0.35)
    rows = [out[k] for k in sorted(out)]
    json.dump(rows, open(os.path.join(folder, f'{c}.json'), 'w'))
    return rows

def liq_px(E, L, side): return E * (1 - 1/L + MM) if side == 'L' else E * (1 + 1/L - MM)

def first_liq(rows, i, L, side):
    E = rows[i][4]; p = liq_px(E, L, side)
    for k in range(1, H + 1):
        b = rows[i + k]
        if (side == 'L' and b[1] <= p) or (side == 'S' and b[2] >= p): return k
    return None

def entries(rows, a, b): return [i for i, r in enumerate(rows) if a <= r[0] < b and i + H < len(rows)]

def ceiling(rows, idx, side):
    best = 1.0; L = 1.1
    while L <= 125:
        if sum(1 for i in idx if first_liq(rows, i, L, side)) / len(idx) <= 0.01: best = L
        else: break
        L = round(L + 0.1, 1)
    return best

def main():
    ym = sys.argv[1]; pm = prev_month(ym)
    cutoff = None
    if '--cutoff' in sys.argv:
        cutoff = dt.datetime.strptime(sys.argv[sys.argv.index('--cutoff') + 1], '%Y-%m-%dT%H').replace(tzinfo=UTC)
    a_prev, _ = month_bounds(pm); a_cur, b_cur = month_bounds(ym)
    now = dt.datetime.now(UTC).replace(minute=0, second=0, microsecond=0)
    data_end = min(cutoff or b_cur + dt.timedelta(hours=H + 1), now)
    folder = 'candles'; os.makedirs(folder, exist_ok=True)
    offline = '--offline' in sys.argv
    R = {}; csv = ['coin,month,side,leverage,pct_entries_liquidated_within_24h,hourly_entries']
    for c in COINS:
        rows = json.load(open(os.path.join(folder, f'{c}.json'))) if offline else fetch(c, a_prev - dt.timedelta(days=6), data_end, folder)
        rows = [r for r in rows if r[0] < data_end.timestamp()]
        r = {}
        for name, (a, b) in ((pm, (a_prev.timestamp(), a_cur.timestamp())), (ym, (a_cur.timestamp(), min(b_cur, data_end - dt.timedelta(hours=H)).timestamp()))):
            idx = entries(rows, a, b); d = {'n': len(idx)}
            for side in 'LS':
                d[side] = {L: round(100 * sum(1 for i in idx if first_liq(rows, i, L, side)) / len(idx), 1) for L in LEVS}
                d['ceil_' + side] = ceiling(rows, idx, side)
                for L in LEVS:
                    csv.append(f"{c},{name},{'long' if side == 'L' else 'short'},{L},{d[side][L]},{len(idx)}")
            for L in (10, 20):
                rl = [i for i in idx if rows[i + H][4] > rows[i][4]]
                d[f'right_liq_long_{L}'] = (sum(1 for i in rl if first_liq(rows, i, L, 'L')), len(rl))
                rs = [i for i in idx if rows[i + H][4] < rows[i][4]]
                d[f'right_liq_short_{L}'] = (sum(1 for i in rs if first_liq(rows, i, L, 'S')), len(rs))
            r[name] = d
        cur = [x for x in rows if x[0] >= a_cur.timestamp()]
        lo = min(cur, key=lambda x: x[1]); hi = max(cur, key=lambda x: x[2])
        w1 = min(cur, key=lambda x: x[1] / x[3] - 1)
        f = lambda t: dt.datetime.fromtimestamp(t, UTC).strftime('%b %d %H:00')
        r['move'] = {'month_open': cur[0][3], 'last': rows[-1][4], 'month_change_pct': round((rows[-1][4] / cur[0][3] - 1) * 100, 1),
                     'low': lo[1], 'low_at': f(lo[0]), 'high': hi[2], 'high_at': f(hi[0]),
                     'worst_hour_pct': round((w1[1] / w1[3] - 1) * 100, 2), 'worst_hour_at': f(w1[0])}
        R[c] = r
        print(c, pm, r[pm]['L'][20], '->', ym, r[ym]['L'][20], '| ceil 1d long', r[pm]['ceil_L'], '->', r[ym]['ceil_L'], '| n', r[pm]['n'], r[ym]['n'])
    json.dump(R, open(f'results-{ym}.json', 'w'), indent=1)
    # same row order as the November file: coin, then month, then side, then leverage
    head, body = csv[0], csv[1:]
    order = {c: i for i, c in enumerate(['BTC','ETH','SOL','XRP','DOGE','ADA','AVAX','LINK','DOT','LTC','XLM','SUI'])}
    body.sort(key=lambda s: (order[s.split(',')[0]], s.split(',')[1], s.split(',')[2], int(s.split(',')[3])))
    open(f'leverage-{pm}-vs-{ym}.csv', 'w').write('\n'.join([head] + body) + '\n')

if __name__ == '__main__':
    main()
