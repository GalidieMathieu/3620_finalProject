from pathlib import Path
from northstar_data.layout import data_dir, resolve_legacy_path
import pandas as pd

root = Path(__file__).resolve().parents[1]
rows = []
for p in sorted((data_dir(root, '02_prepared_data')).glob('*.csv')):
    d = pd.read_csv(p, dtype={'geo_id': str})
    if not {'geo_id', 'value', 'date', 'metric'}.issubset(d):
        continue
    for (geo, metric), g in d.groupby(['geo_id', 'metric'], dropna=False):
        g = g.sort_values('date')
        valid = g.value.notna()
        locs = [i for i, v in enumerate(valid) if v]
        first, last = (locs[0], locs[-1]) if locs else (len(g), -1)
        rows.append(
            {
                'source_id': p.stem,
                'geo_id': geo,
                'geo_name': g.geo_name.iloc[0],
                'metric': metric,
                'rows': len(g),
                'date_start': g.date.min(),
                'date_end': g.date.max(),
                'nonmissing': int(valid.sum()),
                'missing': int((~valid).sum()),
                'leading_missing': first,
                'internal_missing': (
                    int((~valid.iloc[first : last + 1]).sum()) if locs else 0
                ),
                'trailing_missing': len(g) - last - 1 if locs else 0,
                'all_missing': not bool(locs),
                'first_nonmissing_date': g.date.iloc[first] if locs else None,
                'last_nonmissing_date': g.date.iloc[last] if locs else None,
            }
        )
pd.DataFrame(rows).to_csv(root / '03_quality_reports/series_coverage.csv', index=False)
print('Series coverage rows', len(rows))
