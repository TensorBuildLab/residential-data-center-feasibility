"""Arguments of the ITEquipmentLoad measure for one city and case: runs/configs/measures/<city>__<case>.yml.

The yml points to the schedule files in data/schedules with absolute paths, so it is written on the machine that
runs the simulations.  Usage: python src/measure_yml.py            (every schedule file found in data/schedules)
"""
import glob
import os

from paths import RDC

SCH, MEAS = f'{RDC}/data/schedules', f'{RDC}/runs/configs/measures'
YML = """measures:
  - measure_dir_name: ITEquipmentLoad
    arguments:
      it_design_power_w: 1000
      location: conditioned space
      garage_fallback: outside
      constant_fraction: 1.0
      schedule_csv_path: {sch}
{rej}      fraction_radiant: 0.1
      end_use_subcategory: misc plug loads it equipment
"""


def write(key, case):
    """<city>__<case>__file.csv is the server's schedule on clock time; __rejfile.csv, where it exists, is the part
    of the load whose heat is rejected outdoors."""
    b = f'{SCH}/{key}__{case}'
    assert os.path.exists(b + '__file.csv'), b
    rej = f'      rejected_schedule_csv_path: {b}__rejfile.csv\n' if os.path.exists(b + '__rejfile.csv') else ''
    os.makedirs(MEAS, exist_ok=True)
    with open(f'{MEAS}/{key}__{case}.yml', 'w') as f:
        f.write(YML.format(sch=b + '__file.csv', rej=rej))


if __name__ == '__main__':
    files = sorted(glob.glob(f'{SCH}/*__file.csv'))
    for f in files:
        key, case = os.path.basename(f)[:-len('__file.csv')].split('__', 1)
        write(key, case)
    print(len(files), 'measure ymls ->', MEAS)
