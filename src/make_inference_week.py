"""Weekly profile of the interactive (inference) workload from the Azure LLM inference trace 2024.

Input : the two one-week traces of the Azure Public Dataset (AzureLLMInferenceDataset2024), saved as
        data/raw/azure_llm_2024/AzureLLMInferenceTrace_conv_1week.csv and ..._code_1week.csv
        (columns TIMESTAMP [UTC], ContextTokens, GeneratedTokens; one row per request; 1.8 GB together).
Output: data/workload/inference_week.csv with 168 rows (day of week 0 = Monday, hour; U.S. Central standard time):
        token_rate_norm       hourly token rate of the two services together, relative to its weekly mean
        inference_power_norm  server power for inference, 0.5 + 0.5 x rate / peak rate, relative to its weekly mean

Token rate. The rate used is ContextTokens + 2 x GeneratedTokens per hour. The factor 2 is how the profile behind
the paper was built (generated tokens entered the hourly sum twice); it is kept here so that the schedules match
the simulations. With a factor of 1 the normalized power differs by less than 0.01 in every hour (printed below).
"""
import os

import numpy as np
import pandas as pd

from paths import RDC

RAW = f'{RDC}/data/raw/azure_llm_2024'
OUT = f'{RDC}/data/workload/inference_week.csv'
UTC_TO_CST = -6


def hourly(name):
    """Hourly sums (UTC) of context and generated tokens of one trace."""
    parts = []
    for ch in pd.read_csv(f'{RAW}/AzureLLMInferenceTrace_{name}_1week.csv', chunksize=5_000_000):
        t = pd.to_datetime(ch['TIMESTAMP'], utc=True, format='mixed').dt.floor('h')
        parts.append(ch.groupby(t)[['ContextTokens', 'GeneratedTokens']].sum())
    return pd.concat(parts).groupby(level=0).sum()


def profile(h, gen_weight):
    v = h.ContextTokens + gen_weight * h.GeneratedTokens
    loc = (h.index + pd.Timedelta(hours=UTC_TO_CST))
    return v.groupby([loc.dayofweek, loc.hour]).mean()


def week(hs, gen_weight):
    g = sum(profile(h, gen_weight) for h in hs)
    assert len(g) == 168
    rate = g / g.mean()
    power = 0.5 + 0.5 * g / g.max()
    return rate.values, (power / power.mean()).values, g.index


if __name__ == '__main__':
    hs = [hourly('conv'), hourly('code')]
    rate, power, idx = week(hs, 2)
    rate1, power1, _ = week(hs, 1)
    print(f'generated tokens weighted once instead of twice: max change of the normalized rate '
          f'{np.abs(rate - rate1).max():.4f}, of the normalized power {np.abs(power - power1).max():.4f}')
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    pd.DataFrame({'dow': idx.get_level_values(0), 'hour': idx.get_level_values(1), 'token_rate_norm': rate.round(4),
                  'inference_power_norm': power.round(4)}).to_csv(OUT, index=False)
    print('wrote', OUT)
