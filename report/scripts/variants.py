"""Variants of the bottom investor vs the consistent (day-1) investor.
Each strategy yields a list of (date, euros) buys; all cash is invested by 2026-12-01."""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # repo root
from williams_vix_fix import williams_vix_fix

DATA = Path(__file__).resolve().parents[1] / 'data'
A = 1000.0
TODAY_M = pd.Period('2026-12', 'M')


def load(name):
    return pd.read_csv(DATA / f'{name}_1d.csv', index_col=0, parse_dates=True)[['Open', 'High', 'Low', 'Close']]


def sig_daily(d):
    return williams_vix_fix(d)['bottom'].astype(bool)


def sig_4h(name):
    h = pd.read_csv(DATA / f'{name}_4h.csv', index_col=0)
    h.index = pd.to_datetime(h.index, utc=True).tz_convert('Europe/Amsterdam')
    ind = williams_vix_fix(h[['Open', 'High', 'Low', 'Close']]).dropna(subset=['rangeHigh'])
    last = ind.groupby(ind.index.date).last()
    last.index = pd.to_datetime(last.index)
    return last['bottom'].astype(bool)


def months(d, start):
    px = d.loc[start:]
    return [(p, g.index) for p, g in px.groupby(px.index.to_period('M'))]


def value(d, buys):
    c = d.Close
    return sum(a / c[t] for t, a in buys) * c.iloc[-1]


def day1(d, sig, start):
    return [(ix[0], A) if p != TODAY_M else (ix[-1], A) for p, ix in months(d, start)]


def deadline(n, frac_day1=0.0):
    """frac_day1 of the money on day 1; the rest on the first signal within the first n
    trading days, else on trading day n (n=99 means month end)."""
    def f(d, sig, start):
        out = []
        for p, ix in months(d, start):
            if p == TODAY_M:
                out.append((ix[-1], A)); continue
            if frac_day1:
                out.append((ix[0], A * frac_day1))
            win = ix[:n]
            hits = [t for t in win if sig.get(t, False)]
            out.append((hits[0] if hits else win[-1], A * (1 - frac_day1)))
        return out
    return f


def carry(max_wait):
    """No signal -> cash rolls into next month; all cash goes in at the next signal.
    Forced buy at the end of the month once cash has waited max_wait months."""
    def f(d, sig, start):
        out, cash, waited = [], 0.0, 0
        for p, ix in months(d, start):
            cash += A
            if p == TODAY_M:
                out.append((ix[-1], cash)); break
            hits = [t for t in ix if sig.get(t, False)]
            if hits:
                out.append((hits[0], cash)); cash, waited = 0.0, 0
            else:
                waited += 1
                if waited >= max_wait:
                    out.append((ix[-1], cash)); cash, waited = 0.0, 0
        return out
    return f


def hindsight(d, sig, start):
    """Upper bound: the lowest close of every month (impossible in practice)."""
    return [(d.Close.loc[ix].idxmin() if p != TODAY_M else ix[-1], A) for p, ix in months(d, start)]


STRATS = {
    'Current rule (signal, else month end)': deadline(99),
    'Signal within 10 trading days, else day 10': deadline(10),
    'Signal within 5 trading days, else day 5': deadline(5),
    '50% day 1 + 50% current rule': deadline(99, 0.5),
    'Carry cash to next signal, force after 2 months': carry(2),
    'Carry cash to next signal, force after 3 months': carry(3),
    'Carry cash to next signal, never forced': carry(10**6),
    'Perfect hindsight: lowest close each month': hindsight,
}

def main():
    rows = []
    for name in ['IWDA', 'VWCE']:
        d = load(name)
        for src, sig, start in [('daily 2022-26', sig_daily(d), '2022-01-01'), ('4h Apr24-26', sig_4h(name), '2024-04-01')]:
            base = value(d, day1(d, sig, start))
            for label, fn in STRATS.items():
                v = value(d, fn(d, sig, start))
                rows.append(dict(fund=name, signal=src, strategy=label, gap_eur=round(v - base), gap_pct=round((v / base - 1) * 100, 2)))
    df = pd.DataFrame(rows)
    pd.set_option('display.width', 200)
    print(df.pivot_table(index='strategy', columns=['fund', 'signal'], values='gap_pct', sort=False).to_string())
    print(df.pivot_table(index='strategy', columns=['fund', 'signal'], values='gap_eur', sort=False).to_string())


if __name__ == '__main__':
    main()
