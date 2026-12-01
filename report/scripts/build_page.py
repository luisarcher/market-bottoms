"""Build report/bottom-vs-consistent.html from results/results.json (run backtest.py first)."""
import json
from pathlib import Path

REPORT = Path(__file__).resolve().parents[1]
r = json.loads((REPORT / 'results' / 'results.json').read_text())

data = {}
for fund, res in r.items():
    data[fund] = {'price': [[d, p] for d, p in res['price'] if d >= '2022-01-01']}
    for m in ['daily', '4h', 'daily_next_open']:
        data[fund][m] = [[x['month'], x['c_date'][:10], round(x['c_px'], 3), x['b_date'][:10], round(x['b_px'], 3), x['b_reason']]
                         for x in res[m]['monthly']]

page = (REPORT / 'scripts' / 'page_template.html').read_text()
page = page.replace('__DATA__', json.dumps(data, separators=(',', ':')))
(REPORT / 'bottom-vs-consistent.html').write_text(page)
print('wrote', REPORT / 'bottom-vs-consistent.html')
