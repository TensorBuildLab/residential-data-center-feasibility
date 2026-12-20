"""Rebuild the county weather files that were used for the paper.

When the simulations were run (November 2026) the official archive of county TMY3 files for ResStock
(Buildstock_TMY3_FIPS.zip, data.nlr.gov) could not be downloaded. The county files were therefore rebuilt from the
TMY3 station files of climate.onebuilding.org, each county taking the station whose hourly dry-bulb temperature and
global horizontal irradiance equal those of the county weather published with ResStock (OEDI, ResStock 2024 TMY3
release 2). One of the 13 counties of the study, Hennepin County (Minneapolis), had no station that matched; its
file is the nearest station's file with dry bulb, dew point, relative humidity, irradiance and wind replaced by
the published county values.

The rebuilt files use the same stations as the official ones and agree with them in dry-bulb temperature, global
irradiance and wind; they differ slightly in infrared sky radiation, in direct irradiance for a few hundred hours
and, for some stations, in dew point (docs/DATA.md gives the numbers and the effect on the results).

This script writes
  tools/weather/paper_epw/G<FIPS>.epw             the 13 county files, checked against data/weather/paper_epw.sha256
  tools/weather/Buildstock_TMY3_FIPS_paper.zip    the official archive with these 13 files replaced
Run scripts/install_tools.sh first (official archive and station archives).
"""
import hashlib
import io
import os
import shutil
import subprocess
import sys
import zipfile

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
W = f'{ROOT}/tools/weather'
ZIPS, OUT = f'{W}/tmy3_stations/zips', f'{W}/paper_epw'
OFFICIAL, PAPER = f'{W}/Buildstock_TMY3_FIPS.zip', f'{W}/Buildstock_TMY3_FIPS_paper.zip'
OEDI = ('https://oedi-data-lake.s3.amazonaws.com/nrel-pds-building-stock/end-use-load-profiles-for-us-building-stock/'
        '2024/resstock_tmy3_release_2/weather/state={st}/{county}_TMY3.csv')


def station_epw(station_zip):
    with zipfile.ZipFile(f'{ZIPS}/{os.path.basename(station_zip)}') as z:
        return z.read([n for n in z.namelist() if n.lower().endswith('.epw')][0])


def dewpoint(t, rh):
    rh = np.clip(rh, 1, 100)                                  # Magnus formula, degC
    a, b = 17.625, 243.04
    g = np.log(rh / 100.0) + a * t / (b + t)
    return b * g / (a - g)


def synthesize(template, county, state):
    """Station file with the hourly values of the published county weather (columns of the OEDI csv: date_time,
    dry bulb, relative humidity, wind speed, wind direction, global, direct normal and diffuse irradiance)."""
    url = OEDI.format(st=state, county=county)
    c = pd.read_csv(io.BytesIO(subprocess.run(['curl', '-s', '--fail', '--max-time', '300', url],
                                              capture_output=True, check=True).stdout))
    lines = template.decode('latin-1').splitlines()
    header, rows = lines[:8], [l for l in lines[8:] if l.strip()]
    assert len(rows) == 8760 == len(c)
    tdb, rh = c.iloc[:, 1].to_numpy(float), c.iloc[:, 2].to_numpy(float)
    tdp = dewpoint(tdb, rh)
    new = []
    for i, r in enumerate(rows):
        f = r.split(',')
        f[6], f[7], f[8] = f'{tdb[i]:.1f}', f'{tdp[i]:.1f}', f'{int(round(rh[i]))}'
        f[13], f[14], f[15] = (f'{int(round(c.iloc[i, k]))}' for k in (5, 6, 7))
        f[20], f[21] = f'{int(round(c.iloc[i, 4]))}', f'{c.iloc[i, 3]:.1f}'
        new.append(','.join(f))
    return ('\r\n'.join(header + new) + '\r\n').encode('latin-1')


def main():
    os.makedirs(OUT, exist_ok=True)
    want = dict(l.split()[::-1] for l in open(f'{ROOT}/data/weather/paper_epw.sha256'))
    st = pd.read_csv(f'{ROOT}/data/weather/county_stations.csv')
    bad = 0
    for r in st.itertuples():
        data = station_epw(r.station_zip)
        if r.method == 'synthesized':
            data = synthesize(data, r.county, r.name[:2])
        with open(f'{OUT}/{r.county}.epw', 'wb') as f:
            f.write(data)
        ok = hashlib.sha256(data).hexdigest() == want[f'{r.county}.epw']
        bad += not ok
        print(f'{r.county}  {r.name:24s} {r.method:11s} {"identical to the file used for the paper" if ok else "DIFFERS from the file used for the paper"}')
    if bad:
        print(f'{bad} file(s) differ: the station source has changed since the paper. Results will differ slightly.')
    if '--no-zip' in sys.argv:
        return
    # the official archive with the 13 county files replaced (the files are at the top level of the archive)
    shutil.copy(OFFICIAL, PAPER + '.part.zip')
    subprocess.run(['zip', '-q', '-j', PAPER + '.part.zip'] + [f'{OUT}/{c}.epw' for c in st.county], check=True)
    os.replace(PAPER + '.part.zip', PAPER)
    print('wrote', PAPER)


if __name__ == '__main__':
    main()
