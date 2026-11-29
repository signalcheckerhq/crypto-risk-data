import json, urllib.request, datetime as dt, time, os
COINS=['BTC','ETH','SOL','XRP','DOGE','ADA','AVAX','LINK','LTC','DOT','SUI','XLM']
start=dt.datetime(2026,9,25,tzinfo=dt.timezone.utc); end=dt.datetime(2026,11,29,12,tzinfo=dt.timezone.utc)
for c in COINS:
    out={}
    t=start
    while t<end:
        t2=min(t+dt.timedelta(hours=300),end)
        u=f'https://api.exchange.coinbase.com/products/{c}-USD/candles?granularity=3600&start={t:%Y-%m-%dT%H:%M:%SZ}&end={t2:%Y-%m-%dT%H:%M:%SZ}'
        for tries in range(4):
            try:
                a=json.load(urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'schq-research'}),timeout=30)); break
            except Exception as e:
                time.sleep(2); a=[]
        for x in a: out[x[0]]=x
        t=t2; time.sleep(0.35)
    rows=[out[k] for k in sorted(out)]
    json.dump(rows,open(f'{c}.json','w'))
    print(c,len(rows),dt.datetime.utcfromtimestamp(rows[0][0]),dt.datetime.utcfromtimestamp(rows[-1][0]))
