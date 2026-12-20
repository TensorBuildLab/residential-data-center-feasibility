"""Share of each PUMA's dwelling units that lie in each study city (from the 2-million national ResStock sample).
Used to scale ComStock's PUMA-level commercial load to the city: C_city(t) = sum_p f_p C_p(t)."""
import pandas as pd
from paths import RDC
CITY = {'baltimore': 'MD, Baltimore', 'seattle': 'WA, Seattle', 'chicago': 'IL, Chicago', 'denver': 'CO, Denver',
        'minneapolis': 'MN, Minneapolis', 'phoenix': 'AZ, Phoenix'}
d = pd.read_csv(f'{RDC}/runs/samp_cities/buildstock.csv', usecols=['City', 'County and PUMA', 'PUMA', 'County'], dtype=str)
tot = d.groupby('County and PUMA').size()
rows = []
for k, name in CITY.items():
    s = d[d.City == name].groupby('County and PUMA').size()
    for cp, n in s.items():
        rows.append(dict(city=k, county_puma=cp, n_city=n, n_total=tot[cp], share=n / tot[cp]))
out = pd.DataFrame(rows)
out['puma_gisjoin'] = out.county_puma.str.split(', ').str[1].str.lower()
out['state'] = out.city.map({'baltimore': 'MD', 'seattle': 'WA', 'chicago': 'IL', 'denver': 'CO', 'minneapolis': 'MN', 'phoenix': 'AZ'})
out.to_csv(f'{RDC}/results/puma_share.csv', index=False)
print(out.to_string())
print(out.groupby('city').agg(n=('n_city', 'sum'), pumas=('share', 'size'), min_share=('share', 'min')))
