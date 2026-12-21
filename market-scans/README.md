# Market scans (NSE)

Scripts behind the daily Indian-market morning brief.

| Script | What it does |
|---|---|
| `scan.py` | Nifty 500 sector clusters ("where big money is going"), 10-day sector moves, and strongest charts |

```bash
pip install yfinance pandas
python3 market-scans/scan.py            # data cached in ./scan-data
```

Trading rules used with it (agreed 16 Dec 2026): one stock at a time, aim for +4-5% in about a week,
stop about -3% set as an OCO GTT on NSE the same day, exit after 5 trading sessions.
A 3-year backtest showed such 1-week trades are roughly a coin flip, so the stop matters more than the pick.

Research only, not SEBI-registered investment advice.
