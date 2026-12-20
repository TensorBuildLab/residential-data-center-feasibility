"""City-level load assembly.

All loads are kW (hourly kWh), aggregated with ResStock weights to the city's dwelling stock.

City residential load without servers:   R(t) = sum_all w_i L0_i(t) - PV(t)
L0_i: simulated electricity use of dwelling i without PV (run stock_base). PV(t): rooftop generation of the eligible
homes (owner-occupied single-family homes, run stock_pv), weighted by the adoption scenario (see city_model.py).
"""
import numpy as np
import pandas as pd

from paths import RDC
PROC = f'{RDC}/data/processed'

_meta = None


def meta():
    global _meta
    if _meta is None:
        m = pd.read_csv(f'{RDC}/data/samples/meta.csv')
        m['Building'] = m['Building'].astype(int)
        _meta = m.set_index('Building')
    return _meta


_cache = {}


def load_run(run, keys=('elec_total',)):
    z = np.load(f'{PROC}/{run}/up00.npz')
    ids = z['bldg_id'].astype(int)
    out = {}
    for k in keys:
        if k in z.files:
            if (run, k) not in _cache:
                _cache[(run, k)] = z[k].astype(np.float64)
            out[k] = _cache[(run, k)]
    return ids, out


def clear_cache(prefix=None):
    for k in list(_cache):
        if prefix is None or k[0].startswith(prefix):
            del _cache[k]


class City:
    def __init__(self, key, base_run='stock_base', pv_run='stock_pv'):
        self.key = key
        m = meta()
        mc = m[m.city == key]
        self.m = mc
        ids, b = load_run(base_run, ('elec_total', 't_cond', 'unmet_c', 'unmet_h'))
        sel = np.isin(ids, mc.index.values)
        self.ids = ids[sel]
        self.w = mc.loc[self.ids, 'weight'].values
        self.L0 = b['elec_total'][sel]
        self.elig = mc.loc[self.ids, 'eligible'].values.astype(bool)
        self.eids = self.ids[self.elig]
        self.we = self.w[self.elig]
        self.base_extra = {k: v[sel] for k, v in b.items() if k != 'elec_total'}
        pids, p = load_run(pv_run, ('pv',))
        ok = np.isin(self.eids, pids)
        if not ok.all():   # failed simulations: drop, rescale remaining eligible weights (stock total kept)
            print(f'{key}: {(~ok).sum()} eligible homes without PV run dropped')
            tot = self.we.sum(); self.eids = self.eids[ok]; self.we = self.we[ok] * tot / self.we[ok].sum()
        self.pv_e = p['pv'][pd.Index(pids).get_indexer(self.eids)]
        self.rs_adopt = mc.loc[self.eids, 'resstock_has_pv'].values.astype(bool)

    def gross(self):
        return self.w @ self.L0

    def pv_city(self, scen):
        if scen == 'resstock':
            return (self.we * self.rs_adopt) @ self.pv_e
        if scen == 'none':
            return np.zeros(8760)
        raise ValueError(scen)

    def residential(self, scen):
        return self.gross() - self.pv_city(scen)
