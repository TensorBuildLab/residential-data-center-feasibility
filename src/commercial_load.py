"""Hourly commercial-building electricity load of each study city, from ComStock 2021 Release 1 (TMY3), the commercial
counterpart of ResStock with the same county TMY3 weather (OEDI end-use load profiles, doi:10.25984/1876417).
City load = sum over the city's PUMAs of (share of the PUMA's dwellings that lie in the city) x PUMA aggregate.
Source timestamps are 15-minute period-ending in EST on a 2018 calendar (1 Jan = Monday, like the 2007 calendar of the
ResStock runs); they are summed to hours and shifted to the city's local standard time.
Output: results/commercial_<city>.csv (kW, 8760 h, hour-beginning local standard time) and commercial_sources.csv."""
import io, os, sys, re, subprocess
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import pandas as pd
from paths import RDC
B = 'https://oedi-data-lake.s3.amazonaws.com'
P = 'nrel-pds-building-stock/end-use-load-profiles-for-us-building-stock/2021/comstock_tmy3_release_1/timeseries_aggregates/by_puma'
EST_SHIFT = {'baltimore': 0, 'chicago': -1, 'minneapolis': -1, 'denver': -2, 'seattle': -3, 'phoenix': -2}   # local standard minus EST
COL = 'out.electricity.total.energy_consumption'


def curl(url):
    for _ in range(4):
        r = subprocess.run(['curl', '-s', '--fail', '--max-time', '300', url], capture_output=True)
        if r.returncode == 0:
            return r.stdout
    raise RuntimeError(url)


def keys(state, puma):
    xml = curl(f'{B}/?list-type=2&prefix={P}/state={state}/{puma}-').decode()
    return re.findall(r'<Key>([^<]+)</Key>', xml)


def hourly(key):
    d = pd.read_csv(io.BytesIO(curl(f'{B}/{key}')), usecols=['timestamp', 'in.building_type', 'models_used', 'floor_area_represented', COL])
    assert len(d) == 35040, (key, len(d))
    v = d[COL].values.reshape(8760, 4).sum(1)          # kWh per hour = mean kW; period-ending stamps 00:15..01:00 -> hour 0
    return v, d['in.building_type'].iloc[0], int(d.models_used.iloc[0]), float(d.floor_area_represented.iloc[0])


sh = pd.read_csv(f'{RDC}/results/puma_share.csv')
sh = sh[sh.share > 0.01]
src = []
for city in (sys.argv[1:] or ['baltimore', 'seattle', 'chicago', 'denver', 'minneapolis']):
    tot = np.zeros(8760)
    jobs = [(r.puma_gisjoin, r.share, k) for r in sh[sh.city == city].itertuples() for k in keys(r.state, r.puma_gisjoin)]
    with ThreadPoolExecutor(12) as ex:
        res = list(ex.map(lambda j: hourly(j[2]), jobs))
    for (puma, share, k), (v, bt, n, fa) in zip(jobs, res):
        tot += share * v
        src.append(dict(city=city, puma=puma, share=share, building_type=bt, models_used=n, floor_area_ft2=fa, gwh=v.sum() / 1e6, key=k))
    tot = np.roll(tot, EST_SHIFT[city])                 # EST hour h is local hour h + shift
    pd.DataFrame({'commercial_kw': tot}).to_csv(f'{RDC}/results/commercial_{city}.csv', index=False)
    print(city, len(jobs), 'files', round(tot.sum() / 1e6), 'GWh', 'peak MW', round(tot.max() / 1e3), flush=True)
pd.DataFrame(src).to_csv(f'{RDC}/results/commercial_sources.csv', index=False)
