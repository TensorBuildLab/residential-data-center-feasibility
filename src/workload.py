"""IT load of the servers: realistic hourly workload.

Inference (interactive work) follows the one-week hourly token rate of a public production trace of LLM inference
(2024; conversation and code-completion services combined by local day of the week and hour), mapped to power as
0.5 + 0.5 x load/peak (GPU power rises much less than proportionally with load) and normalized to mean 1. The
service is national, so the profile is in U.S. Central time and shifted to each city's local time. The week is
repeated over the simulation calendar (2007; 1 January is a Monday).
Batch work has a fixed daily energy; its timing is set by the operating rule.
Rules: 'inflexible' (no load shifting: batch at constant power) and 'valley' (daily water-filling of a forecast
signal). The load-shifting cases of the paper use schedules.py, which adds the handling of daylight saving time.
"""
import numpy as np
import pandas as pd

from paths import RDC
WEEK = f'{RDC}/data/workload/inference_week.csv'
PARAMS = dict(U=0.70, f_b=0.50)
TZ_SHIFT = {'miami': 1, 'atlanta': 1, 'baltimore': 1, 'houston': 0, 'chicago': 0, 'minneapolis': 0,
            'phoenix': -1, 'denver': -1, 'losangeles': -2, 'seattle': -2}   # local standard time minus CST


def inference_norm(city):
    w = pd.read_csv(WEEK).inference_power_norm.values          # 168 h, Monday 0:00 CST first
    w = np.roll(w, TZ_SHIFT[city])                             # CST hour h is local hour h + shift
    s = np.tile(w, 53)[:8760]                                   # 2007 starts on Monday
    return s / s.mean()


def schedule(rule, city, signal_kw=None, fleet_kw=None, params=PARAMS):
    """8760-h fleet power as a fraction of rated power."""
    I = params['U'] * (1 - params['f_b']) * inference_norm(city)
    assert I.max() <= 1
    B = 24 * params['U'] * params['f_b']                         # batch energy per day (rated-hours)
    if rule == 'inflexible':
        x = I + B / 24
        assert x.max() <= 1 + 1e-9
        return x
    assert rule == 'valley'
    L = np.asarray(signal_kw, float) / fleet_kw
    y = np.zeros(8760)
    for d in range(365):
        sl = slice(24 * d, 24 * d + 24)
        base, cap = L[sl] + I[sl], 1 - I[sl]
        lo, hi = base.min(), (base + cap).max()
        for _ in range(100):
            lam = 0.5 * (lo + hi)
            e = np.clip(lam - base, 0, cap).sum()
            lo, hi = (lam, hi) if e < B else (lo, lam)
        y[sl] = np.clip(hi - base, 0, cap)
        y[sl] *= B / y[sl].sum()
    return I + y
