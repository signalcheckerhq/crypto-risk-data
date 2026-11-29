# independent re-check with numpy, written separately from analyze.py
import json, numpy as np, datetime as dt
def T(y,m,d,h=0): return dt.datetime(y,m,d,h,tzinfo=dt.timezone.utc).timestamp()
def arr(c): a=np.array(json.load(open(f'{c}.json')),dtype=float); return a  # t,low,high,open,close,vol
def rate(a,lo,hi,L,side):
    t=a[:,0]; idx=np.where((t>=lo)&(t<hi))[0]; idx=idx[idx+24<len(a)]
    E=a[idx,4]
    if side=='L':
        p=E*(1-1/L+0.005); m=np.array([a[i+1:i+25,1].min() for i in idx]); hit=m<=p
    else:
        p=E*(1+1/L-0.005); m=np.array([a[i+1:i+25,2].max() for i in idx]); hit=m>=p
    return 100*hit.mean(), len(idx)
b=arr('BTC')
for L in (10,20,50):
    print('BTC',L,'oct %.1f'%rate(b,T(2026,10,1),T(2026,11,1),L,'L')[0],'nov %.1f'%rate(b,T(2026,11,1),T(2026,11,28,12),L,'L')[0])
# ceiling BTC nov
for lab,(lo,hi) in (('oct',(T(2026,10,1),T(2026,11,1))),('nov',(T(2026,11,1),T(2026,11,28,12)))):
    best=None
    for L in np.round(np.arange(1.1,40,0.1),1):
        if rate(b,lo,hi,L,'L')[0]<=1.0: best=L
        else: break
    print('BTC ceiling',lab,best)
# hourly vol + correlation
C=['BTC','ETH','SOL','XRP','DOGE','ADA','AVAX','LINK','LTC','DOT','SUI','XLM']
for lab,(lo,hi) in (('oct',(T(2026,10,1),T(2026,11,1))),('nov',(T(2026,11,1),T(2026,11,29)))):
    M=[]
    for c in C:
        a=arr(c); s=(a[:,0]>=lo)&(a[:,0]<hi); M.append(a[s,4]/a[s,3]-1)
    M=np.array(M); cc=np.corrcoef(M); iu=np.triu_indices(12,1)
    r=M[0]; print(lab,'pair corr %.2f'%cc[iu].mean(),'BTC rms %.2f%%'%(100*np.sqrt((r**2).mean())),'>=1.5%:',int((abs(r)>=0.015).sum()))
