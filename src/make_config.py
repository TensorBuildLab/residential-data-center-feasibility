"""Generate a buildstockbatch (local) project yml for this project.

Examples
  python src/make_config.py --name samp_cities --n 2000000                       # national quota sample
  python src/make_config.py --name stock_base --n 29604 --sample data/samples/all_city.csv   # a given sample
  python src/make_config.py --name test --n 4 --sample s.csv --measures-yml runs/configs/measures/denver__pv_fb50.yml

Output: runs/configs/<name>.yml with output_directory runs/<name>.
"""
import argparse
import math
import os
import re

import yaml

from paths import RDC, RESSTOCK, WEATHER_ZIP
TEMPLATE = f'{RESSTOCK}/project_national/national_baseline.yml'
NATIONAL_UNITS = 139647020  # ACS 2021 5-yr B25001 (from national_baseline.yml)


def state_units(state):
    """State dwelling units = national total x sum of State.tsv sampling probabilities for that state."""
    p = 0.0
    with open(f'{RESSTOCK}/project_national/housing_characteristics/State.tsv') as f:
        next(f)
        for line in f:
            cols = line.rstrip('\n').split('\t')
            if cols[0].startswith(f'{state}, '):
                p += float(cols[-1])
    return round(p * NATIONAL_UNITS)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--name', required=True, help='lowercase, [a-z0-9_]')
    ap.add_argument('--n', type=int, required=True, help='number of buildings (n_datapoints)')
    ap.add_argument('--state', default=None, help='restrict to a state, e.g. AZ (residential_quota_downselect)')
    ap.add_argument('--fast-downselect', action='store_true',
                    help='with --state: skip the 350k-sample pre-pass (resample: false); samples ceil(n/state_share) '
                         'national buildings and keeps those in the state (~n, not exactly n)')
    ap.add_argument('--sample', default=None, help='existing buildstock.csv to reuse (precomputed sampler)')
    ap.add_argument('--weather-zip', default=WEATHER_ZIP)
    ap.add_argument('--upgrades-yml', default=None, help='yml file with a top-level "upgrades:" list')
    ap.add_argument('--measures-yml', default=None, help='yml file with a top-level "measures:" list (custom model measures)')
    ap.add_argument('--no-timeseries', action='store_true', help='annual outputs only')
    a = ap.parse_args()
    assert re.fullmatch(r'[a-z][a-z0-9_]*', a.name), 'name must match [a-z][a-z0-9_]*'

    cfg = yaml.safe_load(open(TEMPLATE))
    cfg['buildstock_directory'] = os.environ.get('BSD') or RESSTOCK   # BSD: a ResStock copy for a parallel chain
    cfg['project_directory'] = 'project_national'
    cfg['output_directory'] = f'{RDC}/runs/{a.name}'
    cfg.pop('weather_files_url', None)
    cfg['weather_files_path'] = a.weather_zip

    if a.sample:
        cfg['sampler'] = {'type': 'precomputed', 'args': {'sample_file': os.path.abspath(a.sample)}}
        # precomputed: n_datapoints is the number of rows in the csv
    elif a.state and a.fast_downselect:
        n_nat = math.ceil(a.n * NATIONAL_UNITS / state_units(a.state))
        cfg['sampler'] = {'type': 'residential_quota_downselect',
                          'args': {'n_datapoints': n_nat, 'logic': f'State|{a.state}', 'resample': False}}
    elif a.state:
        cfg['sampler'] = {'type': 'residential_quota_downselect',
                          'args': {'n_datapoints': a.n, 'logic': f'State|{a.state}', 'resample': True}}
    else:
        cfg['sampler'] = {'type': 'residential_quota', 'args': {'n_datapoints': a.n}}
    cfg['baseline']['n_buildings_represented'] = state_units(a.state) if a.state else NATIONAL_UNITS

    wg = cfg['workflow_generator']['args']
    if a.no_timeseries:
        sor = wg['simulation_output_report']
        for k in list(sor):
            if k.startswith('include_timeseries'):
                sor[k] = False
        sor.pop('timeseries_frequency', None)
    if a.measures_yml:
        wg['measures'] = yaml.safe_load(open(a.measures_yml))['measures']
    if a.upgrades_yml:
        cfg['upgrades'] = yaml.safe_load(open(a.upgrades_yml))['upgrades']

    out = f'{RDC}/runs/configs/{a.name}.yml'
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, 'w') as f:
        yaml.safe_dump(cfg, f, sort_keys=False)
    print(out)


if __name__ == '__main__':
    main()
