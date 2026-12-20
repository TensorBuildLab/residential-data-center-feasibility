"""Host homes of each city: the third of the PV homes with the largest annual surplus (data/samples/host_<city>.csv).

Needs the extracted stock runs (stock_base, stock_pv), because the surplus is computed from the simulated hourly
electricity use and PV generation of every eligible home.
"""
import pandas as pd

from cities import CITIES
from city_model import City4, clear_cache
from paths import RDC

S = f'{RDC}/data/samples'
for key in CITIES:
    c = City4(key)
    e = pd.read_csv(f'{S}/elig_{key}.csv', dtype=str, keep_default_na=False)
    h = e[e.Building.isin(set(c.eids[c.top].astype(str)))]
    assert len(h) == c.top.sum(), (len(h), c.top.sum())
    h.to_csv(f'{S}/host_{key}.csv', index=False)
    print(f'{key:12s} hosts simulated {len(h):4d}  servers {c.fleet_kw():7.0f}  PV adoption {c.a:.4f}', flush=True)
    clear_cache()
