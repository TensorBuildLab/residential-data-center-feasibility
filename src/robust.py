"""Robustness analysis of the main assumptions (-> results/robust.csv, long format: city, block, case, placement, metric, value).

Blocks
  rej   seasonal heat rejection: server heat rejected outdoors when the outdoor temperature exceeds 18 C (cases rej_infl, rej_pv)
  tot   peaks measured on the residential + commercial load (ComStock), and valley filling of that load (case vftot)
  pers  load shifting with a persistence (previous-day) forecast (cases vfpers, pvpers)
  top   load added in the 100 highest hours of the residential load instead of the single peak hour
  ef    other emission scenarios (25-year levelization, high renewable cost)
All values per MW of rated server power or per unit of IT energy.
"""
import os, sys
import numpy as np
import pandas as pd
from paths import RDC
from city_model import City4, clear_cache  # noqa: E402
import analyze as A  # noqa: E402
from load_shape import SUMMER, WINTER  # noqa: E402
import common  # noqa: E402
OUT = f'{RDC}/results'
S5, D5 = f'{RDC}/data/schedules', f'{RDC}/runs/dc'
MAIN = ['baltimore', 'seattle', 'chicago', 'denver', 'minneapolis']
_c = lambda run, k: (run, S5 + '/{c}__' + k + '.csv', D5 + '/{c}__' + k)  # noqa: E731   (home run, IT schedule, data-center run)
CASES = {
    'infl': _c('homes_{c}__infl_fb50', 'infl_fb50'), 'vf': _c('homes_{c}__vf_fb50', 'vf_fb50'), 'pv': _c('homes_{c}__pv_fb50', 'pv_fb50'),
    'rej_infl': _c('homes_{c}__rej_infl', 'rej_infl'), 'rej_pv': _c('homes_{c}__rej_pv', 'rej_pv'),
    'vftot': _c('homes_{c}__vftot_fb50', 'vftot_fb50'), 'vfpers': _c('homes_{c}__vfpers_fb50', 'vfpers_fb50'),
    'pvpers': _c('homes_{c}__pvpers_fb50', 'pvpers_fb50'),
}
EFK = ['LRMER_MidCase_15', 'LRMER_MidCase_25', 'LRMER_HighRECost_15', 'LRMER_LowRECost_15']
clip0 = lambda a: np.clip(a, 0, None)  # noqa: E731


def load_case(c, key, case):
    run, sch, dcd = [t.format(c=key) for t in CASES[case]]
    if not A.ready(run) or not os.path.exists(f'{dcd}/dc_hourly.csv'):
        return None
    d = c.delta(run); w = c.host_weights(d['ok']); keep = w > 0; F = c.fleet_kw()
    x = np.loadtxt(sch)
    assert np.abs(d['it'] - x[None, :]).max() < 2e-3, (key, case, 'home IT load differs from the schedule')
    inc_c, it_c = A.centralized(F, x, dcd); inc_b, _ = A.centralized(F, x, dcd, pue_target=A.BIC_PUE)
    dF = {k: A.enduse_delta(c, run, None, d['eids'], (k,)) for k in A.FUEL_KEYS}
    fuel = sum(w @ v for v in dF.values()); fco2 = sum((w @ v) * common.FUEL_EF[A.FUEL_KEYS[k]] for k, v in dF.items())
    n0 = d['L0'] - d['pv']; n1 = n0 + d['dL']; wk = w[keep] / w[keep].sum()
    e = d['eids'][keep]
    o = dict(F=F, x=x, inc={'centralized': inc_c, 'centralized_bic': inc_b, 'distributed': w @ d['dL']},
             it={'centralized': it_c, 'centralized_bic': it_c, 'distributed': w @ d['it']},
             fuel=fuel, fco2=fco2, inc_x=w @ (clip0(n1) - clip0(n0)), n_sim=int(keep.sum()), n_host=int((c.wh > 0).sum()),
             own_pv=float((wk @ (clip0(-n0[keep]) - clip0(-n1[keep])).sum(1)) / (wk @ d['dL'][keep].sum(1))),
             unmet=float(wk @ (d['unmet_c'][keep] - d['unmet_c0'][keep]).sum(1)),
             gt50=float(wk @ ((d['unmet_c'][keep] - d['unmet_c0'][keep]).sum(1) > 50)),
             p99=float(wk @ (np.percentile(d['t_cond'][keep], 99, axis=1) - np.percentile(d['t_cond0'][keep], 99, axis=1))),
             dcool=float(wk @ A.enduse_delta(c, run, None, e, A.COOL_E).sum(1)), dheat_e=float(wk @ A.enduse_delta(c, run, None, e, A.HEAT_E).sum(1)),
             it_host=float(wk @ d['it'][keep].sum(1)))
    return o


def peaks(inc, base, F):
    L = base + inc
    out = {'dpeak': (L.max() - base.max()) / F, 'dpeak_summer': (L[SUMMER].max() - base[SUMMER].max()) / F,
           'dpeak_winter': (L[WINTER].max() - base[WINTER].max()) / F, 'dmin': (L.min() - base.min()) / F}
    day, b = L.reshape(365, 24), base.reshape(365, 24)
    out['dptv'] = ((day.max(1) - day.min(1)).mean() - (b.max(1) - b.min(1)).mean()) / F
    return out


def main(cities):
    rows = []
    add = lambda city, block, case, place, **kv: rows.extend(dict(city=city, block=block, case=case, placement=place, metric=k, value=float(v)) for k, v in kv.items())  # noqa: E731
    big = pd.read_csv(f'{RDC}/data/samples/all_city.csv', usecols=['Building', 'Generation And Emissions Assessment Region'], dtype=str).set_index('Building')
    EF = {k: common.cambium_factors(k) for k in EFK}
    for key in cities:
        c = City4(key); F = c.fleet_kw(); R = c.residential()
        reg = big.loc[c.ids.astype(str), 'Generation And Emissions Assessment Region'].value_counts().index[0]
        ef = {k: v[reg] for k, v in EF.items()}
        T = None
        if os.path.exists(f'{OUT}/commercial_{key}.csv'):
            C = pd.read_csv(f'{OUT}/commercial_{key}.csv').commercial_kw.values; T = R + C
            add(key, 'tot', 'none', 'city', res_gwh=R.sum() / 1e6, com_gwh=C.sum() / 1e6, res_peak_mw=R.max() / 1e3, tot_peak_mw=T.max() / 1e3,
                com_peak_mw=C.max() / 1e3, res_peak_month=common.MONTH[R.argmax()], res_peak_hour=common.HOD[R.argmax()],
                tot_peak_month=common.MONTH[T.argmax()], tot_peak_hour=common.HOD[T.argmax()], tot_peak_weekday=common.WEEKDAY[T.argmax()],
                tot_min_month=common.MONTH[T.argmin()], tot_min_hour=common.HOD[T.argmin()],
                tot_speak_hour=common.HOD[np.where(SUMMER, T, -np.inf).argmax()], tot_wpeak_hour=common.HOD[np.where(WINTER, T, -np.inf).argmax()],
                res_speak_hour=common.HOD[np.where(SUMMER, R, -np.inf).argmax()], res_wpeak_hour=common.HOD[np.where(WINTER, R, -np.inf).argmax()])
        top = {'all': np.argsort(-R)[:100], 'summer': np.argsort(-np.where(SUMMER, R, -np.inf))[:100], 'winter': np.argsort(-np.where(WINTER, R, -np.inf))[:100]}
        for case in CASES:
            o = load_case(c, key, case)
            if o is None:
                print('  skip', key, case); continue
            for place, inc in o['inc'].items():
                it = o['it'][place]; home = place == 'distributed'
                fu, fc = (o['fuel'], o['fco2']) if home else (0 * inc, 0 * inc)
                m = dict(elec_beyond_it=inc.sum() / it.sum() - 1, fuel_per_it=fu.sum() / it.sum(), energy_beyond_it=(inc.sum() + fu.sum()) / it.sum() - 1)
                for k, v in ef.items():
                    m[f'co2_{k}'] = (inc @ v + fc.sum()) / it.sum()
                    if home:
                        m[f'co2x_{k}'] = (o['inc_x'] @ v + fc.sum()) / it.sum()
                blk = 'rej' if case in ('infl', 'pv', 'rej_infl', 'rej_pv') else 'case'
                add(key, 'energy', case, place, **m)
                add(key, 'res', case, place, **peaks(inc, R, F))
                if T is not None:
                    add(key, 'tot', case, place, **peaks(inc, T, F))
                add(key, 'top', case, place, **{f'top100_{k}': inc[v].mean() / F for k, v in top.items()})
            add(key, 'host', case, 'distributed', own_pv=o['own_pv'], unmet_h=o['unmet'], share_gt50h=o['gt50'], d_p99_c=o['p99'],
                dcool_per_it=o['dcool'] / o['it_host'], dheat_e_per_it=o['dheat_e'] / o['it_host'], n_sim=o['n_sim'], n_host=o['n_host'])
            clear_cache('homes_')
        tf = f'{common.PROC}/homes_{key}__rej_infl/up00.npz'      # outdoor temperature seen by the homes
        if os.path.exists(tf):
            t = np.asarray(np.load(tf)['t_out']); t = t[0] if t.ndim == 2 else t
            add(key, 'weather', 'none', 'city', hours_above_18=(t > 18).sum(), hours_above_35=(t > 35).sum(), t_max=t.max())
        clear_cache(); print(key, 'done', flush=True)
    return pd.DataFrame(rows)


if __name__ == '__main__':
    cities = sys.argv[1:] or MAIN + ['phoenix']
    df = main(cities)
    f = f'{OUT}/robust.csv'
    if sys.argv[1:] and os.path.exists(f):
        old = pd.read_csv(f); df = pd.concat([old[~old.city.isin(cities)], df])
    df.to_csv(f, index=False); print(len(df), 'rows ->', f)
