"""Wrap src/make_config.py and trim timeseries outputs to what the study needs."""
import subprocess, sys, yaml
from paths import RDC
skip_base = '--skip-baseline' in sys.argv
args = [a for a in sys.argv[1:] if a != '--skip-baseline']
out = subprocess.check_output([sys.executable, f'{RDC}/src/make_config.py'] + args, text=True).strip().splitlines()[-1]
cfg = yaml.safe_load(open(out))
if skip_base:
    cfg.setdefault('baseline', {})['skip_sims'] = True
sor = cfg['workflow_generator']['args']['simulation_output_report']
if sor.get('timeseries_frequency'):
    for k in ['include_timeseries_airflows', 'include_timeseries_emission_fuels', 'include_timeseries_emission_end_uses',
              'include_timeseries_component_loads', 'include_timeseries_zone_conditions']:
        sor[k] = False
    sor['output_meters'] = [{'name': 'misc plug loads it equipment:InteriorEquipment:Electricity'}]
cfg['workflow_generator']['args']['emissions'] = [
    {'scenario_name': s, 'type': 'CO2e', 'elec_folder': f'data/emissions/cambium/2024/{s}'}
    for s in ['LRMER_MidCase_15', 'AER_MidCase_Avg']]
yaml.safe_dump(cfg, open(out, 'w'), sort_keys=False)
print(out)
