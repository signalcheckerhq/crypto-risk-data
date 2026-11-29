import json, datetime as dt
COINS=['BTC','ETH','SOL','XRP','DOGE','ADA','AVAX','LINK','LTC','DOT','SUI','XLM']
MM=0.005; H=24; LEVS=[2,3,5,10,20,25,50,100]
def ts(y,m,d,h=0): return int(dt.datetime(y,m,d,h,tzinfo=dt.timezone.utc).timestamp())
OCT=(ts(2026,10,1),ts(2026,11,1)); NOV=(ts(2026,11,1),ts(2026,11,28,12))  # entries need 24h after; data ends Nov 29 12:00
def load(c): return json.load(open(f'{c}.json'))  # [t, low, high, open, close, vol]
def liq_px(E,L,side): return E*(1-1/L+MM) if side=='L' else E*(1+1/L-MM)
def first_liq(rows,i,L,side):
    E=rows[i][4]; p=liq_px(E,L,side)
    for k in range(1,H+1):
        b=rows[i+k]
        if (side=='L' and b[1]<=p) or (side=='S' and b[2]>=p): return k
    return None
def entries(rows,win): return [i for i,r in enumerate(rows) if win[0]<=r[0]<win[1] and i+H<len(rows)]
def ceiling(rows,idx,side):
    best=1.0; L=1.1
    while L<=125:
        n=sum(1 for i in idx if first_liq(rows,i,L,side))
        if n/len(idx)<=0.01: best=L
        else: break
        L=round(L+0.1,1)
    return best
R={}
for c in COINS:
    rows=load(c); r={}
    for name,win in (('oct',OCT),('nov',NOV)):
        idx=entries(rows,win); d={'n':len(idx)}
        for side in 'LS':
            d[side]={L:round(100*sum(1 for i in idx if first_liq(rows,i,L,side))/len(idx),1) for L in LEVS}
            d['ceil_'+side]=ceiling(rows,idx,side)
        # right but liquidated: long ends up after 24h but 10x long liquidated first
        for L in (10,20):
            rl=[i for i in idx if rows[i+H][4]>rows[i][4]]
            d[f'right_liq_long_{L}']=(sum(1 for i in rl if first_liq(rows,i,L,'L')), len(rl))
            rs=[i for i in idx if rows[i+H][4]<rows[i][4]]
            d[f'right_liq_short_{L}']=(sum(1 for i in rs if first_liq(rows,i,L,'S')), len(rs))
        r[name]=d
    # monthly moves
    def price_at(t):
        for x in rows:
            if x[0]>=t: return x[3]
    oct_open=price_at(OCT[0]); nov_open=price_at(NOV[0]); last=rows[-1][4]
    nov=[x for x in rows if NOV[0]<=x[0]<ts(2026,11,29,12)]
    lo=min(nov,key=lambda x:x[1]); hi=max(nov,key=lambda x:x[2])
    # worst 1h drop (open->low) and worst 24h drop (close->min low next 24)
    w1=min(nov,key=lambda x:(x[1]/x[3]-1))
    r['move']={'oct':round((nov_open/oct_open-1)*100,1),'nov_to_date':round((last/nov_open-1)*100,1),'nov_open':nov_open,'last':last,
      'nov_low':lo[1],'nov_low_at':dt.datetime.utcfromtimestamp(lo[0]).strftime('%b %d %H:00'),'nov_high':hi[2],'nov_high_at':dt.datetime.utcfromtimestamp(hi[0]).strftime('%b %d %H:00'),
      'high_to_low':round((lo[1]/hi[2]-1)*100,1) if lo[0]>hi[0] else None,
      'worst_hour':round((w1[1]/w1[3]-1)*100,2),'worst_hour_at':dt.datetime.utcfromtimestamp(w1[0]).strftime('%b %d %H:00')}
    R[c]=r
    print(c, 'ceil 1d long oct',r['oct']['ceil_L'],'nov',r['nov']['ceil_L'],'| 10x long liq oct',r['oct']['L'][10],'nov',r['nov']['L'][10],'| move',r['move'])
json.dump(R,open('results.json','w'),indent=1)
