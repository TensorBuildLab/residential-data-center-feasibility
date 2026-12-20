"""Schedules of the no-load-shifting case (batch work at constant power), one per city.

  data/schedules/<city>__infl_fb50__file.csv   schedule file read by the home simulations (clock time)
  data/schedules/<city>__infl_fb50.csv         the IT load x(t) that results, in standard time (data-center input)
and the measure ymls in runs/configs/measures.  Needs only data/workload/inference_week.csv.
"""
import os

import numpy as np

import measure_yml
import schedules as S
import workload
from paths import RDC

SCH = f'{RDC}/data/schedules'
os.makedirs(SCH, exist_ok=True)
for key in workload.TZ_SHIFT:
    f = workload.schedule('inflexible', key)                 # inference on clock time, batch constant
    assert abs(f.mean() - 0.7) < 1e-6 and f.max() <= 1
    np.savetxt(f'{SCH}/{key}__infl_fb50__file.csv', f, fmt='%.5f')
    x = S.realized(np.loadtxt(f'{SCH}/{key}__infl_fb50__file.csv'), key)
    assert np.abs(x - S.no_shift(key)).max() < 1e-5
    np.savetxt(f'{SCH}/{key}__infl_fb50.csv', x, fmt='%.5f')
    measure_yml.write(key, 'infl_fb50')
    print(key, 'ok')
