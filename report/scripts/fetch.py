"""Re-download price history into report/data (overwrites the 2026-12-01 snapshot).
Yahoo keeps 4h candles for only ~730 days, so a fresh download loses the oldest 4h months."""
from pathlib import Path

import yfinance as yf

DATA = Path(__file__).resolve().parents[1] / 'data'
TICKERS = {'IWDA': 'IWDA.AS', 'VWCE': 'VWCE.DE'}

for name, t in TICKERS.items():
    d = yf.download(t, start='2021-06-01', interval='1d', auto_adjust=False, progress=False, multi_level_index=False)
    d.to_csv(DATA / f'{name}_1d.csv')
    h = yf.download(t, period='730d', interval='4h', auto_adjust=False, progress=False, multi_level_index=False)
    h.to_csv(DATA / f'{name}_4h.csv')
    print(name, '1d', d.index.min().date(), '->', d.index.max().date(), '| 4h', h.index.min(), '->', h.index.max())
