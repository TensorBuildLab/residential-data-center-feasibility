"""Build per-city ResStock samples from one large national quota sample.

Input : runs/samp_cities/.../buildstock.csv (2,000,000 dwellings, residential_quota sampler)
Output: data/samples/
  city_<key>.csv      up to N_CITY dwellings of the city (random subsample of the quota sample, all
                      building types and tenures); PV removed (Has PV=No) so loads are gross of PV.
  pv_<key>.csv        the eligible dwellings of the city with Has PV=Yes; PV size drawn from ResStock's
                      PV System Size.tsv (by state) and orientation from PV Orientation.tsv.
  meta.csv         per dwelling: city, weight (city units / n), eligible, resstock_has_pv,
                      resstock_pv_size, drawn pv size/orientation.
Eligible hosts: occupied, owner-occupied, single-family detached or attached.
City dwelling units = national units x city share in the 2M sample.
"""
import glob
import os

import numpy as np
import pandas as pd

from paths import RDC, RESSTOCK
HC = f'{RESSTOCK}/project_national/housing_characteristics'
NATIONAL_UNITS = 139647020
N_CITY = 3000
SEED = 20261119

import sys
from cities import CITIES  # noqa: E402


def tsv(name):
    t = pd.read_csv(f'{HC}/{name}.tsv', sep='\t', keep_default_na=False, dtype=str)
    t = t[[c for c in t.columns if c.startswith(('Dependency=', 'Option='))]]
    return t


def draw(tab, row, rng):
    deps = [c for c in tab.columns if c.startswith('Dependency=')]
    m = np.ones(len(tab), bool)
    for c in deps:
        m &= tab[c].values == row[c.replace('Dependency=', '')]
    r = tab[m]
    assert len(r) == 1, (deps, [row[c.replace('Dependency=', '')] for c in deps])
    opts = [c for c in tab.columns if c.startswith('Option=')]
    p = r[opts].astype(float).values[0]
    return opts[rng.choice(len(opts), p=p / p.sum())].replace('Option=', '')


def main():
    src = glob.glob(f'{RDC}/runs/samp_cities/**/buildstock.csv', recursive=True)
    assert len(src) == 1, src
    big = pd.read_csv(src[0], keep_default_na=False, dtype=str)
    out = f'{RDC}/data/samples'
    os.makedirs(out, exist_ok=True)
    rng = np.random.default_rng(SEED)
    size_t, ori_t = tsv('PV System Size'), tsv('PV Orientation')
    metas = []
    for key, c in CITIES.items():
        d = big[big['City'] == c['resstock']]
        units = NATIONAL_UNITS * len(d) / len(big)
        if len(d) > N_CITY:
            d = d.sample(N_CITY, random_state=SEED)
        d = d.copy()
        meta = pd.DataFrame({'Building': d['Building'].values, 'city': key,
                             'weight': units / len(d), 'n_raw': (big['City'] == c['resstock']).sum()})
        meta['eligible'] = ((d['Vacancy Status'] == 'Occupied') & (d['Tenure'] == 'Owner') &
                            d['Geometry Building Type RECS'].isin(['Single-Family Detached', 'Single-Family Attached'])).values
        meta['resstock_has_pv'] = (d['Has PV'] == 'Yes').values
        meta['resstock_pv_size'] = d['PV System Size'].values
        # PV-free city sample (gross loads)
        d0 = d.copy()
        d0['Has PV'], d0['PV System Size'], d0['PV Orientation'] = 'No', 'None', 'None'
        d0.to_csv(f'{out}/city_{key}.csv', index=False)
        # PV sample for eligible homes; keep ResStock's own size/orientation where it already has PV
        pv = d[meta['eligible'].values].copy()
        sz, ori = [], []
        for _, r in pv.iterrows():
            if r['Has PV'] == 'Yes':
                sz.append(r['PV System Size']); ori.append(r['PV Orientation'])
            else:
                rr = r.copy(); rr['Has PV'] = 'Yes'
                sz.append(draw(size_t, rr, rng)); ori.append(draw(ori_t, rr, rng))
        pv['Has PV'], pv['PV System Size'], pv['PV Orientation'] = 'Yes', sz, ori
        pv.to_csv(f'{out}/pv_{key}.csv', index=False)
        meta['pv_size'] = meta['Building'].map(dict(zip(pv['Building'], sz)))
        meta['pv_orientation'] = meta['Building'].map(dict(zip(pv['Building'], ori)))
        metas.append(meta)
        print(f"{key:12s} raw {meta.n_raw.iloc[0]:6d} kept {len(d):5d} eligible {meta.eligible.sum():5d} "
              f"units {units/1e3:8.0f}k  ResStock PV share (eligible) {meta.loc[meta.eligible,'resstock_has_pv'].mean():.3f}")
    pd.concat(metas).to_csv(f'{out}/meta.csv', index=False)


if __name__ == '__main__' and len(sys.argv) == 1:
    main()


def combine():
    """Write the combined samples used by scripts/02_stock_runs.sh."""
    out = f'{RDC}/data/samples'
    meta = pd.read_csv(f'{out}/meta.csv')
    city = pd.concat([pd.read_csv(f'{out}/city_{k}.csv', keep_default_na=False, dtype=str) for k in CITIES])
    pv = pd.concat([pd.read_csv(f'{out}/pv_{k}.csv', keep_default_na=False, dtype=str) for k in CITIES])
    elig_ids = set(meta.loc[meta.eligible, 'Building'].astype(str))
    elig = city[city['Building'].isin(elig_ids)]
    ac40 = elig.copy()
    ac40['HVAC Cooling Autosizing Factor'] = '40% Oversized'
    for nm, df in [('all_city', city), ('all_pv', pv), ('all_elig', elig), ('all_elig_ac40', ac40)]:
        assert df['Building'].is_unique, nm
        df.to_csv(f'{out}/{nm}.csv', index=False)
        print(nm, len(df))


if __name__ == '__main__' and len(sys.argv) > 1 and sys.argv[1] == 'combine':
    combine()
