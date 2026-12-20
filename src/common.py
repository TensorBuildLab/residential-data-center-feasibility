"""Shared constants: calendar of the simulation year, fuel emission factors, Cambium hourly emission factors."""
import os

import numpy as np
import pandas as pd

from paths import RDC, RESSTOCK

PROC = f'{RDC}/data/processed'
CAMBIUM = f'{RESSTOCK}/resources/data/emissions/cambium/2024'
# ResStock default combustion + upstream factors (lb/MMBtu): natural gas 147.3, propane 177.8, fuel oil 195.9 -> kg/kWh
FUEL_EF = {'Natural Gas': 147.3 * 0.45359237 / 293.07107, 'Propane': 177.8 * 0.45359237 / 293.07107,
           'Fuel Oil': 195.9 * 0.45359237 / 293.07107}
HOURS = np.arange(8760)
HOD = HOURS % 24
DOY = HOURS // 24
MONTH = pd.date_range('2007-01-01', periods=8760, freq='h').month.values  # TMY calendar; 2007 starts on a Monday
WEEKDAY = (DOY % 7) < 5                                                     # 1 Jan 2007 = Monday


def cambium_factors(scenario='LRMER_MidCase_15'):
    """dict GEA region -> 8760 array of kg CO2e per kWh of end-use electricity (Cambium 2024, shipped with ResStock)."""
    out = {}
    for f in os.listdir(f'{CAMBIUM}/{scenario}'):
        if f.endswith('.csv'):
            out[f[:-4]] = np.loadtxt(f'{CAMBIUM}/{scenario}/{f}') / 1000.0
    return out
