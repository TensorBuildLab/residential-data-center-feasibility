# Data: what is shipped, what is downloaded, and what the inputs are

## 1. Shipped with the repository

| Path | Size | Content | Produced by |
|---|---:|---|---|
| `data/samples/all_city.csv.gz` | 3 MB | 29,604 dwellings of the ten cities (ResStock characteristics, PV removed) | stage 1 |
| `data/samples/all_pv.csv.gz` | 1 MB | The 9,674 eligible homes with a PV system | stage 1 |
| `data/samples/meta.csv.gz` | <1 MB | Per dwelling: city, weight, eligibility, PV size and orientation | stage 1 |
| `data/samples/host_<city>.csv.gz` | <1 MB | Host homes of each city (top third of the eligible homes by PV surplus) | stage 4 |
| `data/schedules/` | 10 MB | IT load of every city and case (see [PIPELINE.md](PIPELINE.md), stage 4) | stages 3 and 4 |
| `data/workload/inference_week.csv` | 3 kB | Weekly profile of the inference workload | `src/make_inference_week.py` |
| `data/dc_model/2ZoneDataCenterHVAC_wEconomizer.idf` | 160 kB | Data-center reference model, an example file of EnergyPlus 24.2.0 | EnergyPlus |
| `data/weather/county_stations.csv`, `paper_epw.sha256` | 2 kB | Weather station of each county; checksums of the 13 weather files of the paper | – |
| `data/smoke_reference.csv` | 1 kB | Annual results of five simulations of the paper, for the smoke test | `src/smoke_check.py --make` |
| `results/` | 26 MB | Result files of the analysis, including the commercial load of the five main cities | stage 7; `src/commercial_load.py` |
| `figures/` | 2 MB | Figures 1 to 8 | `src/figures.py` |

## 2. Not shipped

| Data | Size | How to obtain |
|---|---:|---|
| Raw simulation output (`runs/`) | 220 GB | Stages 2, 3, 5 and 6 |
| Hourly arrays per home (`data/processed/`) | 67 GB | Written by the same stages (`src/extract.py`) |
| National sample of 2,000,000 dwellings | 3 GB | Stage 1 |

These files are too large for a code repository. The hourly arrays are the natural candidate for a data
repository; until they are deposited, they are regenerated with the scripts.

## 3. Downloaded by the installer or by the scripts

| Data | Source | Terms | Used by |
|---|---|---|---|
| ResStock 2025 Release 1 (code, housing characteristics, Cambium 2024 emission factors) | github.com/NREL/resstock, tag `2025_Release_1` | BSD-3-Clause | all home simulations; `src/common.py` reads the emission factors from the checkout |
| buildstockbatch | github.com/NREL/buildstockbatch, tag `ResStock_SDR_2025_Release_1` | BSD-3-Clause | all home simulations |
| OpenStudio 3.9.0 with EnergyPlus 24.2.0 | github.com/NREL/OpenStudio, release v3.9.0 | see the release | all simulations |
| County TMY3 weather, `Buildstock_TMY3_FIPS.zip` | data.nlr.gov, submission 156 ("TMY3 Weather Data for ComStock and ResStock") | see the submission | home simulations; base of the weather archive of the paper |
| TMY3 station archives (12 stations) | climate.onebuilding.org | copyright Climate.OneBuilding; downloaded by the user, not redistributed here | weather files of the paper; design days of the data-center model |
| County weather of ResStock 2024 TMY3 release 2 (one county) | OEDI data lake, `resstock_tmy3_release_2/weather/state=MN/G2700530_TMY3.csv` | CC BY 4.0 | weather file of Hennepin County |
| ComStock 2021 release 1, TMY3, aggregates by PUMA | OEDI data lake, `comstock_tmy3_release_1/timeseries_aggregates/by_puma` (doi:10.25984/1876417) | CC BY 4.0 | `src/commercial_load.py` (only with `04_hosts_and_schedules.sh --commercial`) |
| Azure LLM inference trace 2024, one week, conversation and code | github.com/Azure/AzurePublicDataset, `AzureLLMInferenceDataset2024.md` | CC BY 4.0 | `src/make_inference_week.py` (optional; its output is shipped) |

To rebuild the inference profile, save the two trace files as
`data/raw/azure_llm_2024/AzureLLMInferenceTrace_conv_1week.csv` and `..._code_1week.csv` and run
`python src/make_inference_week.py`.

## 4. Input values written in the code

Rooftop PV adoption today is computed in `src/city_model.py` from published numbers that are written in the file:

| Quantity | Source | Where |
|---|---|---|
| Small-scale PV capacity of each state, MW-AC, September 2026 | EIA Electric Power Monthly, Table 6.2.B | `SMALL_PV_MWAC` |
| Residential and total small-scale PV generation of each state, January to September 2026 | EIA Electric Power Monthly, Table 1.17.B | `SMALL_PV_GWH` |
| DC-to-AC factor 0.8256 | Documentation of Form EIA-861M | `DC_TO_AC` |
| Owner-occupied single-family homes per state | ResStock (weights of the national sample) | `OWNER_SF` |
| Mean residential PV system size per state | ResStock, `PV System Size.tsv` | read from the ResStock checkout |
| Ratio of PV adoption in the city's county to the state's | ResStock, `Has PV.tsv` (county-level installations to 2020) | `K_CITY` |

`K_CITY` is an input of the study as it stands in the file. The script that derived it from `Has PV.tsv` was not
kept, and a new derivation from the same table reproduces the ten values only to within 0.08, so the values
cannot be regenerated exactly from this repository.

Other fixed inputs: the server's rating (1 kW), average IT load (70% of rating), batch share (50%; 25% and 75% as
sensitivities) in `src/workload.py`; the host share (one third) in `src/city_model.py`; the rejection threshold
(18 °C) in `src/make_schedules.py`; the best-in-class PUE (1.10) in `src/analyze.py`; fuel emission factors in
`src/common.py`.

## 5. The inference profile: how generated tokens are counted

`data/workload/inference_week.csv` gives the hourly token rate of the two services of the trace, by day of the week
and hour in U.S. Central standard time, and the server power derived from it (half of rated power plus half in
proportion to the rate). The rate behind the paper is **context tokens plus twice the generated tokens**: when the
profile was built, generated tokens entered the hourly sum twice. `src/make_inference_week.py` reproduces the
shipped file exactly and keeps this weighting so that the schedules match the simulations. With generated tokens
counted once, the normalized token rate changes by at most 0.029 and the normalized inference power by at most
0.007 in any hour of the week; the same profile is used in both placements.

## 6. Weather

**What the paper used.** In November 2026 the official archive of county weather files for ResStock could not be
downloaded. The county files were rebuilt from the TMY3 station files of climate.onebuilding.org: each county took
the station whose hourly dry-bulb temperature and global horizontal irradiance equal those of the county weather
published with ResStock 2024 (OEDI). For 12 of the 13 counties of the study a station matched exactly, and it is
the station that the official archive uses as well. Hennepin County (Minneapolis) had no exact match; its file is
the Minneapolis-Crystal station file with dry bulb, dew point (from temperature and humidity), relative humidity,
irradiance and wind taken from the published county values.

**How to rebuild it.** `python scripts/weather/build_paper_weather.py` downloads nothing new except one county
table, rebuilds the 13 files, and compares them with `data/weather/paper_epw.sha256`. On 20 December 2026 all 13
were identical to the files used for the paper.

**How it differs from the official archive.** The official archive became available again in December 2026.
For the ten main counties, compared hour by hour:

| Variable | Difference |
|---|---|
| Dry-bulb temperature, global horizontal irradiance, wind speed | identical in nine counties; Los Angeles County differs in 24 to 47 hours |
| Direct normal irradiance | differs in 40 to 230 hours per county; annual mean within 0.3% |
| Dew point and relative humidity | identical in five counties; differ in 2 to 364 hours in four; dew point differs in most hours in Hennepin County (mean 0.4 °C against 0.1 °C) |
| Horizontal infrared radiation from the sky | differs in nearly every hour; annual mean higher in the official files by 0.4 W/m² (Seattle) to 10 W/m² (Denver) among the five main cities, and by 18 W/m² in Phoenix |

**Effect on the results.** The host homes of the five main cities were simulated again with the official archive, with and without a
server and without load shifting (3,286 simulations; `scripts/extra_official_weather.sh`,
`results/weather_sensitivity.csv`). Values for the average host, weather files of the paper → official archive:

| City | Heating fuel displaced (kWh per kWh of IT) | Electricity beyond IT (kWh per kWh) | Load added at the winter peak hour (MW per MW) | Load added at the summer peak hour (MW per MW) | Added hours above the cooling setpoint |
|---|---:|---:|---:|---:|---:|
| Baltimore | 0.590 → 0.586 | 0.063 → 0.066 | 0.614 → 0.614 | 0.772 → 0.779 | 85 → 73 |
| Seattle | 0.729 → 0.727 | −0.016 → −0.017 | 0.644 → 0.640 | 0.709 → 0.706 | 48 → 53 |
| Chicago | 0.719 → 0.716 | 0.065 → 0.069 | 0.620 → 0.620 | 0.719 → 0.741 | 103 → 70 |
| Denver | 0.646 → 0.642 | −0.003 → 0.000 | 0.550 → 0.548 | 0.736 → 0.735 | 82 → 88 |
| Minneapolis | 0.815 → 0.814 | 0.035 → 0.039 | 0.672 → 0.668 | 0.675 → 0.710 | 106 → 45 |

The energy results change by at most 0.005 kWh per kWh of IT energy and the winter peak by at most 0.004 MW per MW.
The summer results are more sensitive: the added hours above the cooling setpoint fall in Baltimore, Chicago and
Minneapolis, and where they fall the air conditioners remove more of the server's heat at the peak hour, so the
load added at the summer peak rises by up to 0.035 MW per MW. The peak hours in this comparison are those of the
city load of the paper; the city load itself was not simulated again.

To run with the official archive, set `WEATHER_ZIP=$RDC_ROOT/tools/weather/Buildstock_TMY3_FIPS.zip` in
`env.local.sh`.

## 7. Commercial load

`results/commercial_<city>.csv` is the hourly electricity load of the commercial buildings of the five main cities
from ComStock 2021 release 1 (TMY3). ComStock publishes aggregates by PUMA; a city's load is the sum over its PUMAs
of the PUMA load times the share of the PUMA's dwellings that lie in the city (`results/puma_share.csv`, from the
national ResStock sample). `results/commercial_sources.csv` lists every source file used.

## 8. Simulations that failed

Four of the 87,161 home simulations of the paper failed inside ResStock: two in `stock_pv` (one home in Miami, one
in Phoenix), one in `homes_miami__infl_fb50`, and one in `homesac40_phoenix__infl_fb50`. The analysis leaves these
homes out and rescales the weights of the remaining eligible homes, so the stock totals are kept. All 67
data-center runs completed; EnergyPlus reports severe warnings for the reference model in every run.
