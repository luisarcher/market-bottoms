# Bottom investor vs consistent investor (backtest, 2022–2026)

Does this repo's market-bottom alert help with monthly index-fund buying? Snapshot taken on **1 December 2026**.

- **Consistent investor:** buys on the first trading day of every month.
- **Bottom investor:** buys on the first day of the month the Williams Vix Fix flags a bottom. If no signal fires all month, buys on the last trading day.
- **December 2026:** both buy today, 1 Dec. Everything is valued at today's price.

**Verdict:** the bottom rule ended about level with buying on day 1, slightly behind: −0.18% on IWDA, −0.16% on VWCE. No tweak to the waiting rule reliably beat day 1. Buying next month's amount early on a signal did beat day 1 (+0.6%). But simply investing the spare cash it needs, once, did as well or better.

Open [bottom-vs-consistent.html](bottom-vs-consistent.html) in a browser for the interactive version (charts, fund and signal toggles).

## How it was tested

| | |
|---|---|
| Funds | IWDA (`IWDA.AS`) and VWCE (`VWCE.DE`), tested separately, in EUR |
| Money | €1,000 per month into each fund, fractional units, no fees; cash waiting for a signal earns 0% |
| Prices | closing prices from Yahoo Finance; snapshot in [data/](data/) |
| Signal | this repo's `williams_vix_fix()` with its default parameters, unchanged |
| Daily vs 4h | The bot reads **4h** candles at 22:00, but Yahoo keeps 4h data for only ~730 days. All five years use **daily** candles; Apr 2024–Nov 2026 is re-run on **real 4h** candles (the last candle of each day, as the bot sees it) as a check |
| Fill price | signal-day close (main), with next-morning open as a check, since alerts arrive after the close |

## Results, year by year

Portfolio value at each year end (everything bought so far). 2026 is valued on 1 Dec.

**IWDA** (daily signal)

| Year end | Invested | Consistent | Bottom | Gap |
|---|---|---|---|---|
| 2022 | €12,000 | €11,170 | €11,230 | +€59 |
| 2023 | €24,000 | €26,523 | €26,445 | −€78 |
| 2024 | €36,000 | €47,290 | €47,179 | −€111 |
| 2025 | €48,000 | €63,527 | €63,431 | −€96 |
| 2026 | €60,000 | €86,220 | €86,063 | **−€157 (−0.18%)** |

**VWCE** (daily signal)

| Year end | Invested | Consistent | Bottom | Gap |
|---|---|---|---|---|
| 2022 | €12,000 | €11,202 | €11,256 | +€54 |
| 2023 | €24,000 | €26,309 | €26,279 | −€29 |
| 2024 | €36,000 | €46,102 | €46,036 | −€67 |
| 2025 | €48,000 | €63,304 | €63,247 | −€57 |
| 2026 | €60,000 | €85,997 | €85,861 | **−€136 (−0.16%)** |

Average price paid over five years: IWDA €89.71 (consistent) vs €89.87 (bottom); VWCE €117.44 vs €117.62.

**Robustness** (final gap, bottom minus consistent):

| Run | IWDA | VWCE |
|---|---|---|
| Daily signal, buy at signal-day close | −€157 (−0.18%) | −€136 (−0.16%) |
| Daily signal, buy next morning at the open | −€79 (−0.09%) | −€31 (−0.04%) |
| 4h signal as the bot sees it (Apr 2024–) | −€172 (−0.43%) | −€114 (−0.28%) |

## Why it nets to zero

Average price edge per month vs buying on day 1 (IWDA, daily; VWCE is nearly identical):

| | Months | Edge |
|---|---|---|
| A signal fired | 41 | **+1.14%** cheaper |
| No signal, bought on the last day | 18 | **−3.04%** dearer |
| Bottom strategy, all months | 59 | −0.14% |
| Buying on a random day | – | −0.21% |
| Always buying on the last day | – | −0.60% |

The signal does find cheaper days. But in about one month in three none comes, usually because the market rose all month, and the month-end fallback then buys high. Waiting also costs money in general, because prices drift up. The −0.14% average is well inside one standard error (±0.42%), so it is noise either way.

## Variants of the waiting rule

Final gap vs day 1. Source: [results/variants.txt](results/variants.txt).

| Variant | IWDA daily | IWDA 4h | VWCE daily | VWCE 4h |
|---|---|---|---|---|
| Current rule (signal, else month end) | −0.18% | −0.43% | −0.16% | −0.28% |
| Signal within 10 trading days, else day 10 | −0.02% | −0.41% | −0.04% | −0.36% |
| Signal within 5 trading days, else day 5 | +0.20% | −0.09% | +0.15% | −0.09% |
| 50% day 1 + 50% current rule | −0.09% | −0.22% | −0.08% | −0.14% |
| Carry cash to next signal, force after 2 months | −0.32% | −0.53% | −0.32% | −0.36% |
| Carry cash to next signal, never forced | −0.44% | −0.45% | −0.44% | −0.39% |
| *Perfect hindsight: lowest close of each month* | *+2.63%* | *+2.25%* | *+2.56%* | *+2.28%* |

- The sooner the deadline, the better the result, and the limit of that is day 1.
- The 5-day variant's small win disappears on the 4h signals the bot actually uses. It was also the best of seven tries, which is how overfitting looks.
- Even perfect timing would only have gained ~2.5%, about €2,200 over five years.

## Variant: buy next month early on a signal

Buy on day 1 as usual. When a signal fires in June, buy July's €1,000 that day and skip July's day-1 buy. This needs €1,000 of spare cash ready. Source: [results/anticipate.txt](results/anticipate.txt).

| Final gap vs day 1 | IWDA daily | IWDA 4h | VWCE daily | VWCE 4h |
|---|---|---|---|---|
| Prepay on signal (signal-day close) | **+€503 (+0.58%)** | +€270 (+0.68%) | +€498 (+0.58%) | +€327 (+0.82%) |
| Prepay on signal (next-morning open) | +€581 (+0.67%) | – | +€603 (+0.70%) | – |
| Prepay on a random day, same months (2,000 runs, mean) | +0.07% | +0.48% | +0.10% | +0.56% |
| Invest the spare €1,000 once, stay a month ahead | +€629 (+0.73%) | +€422 (+1.06%) | +€606 (+0.70%) | +€433 (+1.08%) |

IWDA, daily signal, cumulative gap at each year end:

| Year end | Prepay on signal | Stay a month ahead |
|---|---|---|
| 2022 | −€43 | −€68 |
| 2023 | −€53 | +€9 |
| 2024 | +€191 | +€331 |
| 2025 | +€340 | +€404 |
| 2026 | +€503 | +€629 |

- This is the first variant that beat day 1 in every run.
- The signal does pick cheaper days than chance: it beat 99–100% of the random-day runs on daily data, and 80–87% on 4h.
- Most of the gain, though, comes from having an extra €1,000 invested earlier. Investing that €1,000 once does as well or better, with no signal needed.
- Buying early lost a little in the 2022 bear market and paid once prices rose.

## Conclusions

1. For the regular monthly amount, buy on day 1 (or on payday). Waiting for a bottom did not pay over 2022–2026.
2. If you have spare cash, invest it now and stay a month ahead. That beat both the bottom rule and prepaying on signals.
3. Don't hold extra cash back waiting for a crash either. Carrying cash until the next signal was the worst variant tested (about −0.4%). The signal picks cheaper days than chance, but waiting for it costs about as much as it saves. The alert's remaining value is probably behavioural: a nudge to keep buying, not selling, during sell-offs such as April 2025. The backtest cannot measure that.
4. Bigger levers than timing:
   - how much you save each month;
   - never skipping a month;
   - broker fees: a €2 fee on €1,000 is 0.2%, about the size of the whole timing gap.
5. Five years is a short sample with one bear market (2022). Judge any new rule on data from after December 2026 (paper trading), not by tuning it on this period.

## Files and how to re-run

```
report/
├── README.md                    this write-up
├── bottom-vs-consistent.html    interactive report (self-contained, open in a browser)
├── data/                        Yahoo price snapshot of 2026-12-01 (daily + 4h, IWDA and VWCE)
├── results/                     raw outputs: backtest.txt, variants.txt, anticipate.txt, results.json
└── scripts/
    ├── fetch.py                 re-download prices (overwrites the snapshot)
    ├── backtest.py              main comparison, writes results/results.json
    ├── variants.py              variants of the waiting rule
    ├── anticipate.py            prepay-next-month variant with controls
    ├── build_page.py            builds the HTML report from results.json
    └── page_template.html       HTML/JS template used by build_page.py
```

From the repo root, with `requirements.txt` installed:

```bash
python report/scripts/backtest.py   > report/results/backtest.txt
python report/scripts/variants.py   > report/results/variants.txt
python report/scripts/anticipate.py > report/results/anticipate.txt
python report/scripts/build_page.py
```

Keep the `data/` snapshot. Yahoo only serves ~730 days of 4h candles, so running `fetch.py` later loses the oldest 4h months, and the 4h results will change.
