"""Bottom investor vs consistent investor, monthly DCA backtest.

Consistent: buys at the close of the first trading day of each month.
Bottom:     buys at the close of the first day in the month the WVF 'bottom' flag fires;
            if none fires, buys at the close of the last trading day of the month.
Dec 2026:   both buy today (latest price), per the user's instruction.
Each month invests EUR 1000; fractional units; no fees; idle cash earns 0.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # repo root
from williams_vix_fix import williams_vix_fix  # the repo's exact indicator

REPORT = Path(__file__).resolve().parents[1]
DATA = REPORT / 'data'
AMOUNT = 1000.0
START, END = '2022-01-01', '2026-12-31'
TODAY = pd.Timestamp('2026-12-01')


def load_daily(name):
    d = pd.read_csv(DATA / f'{name}_1d.csv', index_col=0, parse_dates=True)
    return d[['Open', 'High', 'Low', 'Close']]


def daily_signal_from_daily(d):
    return williams_vix_fix(d)['bottom'].astype(bool)


def daily_signal_from_4h(name):
    """Replicates the bot: at 22:00 it reads the last 4h candle of the day."""
    h = pd.read_csv(DATA / f'{name}_4h.csv', index_col=0)
    h.index = pd.to_datetime(h.index, utc=True).tz_convert('Europe/Amsterdam')
    ind = williams_vix_fix(h[['Open', 'High', 'Low', 'Close']])
    ind = ind.dropna(subset=['rangeHigh'])  # drop warm-up bars
    last = ind.groupby(ind.index.date).last()
    last.index = pd.to_datetime(last.index)
    return last['bottom'].astype(bool)


def pick_dates(d, signal, fill='close'):
    """Return one row per month: consistent date/price, bottom date/price."""
    rows = []
    px = d.loc[START:END]
    for month, g in px.groupby(px.index.to_period('M')):
        first, last = g.index[0], g.index[-1]
        if month == TODAY.to_period('M'):
            today = g.index[-1]
            rows.append(dict(month=str(month), c_date=today, c_px=g.Close.iloc[-1],
                             b_date=today, b_px=g.Close.iloc[-1], b_reason='today'))
            continue
        sig = signal.reindex(g.index)
        if sig.isna().all():
            rows.append(dict(month=str(month), c_date=first, c_px=g.Close.iloc[0],
                             b_date=None, b_px=np.nan, b_reason='no-data'))
            continue
        hits = sig[sig.fillna(False)].index
        if len(hits):
            bdate, reason = hits[0], 'signal'
        else:
            bdate, reason = last, 'month-end'
        if fill == 'next_open' and reason == 'signal':
            nxt = d.index[d.index.get_loc(bdate) + 1]
            bpx = d.loc[nxt, 'Open']
        else:
            bpx = d.loc[bdate, 'Close']
        rows.append(dict(month=str(month), c_date=first, c_px=g.Close.iloc[0],
                         b_date=bdate, b_px=bpx, b_reason=reason))
    m = pd.DataFrame(rows)
    m['c_units'] = AMOUNT / m.c_px
    m['b_units'] = AMOUNT / m.b_px
    m['edge_pct'] = (m.c_px / m.b_px - 1) * 100  # >0: bottom investor paid less
    return m


def yearly(m, d):
    m = m.dropna(subset=['b_px']).copy()
    m['year'] = m.month.str[:4].astype(int)
    out = []
    for y, g in m.groupby('year'):
        ye = d.loc[:f'{y}-12-31'].Close.iloc[-1]
        upto = m[m.year <= y]
        inv = AMOUNT * len(upto)
        cv, bv = upto.c_units.sum() * ye, upto.b_units.sum() * ye
        out.append(dict(
            year=y, months=len(g), signal_months=int((g.b_reason == 'signal').sum()),
            c_avg=AMOUNT * len(g) / g.c_units.sum(), b_avg=AMOUNT * len(g) / g.b_units.sum(),
            c_units=g.c_units.sum(), b_units=g.b_units.sum(),
            year_end_px=ye,
            c_year_value=g.c_units.sum() * ye, b_year_value=g.b_units.sum() * ye,
            invested_cum=inv, c_value_cum=cv, b_value_cum=bv,
            wins=int((g.edge_pct > 0).sum()), losses=int((g.edge_pct < 0).sum()),
        ))
    return pd.DataFrame(out)


def summarise(m, d):
    m = m.dropna(subset=['b_px'])
    final = d.Close.iloc[-1]
    inv = AMOUNT * len(m)
    cv, bv = m.c_units.sum() * final, m.b_units.sum() * final
    return dict(months=len(m), invested=inv, c_value=cv, b_value=bv,
                c_ret=(cv / inv - 1) * 100, b_ret=(bv / inv - 1) * 100,
                diff_eur=bv - cv, diff_pct=(bv / cv - 1) * 100,
                c_avg=inv / m.c_units.sum(), b_avg=inv / m.b_units.sum(),
                signal_months=int((m.b_reason == 'signal').sum()),
                wins=int((m.edge_pct > 0).sum()), losses=int((m.edge_pct < 0).sum()),
                ties=int((m.edge_pct == 0).sum()), final_px=final)


def baselines(d):
    """Context: always-last-day, and the average over every possible buy day."""
    px = d.loc[START:'2026-11-30']
    g = px.groupby(px.index.to_period('M')).Close
    first, last, mean = g.first(), g.last(), g.mean()
    return dict(last_vs_first_pct=float(((first / last) - 1).mean() * 100),
                anyday_vs_first_pct=float(((first / mean) - 1).mean() * 100))


results = {}
for name in ['IWDA', 'VWCE']:
    d = load_daily(name)
    res = {}
    for label, sig, fill in [('daily', daily_signal_from_daily(d), 'close'),
                             ('daily_next_open', daily_signal_from_daily(d), 'next_open'),
                             ('4h', daily_signal_from_4h(name), 'close')]:
        m = pick_dates(d, sig, fill)
        if label == '4h':  # only months fully covered by 4h signals
            m = m[m.month >= '2024-04']
        res[label] = dict(monthly=m, yearly=yearly(m, d), total=summarise(m, d))
    res['baselines'] = baselines(d)
    results[name] = res

pd.set_option('display.width', 250, 'display.max_columns', 30, 'display.max_rows', 100)
for name, res in results.items():
    print(f'\n######## {name}  baselines(avg monthly edge vs first-day): {res["baselines"]}')
    for label in ['daily', 'daily_next_open', '4h']:
        r = res[label]
        print(f'--- {label}')
        print(r['yearly'].round(2).to_string(index=False))
        print({k: round(v, 2) if isinstance(v, float) else v for k, v in r['total'].items()})
    mm = res['daily']['monthly'][['month', 'c_date', 'c_px', 'b_date', 'b_px', 'b_reason', 'edge_pct']]
    print(mm.round(2).to_string(index=False))

# Compare daily-signal buy dates with 4h-signal buy dates
for name, res in results.items():
    a = res['daily']['monthly'].set_index('month')
    b = res['4h']['monthly'].set_index('month')
    j = a.add_suffix('_d').join(b.add_suffix('_4h'), how='inner')
    print(f'\n{name}: months 2024-04..: same buy date {(j.b_date_d == j.b_date_4h).sum()}/{len(j)}')
    print(j[['b_date_d', 'b_reason_d', 'edge_pct_d', 'b_date_4h', 'b_reason_4h', 'edge_pct_4h']].round(2).to_string())

# Export for the report
def jsonable(df):
    return json.loads(df.to_json(orient='records', date_format='iso'))

export = {}
for name, res in results.items():
    d = load_daily(name).loc['2021-12-01':]
    export[name] = {lbl: dict(monthly=jsonable(res[lbl]['monthly']), yearly=jsonable(res[lbl]['yearly']),
                              total=res[lbl]['total']) for lbl in ['daily', 'daily_next_open', '4h']}
    export[name]['baselines'] = res['baselines']
    export[name]['price'] = [[str(i.date()), round(float(v), 2)] for i, v in d.Close.items()]
(REPORT / 'results' / 'results.json').write_text(json.dumps(export, default=float))
