"""Daily NSE scan used by the morning brief.

Downloads the Nifty 500 list from NSE archives, pulls 1 year of daily bars
from Yahoo Finance, and prints:
  * sector clusters: industries where 3+ liquid stocks had 2x normal volume
    and a +3% move on the same day (last 10 sessions)
  * 10-day median move by sector
  * strongest charts: stacked moving averages, within 5% of the 52-week high,
    RSI 55-72, under 15% above the 50-day average

If Yahoo's latest daily bar is still empty (common early in the morning), it
is rebuilt from 5-minute bars.

Usage:  pip install yfinance pandas
        python3 market-scans/scan.py [data_dir]     (default: ./scan-data)
Research only, not investment advice.
"""
import os, sys, urllib.request
DATA = sys.argv[1] if len(sys.argv) > 1 else "scan-data"
os.makedirs(DATA, exist_ok=True)
LIST = os.path.join(DATA, "n500.csv")
if not os.path.exists(LIST):
    req = urllib.request.Request(
        "https://nsearchives.nseindia.com/content/indices/ind_nifty500list.csv",
        headers={"User-Agent": "Mozilla/5.0"})  # NSE rejects long user agents
    with urllib.request.urlopen(req, timeout=60) as r, open(LIST, "wb") as f:
        f.write(r.read())
import pandas as pd, numpy as np, yfinance as yf, time
u=pd.read_csv(LIST); ind=dict(zip(u.Symbol+".NS",u.Industry)); tick=list(ind)
out=[]
for i in range(0,len(tick),125):
    out.append(yf.download(tick[i:i+125],period="1y",progress=False,threads=True,auto_adjust=False,group_by="column")); time.sleep(1)
D=pd.concat(out,axis=1)
c=D.xs("Close",axis=1,level=0)
if c.iloc[-1].notna().mean()<0.5:
    last=c.index[-1]; parts=[]
    for i in range(0,len(tick),125):
        parts.append(yf.download(tick[i:i+125],period="5d",interval="5m",progress=False,threads=True,auto_adjust=False,group_by="column")); time.sleep(1)
    I=pd.concat(parts,axis=1); I.index=I.index.tz_convert("Asia/Kolkata"); I=I[I.index.date==last.date()]
    for f,fn in [("Open",lambda s:s.bfill().iloc[0]),("High",lambda s:s.max()),("Low",lambda s:s.min()),("Close",lambda s:s.ffill().iloc[-1]),("Volume",lambda s:s.sum())]:
        v=fn(I.xs(f,axis=1,level=0))
        for t,val in v.items(): D.loc[last,(f,t)]=val
    print("rebuilt last row",last.date())
g=lambda f: D.xs(f,axis=1,level=0).loc[:,lambda x:~x.columns.duplicated()]
C,H,L,V=g("Close"),g("High"),g("Low"),g("Volume")
r=C.pct_change(); vx=V/V.rolling(50).mean().shift(1); turn=(C*V).rolling(20).mean()/1e7
liq=(turn>=20)&(C>=50); surge=(vx>=2)&(r>=0.03)&liq
indS=pd.Series(ind)
print("Data to",C.index[-1].date())
print("\nCLUSTERS (3+ stocks, 2x vol & +3%), last 10 sessions")
for d in C.index[-10:]:
    s=surge.loc[d]; cnt=indS[s[s].index].value_counts(); cnt=cnt[cnt>=3]
    print(" ",d.strftime("%a %d-%b"),"|",", ".join(f"{k} {v}" for k,v in cnt.items()) or "-")
m10=C.iloc[-1]/C.iloc[-11]-1
sec=pd.DataFrame({"move10":m10,"ind":indS}).loc[liq.iloc[-1].reindex(m10.index).fillna(False).astype(bool)].groupby("ind").move10.median().sort_values(ascending=False)*100
print("\n10-day median move by sector (top 6):"); print(sec.round(2).head(6).to_string())
def rsi(c,n=14):
    d=c.diff();a=d.clip(lower=0).ewm(alpha=1/n).mean();b=(-d.clip(upper=0)).ewm(alpha=1/n).mean();return 100-100/(1+a/b)
R=rsi(C); m20,m50,m200=(C.rolling(n).mean() for n in (20,50,200))
atr=(pd.concat([H-L,(H-C.shift()).abs(),(L-C.shift()).abs()]).groupby(level=0).max()).rolling(14).mean()
x=pd.DataFrame({"px":C.iloc[-1],"rsi":R.iloc[-1],"vs20":C.iloc[-1]/m20.iloc[-1]-1,"vs50":C.iloc[-1]/m50.iloc[-1]-1,"hi52":C.iloc[-1]/C.iloc[-250:].max()-1,
 "r1m":C.iloc[-1]/C.iloc[-22]-1,"upvol":(V.iloc[-20:]*(C.diff().iloc[-20:]>0)).sum()/V.iloc[-20:].sum(),"vx5":V.iloc[-5:].mean()/V.iloc[-55:-5].mean(),
 "atrp":atr.iloc[-1]/C.iloc[-1],"turn":turn.iloc[-1],"ok":(C.iloc[-1]>m20.iloc[-1])&(m20.iloc[-1]>m50.iloc[-1])&(m50.iloc[-1]>m200.iloc[-1]),"ind":indS})
A=x[(x.turn>=20)&(x.px>=50)&x.ok&(x.hi52>=-0.05)&x.rsi.between(55,72)&(x.vs50<0.15)]
A=A.assign(score=A.r1m.rank(pct=True)+A.upvol.rank(pct=True)+A.vx5.rank(pct=True))
pd.set_option("display.width",220)
print("\nSTRONGEST CHARTS"); print(A.sort_values("score",ascending=False).head(12).drop(columns=["ok","score"]).round(3).to_string())
x.to_pickle(os.path.join(DATA, "charts_now.pkl"))
