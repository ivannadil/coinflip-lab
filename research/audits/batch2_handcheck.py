"""Hand check of the first three trades per card, from raw CSV rows with plain floats (no pandas)."""
import csv, gzip, statistics, datetime as dt
ROOT='/Users/ishanv/coinflip-lab'
def rows(sym):
    out={}
    with gzip.open(f'{ROOT}/data/cache/daily/{sym}.csv.gz','rt') as f:
        for r in csv.DictReader(f):
            if r['date']<='2021-12-31':
                out[r['date']]={k:float(v) for k,v in r.items() if k!='date' and v!=''}
    return out
SPY=rows('SPY'); CAL=sorted(SPY); IRX=rows('_IRX')
def rf(d):  # ffill IRX
    ks=[k for k in IRX if k<=d]; return max(0.0, IRX[max(ks)]['close']/100)
def aopen(r): return r['open']*r['adj_close']/r['close']
def nxt(d): return CAL[CAL.index(d)+1]
def prv(d): return CAL[CAL.index(d)-1]
def acc(d):  # accrual for night[d]
    p=prv(d); days=(dt.date.fromisoformat(d)-dt.date.fromisoformat(p)).days
    return rf(p)*days/360
def night(R,d): return aopen(R[d])/R[prv(d)]['adj_close']-1
def day(R,d): return R[d]['adj_close']/aopen(R[d])-1
C=1.5e-4
print('=== H018: band check + trades')
for sym,entry,exitd in [('XLF','1999-02-09','1999-02-11'),('XLU','1999-03-02','1999-03-05'),('XLU','1999-03-23','1999-04-08')]:
    R=rows(sym); cal=[d for d in CAL if d>='1998-12-22']
    def band(d):
        i=cal.index(d); w=[R[x]['adj_close'] for x in cal[i-19:i+1]]
        m=sum(w)/20; s=statistics.pstdev(w); return m, m-2*s
    m,l=band(entry); print(sym,'entry',entry,'close',round(R[entry]['adj_close'],4),'L',round(l,4),'below',R[entry]['adj_close']<l)
    pm,pl=band(prv(entry)); print('   prev day close',round(R[prv(entry)]['adj_close'],4),'L',round(pl,4))
    # days between entry and exit: all close < M ; exit close >= M
    d=nxt(entry); g=1.0
    while True:
        g*=(1+night(R,d)-acc(d))*(1+day(R,d))
        m,_=band(d); st='EXIT' if R[d]['adj_close']>=m else 'stay'
        if d==exitd or st=='EXIT':
            print('   exit',d,st,'close',round(R[d]['adj_close'],4),'M',round(m,4)); break
        d=nxt(d)
    print('   gross',g-1,'net',g-1-2*C, ' simple price ratio',R[exitd]['adj_close']/R[entry]['adj_close']-1)
print('=== H020')
cal=CAL
for t in cal[20:]:
    i=cal.index(t)
    med=statistics.median([SPY[x]['volume'] for x in cal[i-20:i]])
    if SPY[t]['adj_close']<SPY[cal[i-1]]['adj_close'] and SPY[t]['volume']/med>1.5:
        s=nxt(t); g=day(SPY,s)
        print('signal',t,'vol',SPY[t]['volume'],'median',med,'ratio',round(SPY[t]['volume']/med,3),'-> day',s,'gross',g,'net',g-2*C)
        if t>'1993-03-22': break
print('=== H022 first trades (Sep 2005 entries)')
syms=['SPY','EFA','EEM','IEF','GLD']; cal=[d for d in CAL if d>='2004-11-18']
me=[d for i,d in enumerate(cal) if i==len(cal)-1 or cal[i+1][:7]!=d[:7]]
for s in syms:
    R=rows(s); closes=[R[d]['adj_close'] for d in me]
    for j in range(9,len(me)):
        a=sum(closes[j-9:j+1])/10
        if closes[j]>a:
            print(s,'first on at month-end',me[j],'(month-end #',j+1,') close',round(closes[j],4),'avg',round(a,4)); break
for s,exit_me in [('EEM','2006-09-29'),('EFA','2007-12-31'),('GLD','2006-09-29')]:
    R=rows(s); i0=me.index('2005-08-31'); i1=me.index(exit_me)
    j=me.index(exit_me); closes=[R[d]['adj_close'] for d in me]; a=sum(closes[j-9:j+1])/10
    print(s,'off at',exit_me,'close',round(closes[j],4),'avg',round(a,4))
    # held from open of first session of Sep 2005 to open of first session after exit_me
    o=nxt('2005-08-31'); e=nxt(exit_me)
    g=1+day(R,o); d=nxt(o)
    while True:
        g*=1+night(R,d)-acc(d)
        if d==e: break
        g*=1+day(R,d); d=nxt(d)
    print('   ',s,'buy open',o,'sell open',e,'gross',g-1,'net',g-1-2*C,' price ratio',aopen(R[e])/aopen(R[o])-1)
print('=== H013')
rel=[r for r in csv.DictReader(open(f'{ROOT}/data/reference/macro_release_dates.csv')) if r['date']<='2021-12-31' and r['report'] in('CPI','EMPSIT') and r['scheduled']!='0']
for r in rel[:3]:
    d=r['date']; g=(1+night(SPY,d)-acc(d))*(1+day(SPY,d))-1
    print(r['report'],d,'buy close',prv(d),SPY[prv(d)]['adj_close'],'sell close',SPY[d]['adj_close'],'rf',rf(prv(d)),'acc',acc(d),'gross',g,'net',g-2*C)
