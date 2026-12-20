"""IT-load schedules of the load-shifting and robustness cases, with daylight saving time handled as in schedules.py.

For every city and case this writes, in data/schedules:
  <city>__<case>.csv            official IT load x(t), standard time (data-center input and analysis)
  <city>__<case>__file.csv      schedule file for the home simulation (clock time)
  <city>__<case>__rejfile.csv   rejection cases: part of the load whose heat is rejected outdoors (clock time)
and the measure ymls in runs/configs/measures.

Cases
  infl_fb50            no load shifting (schedule file from make_noshift_schedules.py; checked here)
  vf_fb50              valley filling of the city's net residential load
  pv_fb25/50/75        PV following: valley filling of the host homes' aggregate net load
  rej_infl, rej_pv     as infl_fb50 / pv_fb50, with the server's heat rejected outdoors when the outdoor temperature > T_REJECT
  vftot_fb50           valley filling of the residential + commercial load (five main cities)
  vfpers_fb50, pvpers_fb50   valley filling / PV following with a previous-day (persistence) forecast (five main cities)
"""
import os, sys
import numpy as np
import pandas as pd
from paths import RDC, county_epw
import measure_yml
import schedules as S  # noqa: E402
from city_model import City4, clear_cache  # noqa: E402
from cities import CITIES  # noqa: E402
T_REJECT = 18.0
SCH, MEAS = f'{RDC}/data/schedules', f'{RDC}/runs/configs/measures'
for d in [SCH, MEAS]:
    os.makedirs(d, exist_ok=True)
MAIN = ['baltimore', 'seattle', 'chicago', 'denver', 'minneapolis']
ALL = MAIN + ['phoenix', 'miami', 'houston', 'atlanta', 'losangeles']


def tout(key):
    return pd.read_csv(county_epw(CITIES[key]['county']), skiprows=8, header=None)[6].values


def write(key, case, x, rej=None):
    """x: designed IT load in standard time; rej: 0/1 array (standard time), 1 = heat rejected outdoors."""
    b = f'{SCH}/{key}__{case}'
    if rej is None:
        f = S.to_file(x, key); np.savetxt(b + '__file.csv', f, fmt='%.5f')
        off = S.realized(np.loadtxt(b + '__file.csv'), key)
    else:
        fi, fo = S.to_file(x * (1 - rej), key), S.to_file(x * rej, key)
        np.savetxt(b + '__file.csv', fi, fmt='%.5f'); np.savetxt(b + '__rejfile.csv', fo, fmt='%.5f')
        off = S.realized(np.loadtxt(b + '__file.csv'), key) + S.realized(np.loadtxt(b + '__rejfile.csv'), key)
    assert abs(off.mean() - .7) < 2e-4 and off.max() <= 1 + 1e-4 and off.min() >= 0, (key, case, off.mean(), off.max())
    np.savetxt(b + '.csv', off, fmt='%.5f')
    measure_yml.write(key, case)
    return off


rows = []
for key in ALL:
    c = City4(key); F = c.fleet_kw(); R = c.residential(); G = c.host_signal()
    x0 = S.no_shift(key); old = np.loadtxt(f'{SCH}/{key}__infl_fb50__file.csv')
    assert np.abs(x0 - S.realized(old, key)).max() < 1e-5                                 # the homes ran exactly this load
    np.savetxt(f'{SCH}/{key}__infl_fb50.csv', S.realized(old, key), fmt='%.5f')
    r = dict(city=key, dst=key not in S.NO_DST)
    xv = write(key, 'vf_fb50', S.valley(key, R, F)); xp = write(key, 'pv_fb50', S.valley(key, G, F))
    if key in MAIN + ['phoenix']:
        v = (tout(key) > T_REJECT).astype(float)
        write(key, 'rej_infl', S.no_shift(key), v); write(key, 'rej_pv', S.valley(key, G, F), v)
        r.update(rejected_hours=v.mean(), rejected_it_share=(xp * v).sum() / xp.sum())
    if key in MAIN:
        for fb in (.25, .75):
            write(key, f'pv_fb{int(fb * 100)}', S.valley(key, G, F, fb))
        C = pd.read_csv(f'{RDC}/results/commercial_{key}.csv').commercial_kw.values
        for case, sig, ref in [('vftot_fb50', R + C, xv), ('vfpers_fb50', S.persistence(R), xv), ('pvpers_fb50', S.persistence(G), xp)]:
            r[f'mad_{case}'] = np.abs(write(key, case, S.valley(key, sig, F)) - ref).mean()
    rows.append(r); clear_cache(); print(key, 'ok', flush=True)
print(pd.DataFrame(rows).round(3).to_string())
