"""Monthly leverage study (generalised from nov2026_fetch/analyze/verify, Dec 9 2026 for the Dec 31 run).
usage: python3 month_study.py fetch|analyze|verify|stats|robust YYYY-MM END_UTC(YYYY-MM-DDTHH) [datadir]
Compares month M (entries from M-1 to END-24h) with the previous full month. Coinbase 1h candles, 12 coins,
isolated margin, 0.5% maintenance margin, liquidated = liquidation price hit within the next 24 hourly candles."""
import json, sys, os, time, datetime as dt, urllib.request
COINS=['BTC','ETH','SOL','XRP','DOGE','ADA','AVAX','LINK','LTC','DOT','SUI','XLM']
MM=0.005; H=24; LEVS=[2,3,5,10,20,25,50,100]
UTC=dt.timezone.utc
cmd, month, end_s = sys.argv[1], sys.argv[2], sys.argv[3]
D=sys.argv[4] if len(sys.argv)>4 else '.'
y,m=map(int,month.split('-'))
M0=dt.datetime(y,m,1,tzinfo=UTC); P0=dt.datetime(y-1 if m==1 else y,12 if m==1 else m-1,1,tzinfo=UTC)
END=dt.datetime.strptime(end_s,'%Y-%m-%dT%H').replace(tzinfo=UTC)
NEXT=dt.datetime(y+1 if m==12 else y,1 if m==12 else m+1,1,tzinfo=UTC)
CUR_END=min(END-dt.timedelta(hours=H),NEXT)       # entries need 24h after them
ts=lambda d:int(d.timestamp())
PREV=(ts(P0),ts(M0)); CUR=(ts(M0),ts(CUR_END))
def path(c): return os.path.join(D,f'{c}.json')

if cmd=='fetch':
    os.makedirs(D,exist_ok=True)
    start=P0-dt.timedelta(days=6)
    for c in COINS:
        out={}; t=start
        while t<END:
            t2=min(t+dt.timedelta(hours=300),END)
            u=f'https://api.exchange.coinbase.com/products/{c}-USD/candles?granularity=3600&start={t:%Y-%m-%dT%H:%M:%SZ}&end={t2:%Y-%m-%dT%H:%M:%SZ}'
            a=[]
            for _ in range(4):
                try: a=json.load(urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'schq-research'}),timeout=30)); break
                except Exception: time.sleep(2)
            for x in a: out[x[0]]=x
            t=t2; time.sleep(0.35)
        rows=[out[k] for k in sorted(out) if k<ts(END)]
        gaps=sum(1 for a,b in zip(rows,rows[1:]) if b[0]-a[0]!=3600)
        json.dump(rows,open(path(c),'w'))
        print(c,len(rows),'gaps',gaps,dt.datetime.fromtimestamp(rows[0][0],UTC),dt.datetime.fromtimestamp(rows[-1][0],UTC))

elif cmd=='analyze':
    def liq_px(E,L,s): return E*(1-1/L+MM) if s=='L' else E*(1+1/L-MM)
    # 2026-12-24 audit: the window is by time, not by row count, so a missing candle (Coinbase sent none for Dec 19,
    # 17:00 UTC) never stretches a "24-hour" window to 25 hours. Window = candles starting after the entry candle and
    # up to 24 hours after it; "24 hours later" = the close of the candle 24 hours on (or the last one before it).
    WIN={}; KEEP={}   # KEEP holds each rows list so its id() is never reused for another coin
    def win(rows,i):
        KEEP.setdefault(id(rows),rows)
        if (id(rows),i) not in WIN:
            j=i
            while j+1<len(rows) and rows[j+1][0]<=rows[i][0]+H*3600: j+=1
            WIN[(id(rows),i)]=j
        return WIN[(id(rows),i)]
    def first_liq(rows,i,L,s):
        p=liq_px(rows[i][4],L,s)
        for k in range(i+1,win(rows,i)+1):
            b=rows[k]
            if (s=='L' and b[1]<=p) or (s=='S' and b[2]>=p): return k-i
    def later(rows,i): return rows[win(rows,i)][4]
    def entries(rows,w): return [i for i,r in enumerate(rows) if w[0]<=r[0]<w[1] and r[0]+H*3600<=rows[-1][0]]
    def ceiling(rows,idx,s):
        best=1.0; L=1.1
        while L<=125:
            if sum(1 for i in idx if first_liq(rows,i,L,s))/len(idx)<=0.01: best=L
            else: break
            L=round(L+0.1,1)
        return best
    R={'_meta':{'month':month,'prev':P0.strftime('%Y-%m'),'end':END.isoformat(),'cur_entries_to':CUR_END.isoformat(),'mm':MM,'h':H}}
    for c in COINS:
        rows=json.load(open(path(c))); r={}
        for name,w in (('prev',PREV),('cur',CUR)):
            idx=entries(rows,w); d={'n':len(idx)}
            for s in 'LS':
                cnt={L:sum(1 for i in idx if first_liq(rows,i,L,s)) for L in LEVS}
                d[s]={L:round(100*cnt[L]/len(idx),1) for L in LEVS}
                d['cnt_'+s]=cnt   # review fix Dec 24: exact counts, so averages and chart labels are not rounded twice
                d['ceil_'+s]=ceiling(rows,idx,s)
            for L in (10,20):
                rl=[i for i in idx if later(rows,i)>rows[i][4]]; rs=[i for i in idx if later(rows,i)<rows[i][4]]
                d[f'right_liq_long_{L}']=(sum(1 for i in rl if first_liq(rows,i,L,'L')),len(rl))
                d[f'right_liq_short_{L}']=(sum(1 for i in rs if first_liq(rows,i,L,'S')),len(rs))
            r[name]=d
        po=next(x[3] for x in rows if x[0]>=PREV[0]); co=next(x[3] for x in rows if x[0]>=CUR[0]); last=rows[-1][4]
        cur=[x for x in rows if CUR[0]<=x[0]<ts(END)]
        lo=min(cur,key=lambda x:x[1]); hi=max(cur,key=lambda x:x[2]); w1=min(cur,key=lambda x:x[1]/x[3]-1)
        f=lambda t:dt.datetime.fromtimestamp(t,UTC).strftime('%b %d %H:00')
        r['move']={'prev':round((co/po-1)*100,1),'cur_to_date':round((last/co-1)*100,1),'cur_open':co,'last':last,
          'cur_low':lo[1],'cur_low_at':f(lo[0]),'cur_high':hi[2],'cur_high_at':f(hi[0]),
          'high_to_low':round((lo[1]/hi[2]-1)*100,1) if lo[0]>hi[0] else None,
          'worst_hour':round((w1[1]/w1[3]-1)*100,2),'worst_hour_at':f(w1[0])}
        R[c]=r
        print(c,'ceil 1d long prev',r['prev']['ceil_L'],'cur',r['cur']['ceil_L'],'| 10x/20x long liq prev',r['prev']['L'][10],r['prev']['L'][20],'cur',r['cur']['L'][10],r['cur']['L'][20],'| to date',r['move']['cur_to_date'],'%')
    json.dump(R,open(os.path.join(D,'results.json'),'w'),indent=1)

elif cmd=='stats':   # 2026-12-24: the extra numbers the monthly page uses (same definitions as nov2026_verify.py)
    import numpy as np
    out={}
    # calendar hours only: November = Nov 1-30, December = Dec 1 to the end of the data (audit fix Dec 24)
    for name,(lo,hi) in (('prev',PREV),('cur',(CUR[0],ts(END)))):
        M={}
        for c in COINS:
            a=np.array(json.load(open(path(c))),dtype=float); s=(a[:,0]>=lo)&(a[:,0]<hi); M[c]=dict(zip(a[s,0],a[s,4]/a[s,3]-1))
        # audit fix Dec 24: align the coins by hour (a candle missing on one coin must not shift the others)
        common=sorted(set.intersection(*[set(v) for v in M.values()]))
        X=np.array([[M[c][t] for t in common] for c in COINS]); cc=np.corrcoef(X); iu=np.triu_indices(len(X),1)
        b=np.array(list(M['BTC'].values())); n=len(b)
        out[name]={'pair_corr':round(float(cc[iu].mean()),2),'btc_rms_pct':round(float(100*np.sqrt((b**2).mean())),2),'btc_hours_15':int((abs(b)>=0.015).sum()),'hours':int(n)}
    R=json.load(open(os.path.join(D,'results.json')))
    from collections import Counter
    out['same_low']=Counter(R[c]['move']['cur_low_at'] for c in COINS).most_common(1)[0]
    out['same_high']=Counter(R[c]['move']['cur_high_at'] for c in COINS).most_common(1)[0]
    P={}
    for c in COINS:
        rows=[x for x in json.load(open(path(c))) if CUR[0]<=x[0]<ts(END)]
        # by time (audit fix Dec 24): the close every 6 hours from Dec 1, the last known close if a candle is missing
        o=rows[0][3]; byt={x[0]:x[4] for x in rows}; last=o; P[c]=[]
        for t in range(CUR[0]+5*3600,ts(END),6*3600):
            last=byt.get(t,last); P[c].append(round((last/o-1)*100,2))
        P[c].append(round((rows[-1][4]/o-1)*100,2))   # review fix Dec 24: the line ends at the last close, like the text
    json.dump({'stats':out,'paths':P},open(os.path.join(D,'stats.json'),'w'),indent=1)
    print(json.dumps(out))

elif cmd=='robust':   # Dec 31: how sure are the headline numbers? (1) day-block bootstrap ranges, (2) a second exchange
    # Entries overlap (one bad day liquidates many entries), so we resample blocks of whole UTC days of entries, not single hours.
    # Each entry keeps its own liquidated yes/no from the same rule as 'analyze'. Fixed seed, so the run is repeatable.
    import numpy as np
    rng=np.random.default_rng(20261231); B=4000; BLK=3
    def flags(a,lo,hi,L,s):
        t=a[:,0]; idx=np.where((t>=lo)&(t<hi)&(t+24*3600<=t[-1]))[0]; E=a[idx,4]
        w=[(t>t[i])&(t<=t[i]+24*3600) for i in idx]
        f=(np.array([a[m,1].min() for m in w])<=E*(1-1/L+MM)) if s=='L' else (np.array([a[m,2].max() for m in w])>=E*(1+1/L-MM))
        return (t[idx]//86400).astype(int), f.astype(float)
    def boot(groups):   # groups: list of (day ids, flags) per coin; returns the resampled mean rate across coins, in %
        out=np.empty(B)
        days=sorted(set(np.concatenate([g[0] for g in groups]).tolist())); di={d:k for k,d in enumerate(days)}
        S=np.zeros((len(groups),len(days))); N=np.zeros((len(groups),len(days)))
        for j,(d,f) in enumerate(groups):
            np.add.at(S[j],[di[x] for x in d],f); np.add.at(N[j],[di[x] for x in d],1)
        # Dec 31 review fix: a 24-hour window crosses into the next day, so single days are not independent.
        # Moving blocks of BLK consecutive days (circular), drawn until the month is filled again.
        nd=len(days); nb=-(-nd//BLK)
        for b in range(B):
            st=rng.integers(0,nd,nb); pick=((st[:,None]+np.arange(BLK)[None,:])%nd).ravel()[:nd]
            s=S[:,pick].sum(1); n=N[:,pick].sum(1)
            out[b]=100*np.mean(s/np.maximum(n,1))
        return out
    A={c:np.array(json.load(open(path(c))),dtype=float) for c in COINS}
    rb={}
    for key,coins,L in (('btc10',['BTC'],10),('btc5',['BTC'],5),('avg10',COINS,10),('avg5',COINS,5)):
        res={}
        for name,(lo,hi) in (('prev',PREV),('cur',CUR)):
            g=[flags(A[c],lo,hi,L,'L') for c in coins]
            pt=100*np.mean([f.mean() for _,f in g]); bs=boot(g)
            res[name]={'pt':round(float(pt),1),'lo':round(float(np.percentile(bs,2.5)),1),'hi':round(float(np.percentile(bs,97.5)),1),'bs':bs}
        diff=res['cur']['bs']-res['prev']['bs']
        rb[key]={n:{k:v for k,v in res[n].items() if k!='bs'} for n in res}
        rb[key]['p_not_higher']=round(float((diff<=0).mean()),4)   # share of resamples where December was not worse
        rb[key]['block_days']=BLK
        if key=='btc10':   # which entry days the liquidations came from (the page names them)
            for name,(lo,hi) in (('prev',PREV),('cur',CUR)):
                d,f=flags(A['BTC'],lo,hi,10,'L'); dd=sorted(set(int(x) for x,y in zip(d,f) if y))
                rb[key][name]['liq_days']=[dt.datetime.fromtimestamp(x*86400,UTC).strftime('%Y-%m-%d') for x in dd]
                rb[key][name]['liq_n']=int(f.sum())
        print(key,rb[key])
    # (2) Bitcoin on Bitstamp, same rule, same hours
    bs_out={}; t=ts(P0-dt.timedelta(days=6))
    while t<ts(END):
        u=f'https://www.bitstamp.net/api/v2/ohlc/btcusd/?step=3600&limit=1000&start={t}'
        for _ in range(4):
            try: a=json.load(urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'schq-research'}),timeout=30)); break
            except Exception: time.sleep(2); a=None
        rows=(a or {}).get('data',{}).get('ohlc',[])
        if not rows: break
        for r in rows:
            k=int(r['timestamp'])
            if k<ts(END): bs_out[k]=[k,float(r['low']),float(r['high']),float(r['open']),float(r['close'])]
        t=int(rows[-1]['timestamp'])+3600; time.sleep(0.3)
    X=np.array([bs_out[k] for k in sorted(bs_out)],dtype=float); cb=A['BTC']; cross={}
    for name,(lo,hi) in (('prev',PREV),('cur',CUR)):
        for L in (5,10,20):
            _,f1=flags(cb,lo,hi,L,'L'); _,f2=flags(X,lo,hi,L,'L')
            cross[f'{name}_{L}']={'coinbase':round(float(100*f1.mean()),1),'bitstamp':round(float(100*f2.mean()),1),'n_cb':int(len(f1)),'n_bs':int(len(f2))}
    rb['bitstamp']=cross; print('bitstamp',cross)
    json.dump(rb,open(os.path.join(D,'robust.json'),'w'),indent=1)

elif cmd=='verify':   # independent numpy re-check
    import numpy as np
    R=json.load(open(os.path.join(D,'results.json'))); bad=0
    def rate(a,lo,hi,L,s):
        t=a[:,0]; idx=np.where((t>=lo)&(t<hi)&(t+24*3600<=t[-1]))[0]; E=a[idx,4]
        w=[(t>t[i])&(t<=t[i]+24*3600) for i in idx]
        if s=='L': return 100*(np.array([a[m,1].min() for m in w])<=E*(1-1/L+MM)).mean()
        return 100*(np.array([a[m,2].max() for m in w])>=E*(1+1/L-MM)).mean()
    for c in COINS:
        a=np.array(json.load(open(path(c))),dtype=float)
        for name,(lo,hi) in (('prev',PREV),('cur',CUR)):
            for s in 'LS':
                for L in LEVS:
                    v=round(rate(a,lo,hi,L,s),1)
                    if abs(v-R[c][name][s][str(L)])>0.05: bad+=1; print('MISMATCH',c,name,s,L,v,R[c][name][s][str(L)])
    M={}
    # Dec 28: same calendar hours and the same by-time alignment as the stats step (was by row, so it printed 0.78 vs 0.80)
    for name,(lo,hi) in (('prev',PREV),('cur',(CUR[0],ts(END)))):
        M={}
        for c in COINS:
            a=np.array(json.load(open(path(c))),dtype=float); s=(a[:,0]>=lo)&(a[:,0]<hi); M[c]=dict(zip(a[s,0],a[s,4]/a[s,3]-1))
        common=sorted(set.intersection(*[set(v) for v in M.values()]))
        X=np.array([[M[c][t] for t in common] for c in COINS]); cc=np.corrcoef(X); iu=np.triu_indices(len(X),1); b=np.array(list(M['BTC'].values()))
        print(name,'pair corr %.2f'%cc[iu].mean(),'BTC hourly rms %.2f%%'%(100*np.sqrt((b**2).mean())),'BTC hours >=1.5%:',int((abs(b)>=0.015).sum()))
    print('verify mismatches:',bad)
