"""City model: rooftop-PV adoption today, and hosts chosen by PV surplus.

PV adoption today (share of owner-occupied single-family homes with PV), per city:
  a = C_state / 0.8256 * r_state / s_state / H_state * k_city
  C_state  EIA small-scale PV capacity, MW-AC, September 2026 (Electric Power Monthly Table 6.2.B, released 24 Nov 2026)
  0.8256   EIA's own DC-to-AC conversion factor (Form EIA-861M documentation); ResStock system sizes are kW-DC
  r_state  residential share of small-scale PV generation, Jan-Sep 2026 (Electric Power Monthly Table 1.17.B)
  s_state  mean ResStock PV system size in the state (PV System Size.tsv, LBNL Tracking the Sun), so that the
           modeled residential capacity equals EIA's
  H_state  owner-occupied single-family homes in the state (ResStock)
  k_city   ratio of PV adoption among eligible homes in the city's county to the state's (ResStock Has PV.tsv,
           county-level installations to 2020): keeps the within-state spatial pattern
Every eligible home was simulated with a PV system of ResStock's size and orientation (stock_pv), so adoption is
applied as an expected value: each eligible home has PV with probability a.

Hosts ('surplus'): the third of the PV homes with the largest annual surplus (PV generation exported without a
server). Because adoption is random among eligible homes, these are the eligible homes in the top third by
surplus, each hosting with probability a. Reference hosts ('random'): the same number of servers allocated at
random to all eligible homes. The PV systems are the same in every case; only the servers move.
"""
import glob
import sys

import numpy as np
import pandas as pd

from paths import RDC, RESSTOCK
from city_base import City, load_run, clear_cache, meta  # noqa: E402,F401
from cities import CITIES  # noqa: E402

HC = f'{RESSTOCK}/project_national/housing_characteristics'
STATE = {'miami': 'FL', 'houston': 'TX', 'phoenix': 'AZ', 'atlanta': 'GA', 'losangeles': 'CA',
         'baltimore': 'MD', 'seattle': 'WA', 'chicago': 'IL', 'denver': 'CO', 'minneapolis': 'MN'}
SMALL_PV_MWAC = {'FL': 3388.7, 'TX': 3422.1, 'AZ': 3219.7, 'GA': 390.0, 'CA': 21372.2, 'MD': 1452.5,
                 'WA': 622.8, 'IL': 2241.9, 'CO': 1374.8, 'MN': 391.8}        # EIA EPM 6.2.B, Sep 2026
# EIA EPM 1.17.B, Jan-Sep 2026, GWh: (residential small-scale, all small-scale)
SMALL_PV_GWH = {'FL': (4119, 4523), 'TX': (4011, 4563), 'AZ': (3729, 4792), 'GA': (204, 517), 'CA': (20475, 30302),
                'MD': (1170, 1610), 'WA': (591, 707), 'IL': (1345, 2437), 'CO': (1530, 2005), 'MN': (297, 469)}
OWNER_SF = {'FL': 4055e3, 'TX': 5375e3, 'AZ': 1438e3, 'GA': 2133e3, 'CA': 6494e3, 'MD': 1405e3,
            'WA': 1562e3, 'IL': 2829e3, 'CO': 1252e3, 'MN': 1476e3}           # ResStock weights
# county-to-state ratio of PV adoption among eligible homes, from ResStock's Has PV.tsv (county-level installations to
# 2020). The values are inputs of the study; see docs/DATA.md.
K_CITY = {'miami': 1.040, 'houston': 0.669, 'phoenix': 1.059, 'atlanta': 0.820, 'losangeles': 0.510,
          'baltimore': 0.320, 'seattle': 0.866, 'chicago': 0.876, 'denver': 0.878, 'minneapolis': 1.168}
DC_TO_AC = 0.8256
HOST_SHARE = 1 / 3          # share of PV homes that host (largest surplus first)

_size = None


def state_mean_kw(st):
    global _size
    if _size is None:
        t = pd.read_csv(f'{HC}/PV System Size.tsv', sep='\t', comment='#', keep_default_na=False, dtype=str)
        t = t[t['Dependency=Has PV'] == 'Yes'].set_index('Dependency=State')
        opts = [c for c in t.columns if c.startswith('Option=') and 'kWDC' in c]
        kw = np.array([float(c.split('=')[1].split()[0]) for c in opts])
        p = t[opts].astype(float)
        _size = (p * kw).sum(1) / p.sum(1)
    return float(_size[st])


def adoption(key):
    st = STATE[key]
    res_share = SMALL_PV_GWH[st][0] / SMALL_PV_GWH[st][1]
    state = SMALL_PV_MWAC[st] * 1e3 / DC_TO_AC * res_share / state_mean_kw(st) / OWNER_SF[st]
    return dict(state=st, res_share=res_share, mean_kw=state_mean_kw(st), a_state=state, k_city=K_CITY[key],
                a=state * K_CITY[key])


class City4(City):
    def __init__(self, key, host_share=HOST_SHARE):
        super().__init__(key)
        self.ad = adoption(key); self.a = self.ad['a']
        bp = pd.Index(self.ids).get_indexer(self.eids)
        self.L0e = self.L0[bp]
        self.size_kw = self.m.loc[self.eids, 'pv_size'].str.extract(r'([\d.]+)')[0].astype(float).values
        n0 = self.L0e - self.pv_e
        self.exp0 = np.clip(-n0, 0, None).sum(1)                 # annual surplus without a server (kWh)
        order = np.argsort(-self.exp0, kind='stable')
        cw = np.cumsum(self.we[order]) / self.we.sum()
        self.top = np.zeros(len(self.eids), bool); self.top[order[cw <= host_share + 1e-9]] = True
        self.wh = self.a * self.we * self.top                    # expected host units per simulated home
        self.host_share = host_share

    # ---- city ----
    def pv_city(self, scen='today'):
        return self.a * (self.we @ self.pv_e) if scen == 'today' else super().pv_city(scen)

    def residential(self, scen='today'):
        return self.gross() - self.pv_city(scen)

    def fleet_kw(self, node_kw=1.0):
        return self.wh.sum() * node_kw

    def host_signal(self):
        """Aggregate net load of the host homes without servers (signal of the PV-following rule)."""
        return self.wh @ (self.L0e - self.pv_e)

    # ---- hosted runs ----
    def delta(self, run, ref_run=None, keys=('elec_total', 'it', 't_cond', 'unmet_c', 'unmet_h')):
        """Hosted minus unhosted for the eligible homes present in `run` (boolean mask `ok` over self.eids)."""
        ids, d = load_run(run, keys)
        pos = pd.Index(ids).get_indexer(self.eids); ok = pos >= 0; pos = pos[ok]
        rids, r = load_run(ref_run or 'stock_base', ('elec_total', 't_cond', 'unmet_c', 'unmet_h'))
        rp = pd.Index(rids).get_indexer(self.eids[ok]); assert (rp >= 0).all()
        return dict(ok=ok, eids=self.eids[ok], L0=r['elec_total'][rp], dL=d['elec_total'][pos] - r['elec_total'][rp],
                    it=d['it'][pos], t_cond=d['t_cond'][pos], t_cond0=r['t_cond'][rp], unmet_c=d['unmet_c'][pos],
                    unmet_c0=r['unmet_c'][rp], pv=self.pv_e[ok])

    def host_weights(self, ok, hosts='surplus'):
        """Expected host units per simulated home for the homes in mask `ok`; totals to the fleet size."""
        if hosts == 'surplus':
            w = self.wh[ok]
        else:                                                    # same fleet allocated at random to all eligible homes
            w = self.we[ok] * self.fleet_kw() / self.we.sum()
        assert w.sum() > 0
        return w * self.fleet_kw() / w.sum()                     # failed simulations: expectation over the rest
