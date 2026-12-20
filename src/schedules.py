"""IT-load schedules with a consistent treatment of daylight saving time (DST).

All series are 8760 hourly values indexed in local STANDARD time, like every simulation output.
The home simulations (OpenStudio-HPXML) run their schedules on clock time: from 12 March to 5 November (standard-time
hours DST0..DST1) the value read in standard hour t is the schedule file's value at t+1. Arizona has no DST in the model.
Inference follows users' clock time, so in standard time it runs one hour earlier during DST. Batch work is placed
against a signal (load or net load) that is given in standard time. `to_file` converts a standard-time series into
the file that makes the home simulation realize it; `realized` is the inverse (what a file produces). Because one hour
is repeated when DST ends, the realized series is the official IT load x(t) used for the data center and the analysis.
"""
import sys
import numpy as np
from paths import RDC
import workload  # noqa: E402
DST0, DST1 = 1680, 7415
NO_DST = {'phoenix'}
PARAMS = workload.PARAMS


def realized(f, city):
    r = np.array(f, float)
    if city not in NO_DST:
        r[DST0:DST1 + 1] = np.asarray(f, float)[DST0 + 1:DST1 + 2]
    return r


def to_file(x, city):
    f = np.array(x, float)
    if city not in NO_DST:
        f[DST0 + 1:DST1 + 2] = np.asarray(x, float)[DST0:DST1 + 1]
    return f


def inference(city, f_b):
    """Inference power as a fraction of rated power, standard time (clock-time profile seen through DST)."""
    return realized(PARAMS['U'] * (1 - f_b) * workload.inference_norm(city), city)


def no_shift(city, f_b=0.5):
    return inference(city, f_b) + PARAMS['U'] * f_b


def valley(city, signal_kw, fleet_kw, f_b=0.5):
    """Daily water-filling of `signal_kw` (standard time) with the day's batch energy; returns x in standard time."""
    I = inference(city, f_b); B = 24 * PARAMS['U'] * f_b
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


def persistence(sig):
    s = np.asarray(sig, float).reshape(365, 24)
    return np.vstack([s[:1], s[:-1]]).ravel()
