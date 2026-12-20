"""Per-city samples of the eligible homes, from data/samples/all_city.csv and meta.csv.

  all_elig.csv, all_elig_ac40.csv       eligible homes of all cities (the second with cooling capacity oversized by 40%)
  elig_<city>.csv, elig_ac40_<city>.csv the same, one file per city (inputs of the no-load-shifting home runs)
"""
import pandas as pd

from cities import CITIES
from paths import RDC

S = f'{RDC}/data/samples'
meta = pd.read_csv(f'{S}/meta.csv')
city = pd.read_csv(f'{S}/all_city.csv', keep_default_na=False, dtype=str)
elig = city[city['Building'].isin(set(meta.loc[meta.eligible, 'Building'].astype(str)))]
ac40 = elig.copy()
ac40['HVAC Cooling Autosizing Factor'] = '40% Oversized'
elig.to_csv(f'{S}/all_elig.csv', index=False)
ac40.to_csv(f'{S}/all_elig_ac40.csv', index=False)
for key in CITIES:
    ids = set(meta.loc[(meta.city == key) & meta.eligible, 'Building'].astype(str))
    for name, df in [('elig', elig), ('elig_ac40', ac40)]:
        d = df[df.Building.isin(ids)]
        d.to_csv(f'{S}/{name}_{key}.csv', index=False)
    print(key, len(ids), 'eligible homes')
