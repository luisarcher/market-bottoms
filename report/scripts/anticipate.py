"""Anticipation investor: buys each month on day 1, except a month already prepaid.
On the first bottom signal in month m, month m+1's EUR 1000 is bought that day (needs a one-month cash buffer).

Compared with:
  consistent      day 1 of every month
  always-ahead    the buffer invested for good: month m+1 always bought on day 1 of month m
  random-prepay   same months prepaid as the signal investor, but on a random day (Monte Carlo):
                  isolates whether the signal picks better days than chance
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from variants import load, sig_daily, sig_4h, A  # noqa: E402

TODAY_M = pd.Period('2026-12', 'M')
rng = np.random.default_rng(0)


def month_index(d, start):
    px = d.loc[start:]
    return {p: g.index for p, g in px.groupby(px.index.to_period('M'))}


def buys_consistent(M):
    return {p: ix[0] for p, ix in M.items()}


def buys_anticipate(M, sig, fill_next_open=False, d=None):
    out = buys_consistent(M)
    ps = list(M)
    for p, nxt in zip(ps, ps[1:]):
        hits = [t for t in M[p] if sig.get(t, False)]
        if hits:
            out[nxt] = ('open', hits[0]) if fill_next_open else hits[0]
    return out


def buys_always_ahead(M):
    ps = list(M)
    out = {ps[0]: M[ps[0]][0]}
    for p, nxt in zip(ps, ps[1:]):
        out[nxt] = M[p][0]
    return out


def price(d, t):
    if isinstance(t, tuple):  # next morning's open after the signal day
        i = d.index.get_loc(t[1]) + 1
        return d.Open.iloc[i]
    return d.Close[t]


def units(d, buys):
    return {p: A / price(d, t) for p, t in buys.items()}


def report(d, M, buys, base):
    final = d.Close.iloc[-1]
    u, ub = units(d, buys), units(d, base)
    v, vb = sum(u.values()) * final, sum(ub.values()) * final
    yrs = {}
    for y in sorted({p.year for p in M}):
        ye = d.Close.loc[:f'{y}-12-31'].iloc[-1]
        cu = sum(x for p, x in u.items() if p.year <= y)
        cb = sum(x for p, x in ub.items() if p.year <= y)
        yrs[y] = round((cu - cb) * ye)
    return round(v - vb), round((v / vb - 1) * 100, 2), yrs


for name in ['IWDA', 'VWCE']:
    d = load(name)
    for src, sig, start in [('daily 2022-26', sig_daily(d), '2022-01-01'), ('4h Apr24-26', sig_4h(name), '2024-04-01')]:
        M = month_index(d, start)
        base = buys_consistent(M)
        ant = buys_anticipate(M, sig)
        n_pre = sum(1 for p in M if ant[p] != base[p])
        print(f'\n== {name} {src}: {len(M)} months, {n_pre} prepaid on a signal')
        print('  anticipate (signal-day close) gap €, %, per-year cumulative gap:', report(d, M, ant, base))
        if src.startswith('daily'):
            print('  anticipate (next-morning open)  :', report(d, M, buys_anticipate(M, sig, True), base))
        print('  always one month ahead          :', report(d, M, buys_always_ahead(M), base))
        # random-day control: same prepaid months, random trading day in the previous month
        ps = list(M)
        sims = []
        for _ in range(2000):
            b = dict(base)
            for p, nxt in zip(ps, ps[1:]):
                if ant[nxt] != base[nxt]:
                    b[nxt] = M[p][rng.integers(len(M[p]))]
            sims.append(report(d, M, b, base)[1])
        sims = np.array(sims)
        print(f'  random-day prepay (same months) : mean {sims.mean():+.2f}%  5-95% [{np.percentile(sims,5):+.2f}, {np.percentile(sims,95):+.2f}]  '
              f'signal beats {(sims < report(d, M, ant, base)[1]).mean()*100:.0f}% of random runs')
