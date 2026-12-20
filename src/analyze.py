"""Centralized against distributed placement of the same servers: the main analysis.
Servers are hosted in the PV homes with the largest surplus (reference: random eligible homes). The IT load of every
case is the same hour by hour in both placements (src/schedules.py); the script stops if the IT load simulated in
the homes differs from the schedule.

Outputs (results):
  summary.csv   city x case x placement: load-shape, energy and emission metrics (standard and export-limited accounting)
  hosts.csv     per host home: comfort and grid-connection metrics with the server in the data center (0) and at home (1)
  group.csv     the host homes' aggregate connection metrics
  monthly.csv   per host and month: server energy, heating displaced, cooling added, own PV used
  hostchar.csv  characteristics of the hosts next to all eligible homes
  selection.csv sensitivity to the share of PV homes that host (no load shifting)
  bounds.csv    share of the hosts' export a flexible load of k kW could absorb
  hourly_<city>.npz  hourly series for the figures
In every case the same PV systems are present in both placements; only the servers move.
"""
import os
import sys

import numpy as np
import pandas as pd

from paths import RDC
from city_model import City4, clear_cache, load_run  # noqa: E402
from cities import CITIES  # noqa: E402
from load_shape import shape_metrics  # noqa: E402
import common  # noqa: E402

OUT = f'{RDC}/results'
BIC_PUE = 1.10
FUEL_KEYS = {'heat_gas': 'Natural Gas', 'heat_prop': 'Propane', 'heat_oil': 'Fuel Oil'}
SCH5, DC5 = f'{RDC}/data/schedules', f'{RDC}/runs/dc'
# case: (home run, schedule file, data-center run dir, operation, f_b, hosts, unhosted reference run)
CASES = {
    'infl': ('homes_{c}__infl_fb50', SCH5 + '/{c}__infl_fb50.csv', DC5 + '/{c}__infl_fb50', 'no load shifting', .50, 'surplus', None),
    'vf': ('homes_{c}__vf_fb50', SCH5 + '/{c}__vf_fb50.csv', DC5 + '/{c}__vf_fb50', 'valley filling', .50, 'surplus', None),
    'pv': ('homes_{c}__pv_fb50', SCH5 + '/{c}__pv_fb50.csv', DC5 + '/{c}__pv_fb50', 'PV following', .50, 'surplus', None),
    'pv_fb25': ('homes_{c}__pv_fb25', SCH5 + '/{c}__pv_fb25.csv', DC5 + '/{c}__pv_fb25', 'PV following', .25, 'surplus', None),
    'pv_fb75': ('homes_{c}__pv_fb75', SCH5 + '/{c}__pv_fb75.csv', DC5 + '/{c}__pv_fb75', 'PV following', .75, 'surplus', None),
    'infl_ac40': ('homesac40_{c}__infl_fb50', SCH5 + '/{c}__infl_fb50.csv', DC5 + '/{c}__infl_fb50', 'no load shifting', .50, 'surplus', 'stock_ac40_base'),
    'infl_random': ('homes_{c}__infl_fb50', SCH5 + '/{c}__infl_fb50.csv', DC5 + '/{c}__infl_fb50', 'no load shifting', .50, 'random', None),
}
MONTH, HOD = common.MONTH, common.HOD
HEAT_E, COOL_E = ('heat_e', 'heat_fp', 'heat_hp_bk'), ('cool_e', 'cool_fp')


def ready(run):
    return os.path.exists(f'{common.PROC}/{run}/.extracted')


def enduse_delta(c, run, ref, eids, keys):
    """Hourly hosted-minus-unhosted sum of the given end-use arrays for homes `eids` (missing keys count as zero)."""
    ids, f = load_run(run, tuple(keys)); ib, f0 = load_run(ref or 'stock_base', tuple(keys))
    pos, pos0 = pd.Index(ids).get_indexer(eids), pd.Index(ib).get_indexer(eids)
    out = np.zeros((len(eids), 8760))
    for k in keys:
        a = f[k][pos] if k in f else 0.0
        b = f0[k][pos0] if k in f0 else 0.0
        out += np.nan_to_num(a) - np.nan_to_num(b)
    return out


def centralized(F, x, dc_dir, pue_target=None):
    dc = pd.read_csv(os.path.join(dc_dir, 'dc_hourly.csv'))
    r = (dc.fac_kw_per_kw / dc.it_kw_per_kw).values
    it = F * x
    if pue_target is not None:
        r = 1 + (pue_target - 1) * it.sum() / ((r - 1) @ it) * (r - 1)
    return it * r, it


def main(only=None):
    os.makedirs(OUT, exist_ok=True)
    big = pd.read_csv(f'{RDC}/data/samples/all_city.csv', usecols=['Building', 'Generation And Emissions Assessment Region'],
                      dtype=str).set_index('Building')
    char = pd.read_csv(f'{RDC}/data/samples/all_elig.csv', dtype=str, keep_default_na=False,
                       usecols=['Building', 'Heating Fuel', 'HVAC Heating Type', 'HVAC Cooling Type', 'Geometry Floor Area',
                                'Geometry Building Type RECS', 'Vintage'])
    char['Building'] = char.Building.astype(int); char = char.set_index('Building')
    EF = {k: common.cambium_factors(k) for k in ['LRMER_MidCase_15', 'LRMER_LowRECost_15', 'AER_MidCase_Avg']}
    rows, hosts, groups, monthly, hchar, selrows, bounds = [], [], [], [], [], [], []
    for key in (only or CITIES):
        c = City4(key); F = c.fleet_kw(); R = c.residential()
        reg = big.loc[c.ids.astype(str), 'Generation And Emissions Assessment Region'].value_counts().index[0]
        ef = {k: v[reg] for k, v in EF.items()}
        hourly = {'R': R, 'gross': c.gross()}
        wt = c.wh / c.wh.sum()                                   # average host home without a server (Fig. 2c)
        hourly['host_use'] = wt @ c.L0e; hourly['host_net'] = wt @ (c.L0e - c.pv_e)
        # ---- characteristics: hosts vs all eligible homes
        ch = char.loc[c.eids]
        for grp, w in [('eligible', c.we), ('hosts', c.we * c.top)]:
            av = lambda v: float(np.average(v, weights=w))  # noqa: E731
            pvk = c.pv_e.sum(1)
            hchar.append(dict(city=key, group=grp, n_sim=int((w > 0).sum()), units=w.sum() * (c.a if grp == 'hosts' else 1),
                              elec_heat=av(ch['Heating Fuel'] == 'Electricity'), gas_heat=av(ch['Heating Fuel'] == 'Natural Gas'),
                              heat_pump=av(ch['HVAC Heating Type'].str.contains('Heat Pump')),
                              no_ac=av(ch['HVAC Cooling Type'] == 'None'),
                              detached=av(ch['Geometry Building Type RECS'] == 'Single-Family Detached'),
                              pv_kw=av(c.size_kw), load_kwh=av(c.L0e.sum(1)), pv_kwh=av(pvk), surplus_kwh=av(c.exp0),
                              exp_share=float((w @ c.exp0) / (w @ pvk)),
                              pv_to_load=float((w @ pvk) / (w @ c.L0e.sum(1)))))
        dwell = dict(city=key, cz=CITIES[key]['cz'], units=c.w.sum(), eligible_units=c.we.sum(), eligible_share=c.we.sum() / c.w.sum(),
                     adoption=c.a, a_state=c.ad['a_state'], k_city=c.ad['k_city'], res_share=c.ad['res_share'],
                     pv_homes=c.a * c.we.sum(), hosts=F, fleet_mw=F / 1e3, res_peak_mw=R.max() / 1e3, res_min_mw=R.min() / 1e3,
                     gross_peak_mw=c.gross().max() / 1e3, pv_share=c.pv_city().sum() / c.gross().sum(),
                     peak_month=int(MONTH[R.argmax()]), peak_hour=int(HOD[R.argmax()]),
                     min_month=int(MONTH[R.argmin()]), min_hour=int(HOD[R.argmin()]))
        hchar.append(dict(group='city', **dwell))
        for case, (run_t, sch_t, dc_t, op, fb, hsel, ref) in CASES.items():
            run, sch, dcd = run_t.format(c=key), sch_t.format(c=key), dc_t.format(c=key)
            if not ready(run) or (ref and not ready(ref)) or not os.path.exists(f'{dcd}/dc_hourly.csv'):
                print('  skip', key, case); continue
            d = c.delta(run, ref); w = c.host_weights(d['ok'], hsel); keep = w > 0
            x = np.loadtxt(sch)
            assert np.abs(d['it'] - x[None, :]).max() < 2e-3, (key, case, 'home IT load differs from the schedule')
            inc_c, it_c = centralized(F, x, dcd)
            inc_b, _ = centralized(F, x, dcd, pue_target=BIC_PUE)
            inc_d, it_d = w @ d['dL'], w @ d['it']
            dF = {k: enduse_delta(c, run, ref, d['eids'], (k,)) for k in FUEL_KEYS}
            fk = sum(w @ v for v in dF.values()); fco2 = sum((w @ v) * common.FUEL_EF[FUEL_KEYS[k]] for k, v in dF.items())
            # export-limited accounting: exported PV has no use, the servers draw only the change in imports
            n0 = d['L0'] - d['pv']; n1 = n0 + d['dL']
            if hsel == 'surplus':
                inc_x = w @ (np.clip(n1, 0, None) - np.clip(n0, 0, None))
            else:
                inc_x = np.full(8760, np.nan)
            pk = R.argmax()
            for place, inc, it, fu, fc, incx in [('centralized', inc_c, it_c, 0 * fk, 0 * fco2, inc_c),
                                                 ('centralized_bic', inc_b, it_c, 0 * fk, 0 * fco2, inc_b),
                                                 ('distributed', inc_d, it_d, fk, fco2, inc_x)]:
                r = dict(city=key, cz=CITIES[key]['cz'], case=case, operation=op, f_b=fb, hosts=hsel, placement=place,
                         fleet_mw=F / 1e3, it_gwh=it.sum() / 1e6, elec_inc_gwh=inc.sum() / 1e6, fuel_inc_gwh=fu.sum() / 1e6,
                         grid_x_gwh=incx.sum() / 1e6, res_peak_mw=R.max() / 1e3, res_min_mw=R.min() / 1e3,
                         inc_at_res_peak_mw=inc[pk] / 1e3,
                         inc_midday_share=inc[(HOD >= 9) & (HOD < 16)].sum() / inc.sum())
                for k, v in ef.items():
                    r[f'co2_{k}_kt'] = (inc @ v + fc.sum()) / 1e6
                    r[f'co2x_{k}_kt'] = (incx @ v + fc.sum()) / 1e6
                r.update(shape_metrics(R + inc, R)); rows.append(r)
                hourly[f'{case}__{place}'] = inc
            if hsel != 'surplus':
                continue
            # ---- per-host metrics (hosts only)
            wk = w[keep]; n0k, n1k, pvk = n0[keep], n1[keep], d['pv'][keep]
            dheat = enduse_delta(c, run, ref, d['eids'][keep], HEAT_E); dcool = enduse_delta(c, run, ref, d['eids'][keep], COOL_E)
            dfuel = sum(v[keep] for v in dF.values())
            hm = {'pv_kwh': pvk.sum(1), 'it_kwh': d['it'][keep].sum(1), 'dl_kwh': d['dL'][keep].sum(1),
                  'dheat_e_kwh': dheat.sum(1), 'dcool_e_kwh': dcool.sum(1), 'dfuel_kwh': dfuel.sum(1),
                  'd_unmet_c_h': (d['unmet_c'][keep] - d['unmet_c0'][keep]).sum(1),
                  'd_tcond_p99_c': np.percentile(d['t_cond'][keep], 99, axis=1) - np.percentile(d['t_cond0'][keep], 99, axis=1)}
            for t, n in [('0', n0k), ('1', n1k)]:
                hm[f'exp{t}_kwh'] = np.clip(-n, 0, None).sum(1); hm[f'imp{t}_kwh'] = np.clip(n, 0, None).sum(1)
                hm[f'rev_pk{t}_kw'] = np.clip(-n, 0, None).max(1); hm[f'imp_pk{t}_kw'] = n.max(1)
                hm[f'exp_h{t}'] = (n < 0).sum(1)
            hosts.append(pd.DataFrame({'city': key, 'case': case, 'bldg': d['eids'][keep], 'w': wk, **hm}))
            ww = wk / wk.sum(); g0, g1 = ww @ n0k, ww @ n1k
            grp = {}
            for t, g in [('0', g0), ('1', g1)]:
                grp[f'g_rev_pk{t}_kw'] = max(-g.min(), 0); grp[f'g_exp{t}_kwh'] = np.clip(-g, 0, None).sum()
                grp[f'g_exp_h{t}'] = int((g < 0).sum()); grp[f'g_imp_pk{t}_kw'] = g.max()
            sp = np.where(np.isin(MONTH, [6, 7, 8, 9]), R, -np.inf).argmax()
            grp['unmet_at_summer_peak0'] = float(ww @ (d['unmet_c0'][keep][:, sp] > 0))
            groups.append({'city': key, 'case': case, **grp}); hourly[f'G0_{case}'] = g0; hourly[f'G1_{case}'] = g1
            hourly[f'x_{case}'] = x
            used = np.clip(-n0k, 0, None) - np.clip(-n1k, 0, None)            # own PV used by the server (export avoided)
            for m in range(1, 13):
                mm = MONTH == m
                monthly.append(dict(city=key, case=case, month=m, it_kwh=ww @ d['it'][keep][:, mm].sum(1),
                                    dl_kwh=ww @ d['dL'][keep][:, mm].sum(1), dheat_e_kwh=ww @ dheat[:, mm].sum(1),
                                    dcool_e_kwh=ww @ dcool[:, mm].sum(1), dfuel_kwh=ww @ dfuel[:, mm].sum(1),
                                    pv_used_kwh=ww @ used[:, mm].sum(1), pv_kwh=ww @ pvk[:, mm].sum(1),
                                    exp0_kwh=ww @ np.clip(-n0k[:, mm], 0, None).sum(1)))
            if case == 'infl':
                e0 = np.clip(-n0k, 0, None)
                b = dict(city=key)
                for kw in [1, 2, 3, 5]:
                    b[f'absorb_share_{kw}kw'] = (wk @ np.minimum(e0, kw)).sum() / (wk @ e0).sum()
                    b[f'rev_pk_left_{kw}kw'] = np.average(np.clip(e0 - kw, 0, None).max(1), weights=wk)
                bounds.append(b)
                # sensitivity to the share of PV homes that host (all eligible homes were simulated under this rule)
                order = np.argsort(-c.exp0[d['ok']], kind='stable'); wa = c.we[d['ok']]
                cw = np.cumsum(wa[order]) / wa.sum()
                dFa = sum(dF.values()).sum(1)
                for frac in [0.1, 0.2, 1 / 3, 0.5, 1.0]:
                    s = order[cw <= frac + 1e-9]; v = wa[s]
                    e0s, e1s = np.clip(-n0[s], 0, None).sum(1), np.clip(-n1[s], 0, None).sum(1)
                    selrows.append(dict(city=key, share=frac, n_sim=len(s), pv_kw=np.average(c.size_kw[d['ok']][s], weights=v),
                                        load_kwh=np.average(d['L0'][s].sum(1), weights=v), surplus_kwh=np.average(e0s, weights=v),
                                        self_suff=(v @ (e0s - e1s)) / (v @ d['dL'][s].sum(1)),
                                        exp_share0=(v @ e0s) / (v @ d['pv'][s].sum(1)), exp_share1=(v @ e1s) / (v @ d['pv'][s].sum(1)),
                                        elec_beyond_it=(v @ d['dL'][s].sum(1)) / (v @ d['it'][s].sum(1)) - 1,
                                        fuel_per_it=(v @ dFa[s]) / (v @ d['it'][s].sum(1))))
        np.savez_compressed(f'{OUT}/hourly_{key}.npz', **hourly)
        clear_cache('homes')
        print(key, 'done', flush=True)
    sfx = '' if only is None else '_part'
    pd.DataFrame(rows).to_csv(f'{OUT}/summary{sfx}.csv', index=False)
    pd.concat(hosts).to_csv(f'{OUT}/hosts{sfx}.csv', index=False)
    pd.DataFrame(groups).to_csv(f'{OUT}/group{sfx}.csv', index=False)
    pd.DataFrame(monthly).to_csv(f'{OUT}/monthly{sfx}.csv', index=False)
    pd.DataFrame(hchar).to_csv(f'{OUT}/hostchar{sfx}.csv', index=False)
    pd.DataFrame(selrows).to_csv(f'{OUT}/selection{sfx}.csv', index=False)
    pd.DataFrame(bounds).to_csv(f'{OUT}/bounds{sfx}.csv', index=False)


if __name__ == '__main__':
    main(sys.argv[1:] or None)
