"""Build, run and post-process the EnergyPlus data-center model for one city and one IT schedule.

Usage: python run_dc.py <city_key> <schedule_csv> <run_dir> [--ups 0.96]
Writes <run_dir>/dc_hourly.csv with columns:
  it_kw_per_kw  (ITE CPU + ITE fans, per kW of design IT power)
  fac_kw_per_kw (facility electricity per kW of design IT power)
  ups_kw_per_kw, oat_c, owb_c
"""
import argparse
import os
import sqlite3
import subprocess
import sys

import numpy as np
import pandas as pd

from paths import RDC, ENERGYPLUS as EP, county_epw
from cities import CITIES  # noqa: E402


def series(con, name, key=None):
    q = ('SELECT d.Value FROM ReportData d JOIN ReportDataDictionary k ON d.ReportDataDictionaryIndex=k.ReportDataDictionaryIndex '
         'JOIN Time t ON d.TimeIndex=t.TimeIndex WHERE k.Name=? AND t.EnvironmentPeriodIndex=(SELECT MAX(EnvironmentPeriodIndex) FROM Time)')
    args = [name]
    if key is not None:
        q += ' AND k.KeyValue=?'
        args.append(key)
    q += ' ORDER BY d.TimeIndex'
    return np.array([r[0] for r in con.execute(q, args)])


def keyed_sum(con, name):
    keys = [r[0] for r in con.execute('SELECT DISTINCT KeyValue FROM ReportDataDictionary WHERE Name=?', [name])]
    return sum(series(con, name, k) for k in keys)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('city')
    ap.add_argument('schedule_csv')
    ap.add_argument('run_dir')
    ap.add_argument('--ups', type=float, default=None)
    ap.add_argument('--post-only', action='store_true')
    a = ap.parse_args()
    c = CITIES[a.city]
    os.makedirs(a.run_dir, exist_ok=True)
    idf = os.path.join(a.run_dir, 'in.idf')
    cmd = [sys.executable, f'{RDC}/src/prepare_dc.py', c['station_zip'], a.schedule_csv, idf]
    if a.ups:
        cmd += ['--ups', str(a.ups)]
    subprocess.run(cmd, check=True)
    epw = county_epw(c['county'])
    if not (a.post_only and os.path.exists(os.path.join(a.run_dir, 'eplusout.sql'))):
        with open(os.path.join(a.run_dir, 'ep.log'), 'w') as log:
            subprocess.run([EP, '-w', epw, '-d', a.run_dir, idf], check=True, stdout=log, stderr=log)
    con = sqlite3.connect(os.path.join(a.run_dir, 'eplusout.sql'))
    # design IT power = 200 W/m2 x zone floor areas
    area = sum(r[0] for r in con.execute("SELECT FloorArea FROM Zones WHERE ZoneName IN ('WEST ZONE','EAST ZONE')"))
    p_design_kw = 0.2 * area
    cpu = keyed_sum(con, 'ITE CPU Electricity Rate') / 1000
    fan = keyed_sum(con, 'ITE Fan Electricity Rate') / 1000
    ups = keyed_sum(con, 'ITE UPS Electricity Rate') / 1000
    fac = series(con, 'Electricity:Facility') / 3.6e6  # J per hour -> kWh = kW avg
    oat = series(con, 'Site Outdoor Air Drybulb Temperature')
    owb = series(con, 'Site Outdoor Air Wetbulb Temperature')
    assert len(fac) == 8760, len(fac)
    df = pd.DataFrame({'it_kw_per_kw': (cpu + fan) / p_design_kw, 'fac_kw_per_kw': fac / p_design_kw,
                       'ups_kw_per_kw': ups / p_design_kw, 'oat_c': oat, 'owb_c': owb})
    df.to_csv(os.path.join(a.run_dir, 'dc_hourly.csv'), index=False)
    pue = df.fac_kw_per_kw.sum() / df.it_kw_per_kw.sum()
    h = df.fac_kw_per_kw / df.it_kw_per_kw
    print(f'{a.city}: design IT {p_design_kw:.1f} kW; annual PUE {pue:.3f}; hourly PUE p5 {h.quantile(.05):.3f} '
          f'p50 {h.median():.3f} p95 {h.quantile(.95):.3f} max {h.max():.3f}')


if __name__ == '__main__':
    main()
