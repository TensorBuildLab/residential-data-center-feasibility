"""Prepare an annual EnergyPlus data-center model for one city.

Base model: EnergyPlus v24.2.0 example 2ZoneDataCenterHVAC_wEconomizer.idf (air-side economizer,
direct + indirect evaporative cooling, chilled-water coil served by a water-cooled chiller and
variable-speed cooling tower, air-cooled ITE objects).

Changes made here (everything else is left as distributed):
  * full calendar-year 2007 run period (1 Jan = Monday), same calendar as the ResStock runs;
  * Site:Location and design days replaced by the city's TMY3 station .ddy
    (heating 99.6% DB; cooling 0.4% DB=>MCWB and 0.4% WB=>MCDB);
  * IT power multiplier (operation schedule) read from an 8760-row CSV (Schedule:File), CPU loading 1,
    so the data center runs the same hourly IT trajectory as the distributed fleet;
  * optional overrides of UPS design efficiency (see CONFIG);
  * hourly outputs for ITE CPU, ITE fans, UPS losses and facility electricity.

Usage: python prepare_dc.py <city_key> <schedule_csv> <out_idf> [--ups 0.96]
"""
import argparse
import os
import re
import zipfile

from paths import RDC, STATION_ZIPS as ZIPS
BASE = f'{RDC}/data/dc_model/2ZoneDataCenterHVAC_wEconomizer.idf'


def objects(text):
    """Yield (start, end, objtype) of every IDF object (comments stripped for parsing only)."""
    i, n = 0, len(text)
    out = []
    clean = re.sub(r'!.*', lambda m: ' ' * len(m.group(0)), text)
    while i < n:
        m = re.compile(r'\s*([A-Za-z][A-Za-z0-9:_\-]*)\s*,').match(clean, i)
        if not m:
            j = clean.find(';', i)
            if j < 0:
                break
            i = j + 1
            continue
        j = clean.find(';', m.end())
        out.append((m.start(1), j + 1, m.group(1)))
        i = j + 1
    return out


def drop(text, types):
    keep, last = [], 0
    for s, e, t in objects(text):
        if t.lower() in types:
            keep.append(text[last:s])
            last = e
    keep.append(text[last:])
    return ''.join(keep)


def ddy_objects(station_zip):
    z = zipfile.ZipFile(f'{ZIPS}/{station_zip}')
    name = [n for n in z.namelist() if n.endswith('.ddy')][0]
    ddy = z.read(name).decode('latin-1')
    loc = None
    dds = []
    for s, e, t in objects(ddy):
        body = ddy[s:e]
        if t == 'Site:Location':
            loc = body
        elif t == 'SizingPeriod:DesignDay':
            nm = body.split(',')[1]
            if ('Htg 99.6% Condns DB' in nm) or ('Clg .4% Condns DB=>MWB' in nm) or ('Clg .4% Condns WB=>MDB' in nm):
                dds.append(body)
    assert loc and len(dds) == 3, (station_zip, len(dds))
    return loc, dds


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('station_zip')
    ap.add_argument('schedule_csv')
    ap.add_argument('out_idf')
    ap.add_argument('--ups', type=float, default=None, help='UPS design efficiency override')
    a = ap.parse_args()
    t = open(BASE, encoding='latin-1').read()
    t = drop(t, {'runperiod', 'site:location', 'sizingperiod:designday', 'output:variable', 'output:meter',
                 'output:meter:meterfileonly', 'output:table:summaryreports', 'outputcontrol:table:style',
                 'output:variabledictionary', 'output:surfaces:drawing', 'output:sqlite'})
    # IT power trajectory: design-power multiplier (operation schedule) read from file; CPU loading = 1,
    # so hourly ITE power = design power x schedule x f(inlet temperature) and follows the fleet trajectory.
    op, cpu = 'Data Center Operation Schedule', 'Data Center CPU Loading Schedule'
    t = t.replace(f'Schedule:Constant,{op},Any Number,1.0;',
                  f'Schedule:File,\n    {op},\n    Any Number,\n    {os.path.abspath(a.schedule_csv)},\n'
                  f'    1,\n    0,\n    8760,\n    Comma,\n    No,\n    60;')
    assert os.path.abspath(a.schedule_csv) in t, 'operation schedule not replaced'
    for s_, e_, ty in objects(t):
        if ty == 'Schedule:Compact' and cpu in t[s_:e_]:
            t = t[:s_] + f'Schedule:Constant,{cpu},Any Number,1.0;' + t[e_:]
            break
    else:
        raise SystemExit('CPU schedule not found')
    if a.ups:
        t = re.sub(r'0\.9,(\s*!- Design Electric Power Supply Efficiency)', f'{a.ups},\\1', t)
    loc, dds = ddy_objects(a.station_zip)
    extra = [loc] + dds + [
        'RunPeriod,\n    Annual,\n    1,\n    1,\n    2007,\n    12,\n    31,\n    2007,\n    ,\n    Yes,\n    Yes,\n'
        '    No,\n    Yes,\n    Yes;',
        'Output:Meter,Electricity:Facility,Hourly;',
        'Output:Variable,*,ITE CPU Electricity Rate,Hourly;',
        'Output:Variable,*,ITE Fan Electricity Rate,Hourly;',
        'Output:Variable,*,ITE UPS Electricity Rate,Hourly;',
        'Output:Variable,Environment,Site Outdoor Air Drybulb Temperature,Hourly;',
        'Output:Variable,Environment,Site Outdoor Air Wetbulb Temperature,Hourly;',
        'Output:Table:SummaryReports,AllSummary;',
        'Output:SQLite,Simple;',
    ]
    t = t.rstrip() + '\n\n' + '\n\n'.join(extra) + '\n'
    open(a.out_idf, 'w', encoding='latin-1').write(t)


if __name__ == '__main__':
    main()
