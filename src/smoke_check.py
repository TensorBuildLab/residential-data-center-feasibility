"""Compare the smoke-test simulations with the same simulations of the paper (data/smoke_reference.csv).

  python src/smoke_check.py            compare runs of scripts/smoke_test.sh
  python src/smoke_check.py --make     (maintainers) write the reference from the full runs
"""
import sys

import numpy as np
import pandas as pd

from paths import RDC

REF = f'{RDC}/data/smoke_reference.csv'
KEYS = ['elec_total', 'it', 'heat_gas', 'cool_e', 'unmet_c']       # annual sums (kWh; hours for unmet_c)
N = 4


def homes(run, ids):
    z = np.load(f'{RDC}/data/processed/{run}/up00.npz')
    pos = pd.Index(z['bldg_id'].astype(int)).get_indexer(ids)
    assert (pos >= 0).all(), 'homes missing from the run'
    d = {k: z[k][pos].astype(float).sum(1) for k in KEYS if k in z.files}
    d['t_cond_mean'] = z['t_cond'][pos].astype(float).mean(1)
    return pd.DataFrame(d, index=[f'home {i}' for i in ids])


def dc(run_dir):
    d = pd.read_csv(f'{run_dir}/dc_hourly.csv')
    return pd.DataFrame({'it': [d.it_kw_per_kw.sum()], 'elec_total': [d.fac_kw_per_kw.sum()],
                         'pue': [d.fac_kw_per_kw.sum() / d.it_kw_per_kw.sum()]}, index=['data center'])


if __name__ == '__main__':
    ids = pd.read_csv(f'{RDC}/data/samples/host_denver.csv', usecols=['Building']).Building.astype(int).values[:N]
    if '--make' in sys.argv:
        pd.concat([homes('homes_denver__pv_fb50', ids), dc(f'{RDC}/runs/dc/denver__pv_fb50')]).to_csv(REF)
        sys.exit(print('wrote', REF))
    ref = pd.read_csv(REF, index_col=0)
    new = pd.concat([homes('smoke_denver_pv', ids), dc(f'{RDC}/runs/smoke_dc')])
    rel = ((new - ref) / ref.abs().clip(lower=1e-9)).abs()
    pd.set_option('display.width', 200)
    print('This machine:\n', new.round(3).to_string(), '\n\nPaper:\n', ref.round(3).to_string(), sep='')
    worst = float(np.nanmax(rel.values))
    print(f'\nlargest relative difference: {worst:.2e}')
    print('SMOKE TEST PASSED: identical to the simulations of the paper' if worst < 1e-6 else
          'SMOKE TEST PASSED: simulations ran; small differences are expected with other weather files or platforms'
          if worst < 0.05 else 'SMOKE TEST: results differ by more than 5% from the paper; check the installation')
