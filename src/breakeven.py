"""Break-even overhead of hosted computing (Section 4.4 of the manuscript).

If security and lower reliability make hosted servers spend k kWh of IT energy
for each kWh of useful computing (duplicate execution, re-runs after
interruptions, encryption, downtime at idle power), and the extra servers sit
in equally suitable host homes, every per-kWh quantity of the homes scales
with k.  Hosting breaks even with the data center where

  electricity:  k_e = (1 + elec_beyond_it_dc) / (1 + elec_beyond_it_homes)
  emissions:    k_c = co2_dc / co2_homes        (no break-even if co2_homes <= 0)

Reads results/summary_per_mw.csv, writes results/breakeven.csv and .md.
No new simulation.
"""
import os
import pandas as pd

from paths import RDC

RES = f'{RDC}/results'
CITIES = ['baltimore', 'seattle', 'chicago', 'denver', 'minneapolis']
CASES = {'infl': 'no load shifting', 'vf': 'valley filling', 'pv': 'PV following'}
CO2 = 'co2_LRMER_MidCase_15'

d = pd.read_csv(os.path.join(RES, 'summary_per_mw.csv'))
rows = []
for city in CITIES:
    for case in CASES:
        s = d[(d.city == city) & (d.case == case)].set_index('placement')
        assert len(s) == 3, (city, case, len(s))
        h = s.loc['distributed']
        for dc in ['centralized', 'centralized_bic']:
            c = s.loc[dc]
            k_e = (1 + c.elec_beyond_it) / (1 + h.elec_beyond_it)
            k_c = c[CO2] / h[CO2] if h[CO2] > 0 else float('inf')
            rows.append(dict(city=city, case=case, data_center=dc,
                             elec_dc=1 + c.elec_beyond_it, elec_homes=1 + h.elec_beyond_it,
                             co2_dc=c[CO2], co2_homes=h[CO2],
                             overhead_elec_pct=100 * (k_e - 1), factor_co2=k_c))
r = pd.DataFrame(rows)
r.to_csv(os.path.join(RES, 'breakeven.csv'), index=False)


def rng(x, fmt):
    return f'{fmt(x.min())} to {fmt(x.max())}' if fmt(x.min()) != fmt(x.max()) else fmt(x.min())


pct = lambda v: f'{v:.0f}%'
fac = lambda v: 'none' if v == float('inf') else f'{v:.1f}'
out = ['# Break-even overhead of hosted computing (five heating-dominated cities)', '',
       'Extra IT energy that hosted servers could spend per kWh of useful computing before hosting',
       'loses its advantage over the data center. Ranges are over the three operating rules.',
       '"none" = the homes\' emissions are negative, so no overhead reaches the data center\'s.', '',
       '| City | Electricity: extra computing, modeled data center | Electricity: extra computing, best-in-class | '
       'Emissions: factor on computing energy, modeled data center | Emissions: factor, best-in-class |',
       '|---|---:|---:|---:|---:|']
for city in CITIES:
    a = r[(r.city == city) & (r.data_center == 'centralized')]
    b = r[(r.city == city) & (r.data_center == 'centralized_bic')]
    out.append(f'| {city.capitalize()} | {rng(a.overhead_elec_pct, pct)} | {rng(b.overhead_elec_pct, pct)} | '
               f'{rng(a.factor_co2, fac)} | {rng(b.factor_co2, fac)} |')
a = r[r.data_center == 'centralized']; b = r[r.data_center == 'centralized_bic']
out += ['', f'All cities and rules, modeled data center: electricity {rng(a.overhead_elec_pct, pct)}; '
            f'best-in-class {rng(b.overhead_elec_pct, pct)}.',
        f'Smallest emission factor (Baltimore): {a.factor_co2.min():.2f} (modeled), {b.factor_co2.min():.2f} (best-in-class); '
        f'next smallest city (Chicago): {a[a.city == "chicago"].factor_co2.min():.2f}.', '']
open(os.path.join(RES, 'breakeven.md'), 'w').write('\n'.join(out))
print('\n'.join(out))
