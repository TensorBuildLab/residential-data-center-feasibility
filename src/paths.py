"""Locations used by every script.

The repository root is found from this file's position; set RDC_ROOT to use another working folder.
Third-party tools are expected under tools/ (see docs/INSTALL.md); each can be redirected with an
environment variable.
"""
import os
import zipfile

RDC = os.environ.get('RDC_ROOT') or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESSTOCK = os.environ.get('RESSTOCK_DIR') or f'{RDC}/tools/resstock'            # ResStock 2025 Release 1 checkout
# county weather: the archive rebuilt for the paper if it exists (scripts/weather/build_paper_weather.py),
# otherwise the official one
_W = f'{RDC}/tools/weather/Buildstock_TMY3_FIPS'
WEATHER_ZIP = os.environ.get('WEATHER_ZIP') or (f'{_W}_paper.zip' if os.path.exists(f'{_W}_paper.zip') else f'{_W}.zip')
EPW_DIR = WEATHER_ZIP[:-4] + '_epw'                                             # single county files, unzipped on demand
STATION_ZIPS = f'{RDC}/tools/weather/tmy3_stations/zips'                        # TMY3 station archives (design days)
ENERGYPLUS = os.environ.get('ENERGYPLUS_EXE') or f'{RDC}/tools/openstudio-3.9.0/EnergyPlus/energyplus'


def county_epw(county):
    """Path of a county weather file (e.g. G0800310.epw); taken from the weather zip on first use."""
    f = f'{EPW_DIR}/{county}.epw'
    if not os.path.exists(f):
        os.makedirs(EPW_DIR, exist_ok=True)
        with zipfile.ZipFile(WEATHER_ZIP) as z:
            name = [n for n in z.namelist() if os.path.basename(n) == f'{county}.epw'][0]
            with open(f, 'wb') as out:
                out.write(z.read(name))
    return f
