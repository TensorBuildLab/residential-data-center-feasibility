"""Convert a ResStock run's hourly parquet into compact per-variable arrays [n_bldg, 8760] (float32, kWh or degC).

Usage: python extract.py <run_name> [<run_name> ...]
Output: data/processed/<run>/up<NN>.npz  (+ meta.parquet with annual results, one per run)
"""
import glob, os, sys
import numpy as np, pandas as pd, pyarrow.parquet as pq

from paths import RDC
J2KWH = 1 / 3.6e6
KBTU2KWH = 0.29307107
COLS = {  # out_name: (parquet column, scale, offset)  -> kWh unless noted
    'elec_total': ('fuel_use__electricity__total__kwh', 1, 0),
    'elec_net': ('fuel_use__electricity__net__kwh', 1, 0),
    'pv': ('end_use__electricity__pv__kwh', -1, 0),           # ResStock PV is negative; store positive generation
    'it': ('misc_plug_loads_it_equipment_interiorequipment_electricity__j', J2KWH, 0),
    'heat_e': ('end_use__electricity__heating__kwh', 1, 0),
    'heat_fp': ('end_use__electricity__heating_fans_pumps__kwh', 1, 0),
    'heat_hp_bk': ('end_use__electricity__heating_heat_pump_backup__kwh', 1, 0),
    'cool_e': ('end_use__electricity__cooling__kwh', 1, 0),
    'cool_fp': ('end_use__electricity__cooling_fans_pumps__kwh', 1, 0),
    'heat_gas': ('end_use__natural_gas__heating__kbtu', KBTU2KWH, 0),
    'heat_prop': ('end_use__propane__heating__kbtu', KBTU2KWH, 0),
    'heat_oil': ('end_use__fuel_oil__heating__kbtu', KBTU2KWH, 0),
    'fuel_gas': ('fuel_use__natural_gas__total__kbtu', KBTU2KWH, 0),
    'hw_load': ('load__hot_water__delivered__kbtu', KBTU2KWH, 0),
    'hw_e': ('end_use__electricity__hot_water__kwh', 1, 0),
    'load_heat': ('load__heating__delivered__kbtu', KBTU2KWH, 0),
    'load_cool': ('load__cooling__delivered__kbtu', KBTU2KWH, 0),
    't_cond': ('temperature__conditioned_space__f', 5 / 9, -32 * 5 / 9),
    't_garage': ('temperature__garage__f', 5 / 9, -32 * 5 / 9),
    't_out': ('weather__drybulb_temperature__f', 5 / 9, -32 * 5 / 9),
    't_wb': ('weather__wetbulb_temperature__f', 5 / 9, -32 * 5 / 9),
    'unmet_c': ('unmet_hours__cooling__hr', 1, 0),
    'unmet_h': ('unmet_hours__heating__hr', 1, 0),
    'co2_lrmer': ('emissions__co2e__lrmer_midcase_15__total__lb', 0.45359237, 0),  # kg
    'co2_aer': ('emissions__co2e__aer_midcase_avg__total__lb', 0.45359237, 0),
}


def extract_upgrade(files, outfile):
    names = set(pq.read_schema(files[0]).names)
    present = {k: v for k, v in COLS.items() if v[0] in names}
    tbl = pd.concat([pd.read_parquet(f, columns=[v[0] for v in present.values()]) for f in files])
    bids = tbl.index.values
    order = np.argsort(bids, kind='stable')
    tbl = tbl.iloc[order]; bids = bids[order]
    ub, counts = np.unique(bids, return_counts=True)
    assert (counts == 8760).all(), f'unexpected rows per building: {set(counts)}'
    arrs = {'bldg_id': ub}
    for k, (c, s, o) in present.items():
        arrs[k] = (tbl[c].values.astype(np.float64) * s + o).astype(np.float32).reshape(len(ub), 8760)
    np.savez(outfile, **arrs)
    return len(ub), sorted(present)


def main(run):
    src = f'{RDC}/runs/{run}'
    dst = f'{RDC}/data/processed/{run}'
    os.makedirs(dst, exist_ok=True)
    metas = []
    for rc in sorted(glob.glob(f'{src}/results_csvs/results_up*.csv.gz')):
        up = int(rc.split('_up')[-1][:2])
        m = pd.read_csv(rc, low_memory=False); m['upgrade'] = up; metas.append(m)
        files = sorted(glob.glob(f'{src}/parquet/timeseries/upgrade={up}/*.parquet'))
        if files:
            n, vs = extract_upgrade(files, f'{dst}/up{up:02d}.npz')
            print(run, up, n, 'bldgs', vs)
    pd.concat(metas).to_parquet(f'{dst}/meta.parquet')


if __name__ == '__main__':
    for r in sys.argv[1:]:
        main(r)
