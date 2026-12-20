"""Sensitivity to the weather files: host homes of the five main cities, no load shifting, simulated with the weather
files of the paper and with the official county archive (runs of scripts/extra_official_weather.sh).
Output: results/weather_sensitivity.csv. The peak hours are those of the city load of the paper.
"""
import numpy as np
import pandas as pd

from city_model import City4, clear_cache
from load_shape import SUMMER, WINTER
from analyze import enduse_delta, FUEL_KEYS, COOL_E
from paths import RDC

rows = []
for key in ['baltimore', 'seattle', 'chicago', 'denver', 'minneapolis']:
    c = City4(key); F = c.fleet_kw(); R = c.residential()
    for label, run, ref in [('paper', f'homes_{key}__infl_fb50', None), ('official', f'wxoff_{key}__infl', f'wxoff_{key}__base')]:
        d = c.delta(run, ref)
        hostmask = c.top[d['ok']]
        w = c.host_weights(d['ok'], 'surplus'); keep = w > 0
        inc = w @ d['dL']; it = w @ d['it']
        fuel = sum(w @ enduse_delta(c, run, ref, d['eids'], (k,)) for k in FUEL_KEYS)
        cool = w @ enduse_delta(c, run, ref, d['eids'], COOL_E)
        un = (d['unmet_c'] - d['unmet_c0']).sum(1)
        rows.append(dict(city=key, weather=label, n=int(keep.sum()),
                         elec_beyond_it=inc.sum() / it.sum() - 1, fuel_per_it=fuel.sum() / it.sum(), cool_per_it=cool.sum() / it.sum(),
                         added_unmet_h=float(np.average(un[keep], weights=w[keep])),
                         at_winter_peak=inc[np.where(WINTER, R, -np.inf).argmax()] / F, at_summer_peak=inc[np.where(SUMMER, R, -np.inf).argmax()] / F,
                         host_elec_kwh=float(np.average((d['L0'] + d['dL']).sum(1)[keep], weights=w[keep]))))
    clear_cache()
df = pd.DataFrame(rows)
pd.set_option('display.width', 250)
print(df.round(3).to_string(index=False))
p = df[df.weather == 'paper'].set_index('city').drop(columns=['weather', 'n']); o = df[df.weather == 'official'].set_index('city').drop(columns=['weather', 'n'])
print('\nofficial minus paper\n', (o - p).round(3).to_string())
df.to_csv(f'{RDC}/results/weather_sensitivity.csv', index=False)
