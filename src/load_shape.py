"""Load-shape metrics of a city load with the servers, relative to the load without them."""
import numpy as np

import common

SUMMER = np.isin(common.MONTH, [6, 7, 8, 9])
WINTER = np.isin(common.MONTH, [12, 1, 2])


def shape_metrics(L, R):
    """Metrics of city net load L relative to the load without servers R (kW)."""
    d = {}
    for tag, m in [('', slice(None)), ('_summer', SUMMER), ('_winter', WINTER)]:
        d[f'peak{tag}_mw'] = L[m].max() / 1e3
        d[f'dpeak{tag}_mw'] = (L[m].max() - R[m].max()) / 1e3
    d['min_mw'] = L.min() / 1e3
    d['dmin_mw'] = (L.min() - R.min()) / 1e3
    d['load_factor'] = L.mean() / L.max()
    day = L.reshape(365, 24)
    d['ptv_mean_mw'] = (day.max(1) - day.min(1)).mean() / 1e3
    r = R.reshape(365, 24)
    d['dptv_mean_mw'] = d['ptv_mean_mw'] - (r.max(1) - r.min(1)).mean() / 1e3
    d['ramp3_max_mw'] = (L[3:] - L[:-3]).max() / 1e3
    d['export_mwh'] = np.clip(-L, 0, None).sum() / 1e3
    d['std_mw'] = L.std() / 1e3
    return d
