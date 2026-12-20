# The pipeline, stage by stage

Run every command from the repository root after `source env.sh` (see [INSTALL.md](INSTALL.md)).
The stage scripts can be restarted: a set of simulations that is already extracted is skipped.

## Overview

| Stage | Script | What it does | Simulations | Output |
|---|---|---|---:|---|
| 0 | `scripts/install_tools.sh`, `scripts/weather/build_paper_weather.py`, `scripts/unpack_inputs.sh` | Tools, weather, shipped inputs | – | `tools/`, `data/samples/*.csv` |
| 1 (optional) | `scripts/01_samples.sh` | National sample of 2,000,000 dwellings; samples of the ten cities | – | `data/samples/` |
| 2 | `scripts/02_stock_runs.sh` | Housing stock without servers | 48,952 | `data/processed/stock_*` |
| 3 | `scripts/03_noshift_runs.sh` | A server in every eligible home, no load shifting | 19,348 | `data/processed/homes_<city>__infl_fb50`, `homesac40_...` |
| 4 (optional) | `scripts/04_hosts_and_schedules.sh` | Host homes and load-shifting schedules | – | `data/samples/host_*.csv`, `data/schedules/` |
| 5 | `scripts/05_host_runs.sh` | Host homes under load shifting and the robustness cases | 18,861 | `data/processed/homes_<city>__<case>` |
| 6 | `scripts/06_datacenter_runs.sh` | Data-center model under every schedule | 67 | `runs/dc/<city>__<case>/dc_hourly.csv` |
| 7 | `scripts/07_analysis.sh` | Analysis, tables, figures | – | `results/`, `figures/` |

Stages 1 and 4 are optional because their results are in the repository. Run them to check those results, or
when you change the cities, the host selection or the operating rules.

Order of dependence: 2 → 4 → 5; 3 needs only the samples; 6 needs only the schedules; 7 needs 2, 3, 5 and 6.

## Resources

Measured on the workstation used for the paper (2 × 32 cores, 128 threads).

| Item | Value |
|---|---|
| One annual home simulation with hourly output | 10 to 13 s on one core; about 300 simulations per minute with 96 to 128 jobs |
| All 87,161 home simulations | about 6 hours of machine time at that rate, plus extraction; plan one to three days end to end |
| One data-center run | about 1.5 minutes |
| Analysis (`src/analyze.py`, `src/robust.py`) | about 30 minutes and 40 GB of memory |
| Raw output in `runs/` | 121 GB (stage 2), 50 GB (stage 3), 49 GB (stage 5), 1 GB (stage 6) |
| Extracted arrays in `data/processed/` | 67 GB |

The raw output of a set of simulations can be deleted once `data/processed/<run>/.extracted` exists; the analysis
reads only `data/processed/` and `runs/dc/`.

## Stage 1: samples

```bash
bash scripts/01_samples.sh
```

1. `src/make_config.py --name samp_cities --n 2000000` and `buildstock_local --samplingonly` draw two million
   dwellings with ResStock's quota sampler (about one hour; the sampler is seeded, so the sample is repeatable).
2. `src/make_city_samples.py` keeps the dwellings of each city, at most 3,000 per city chosen at random with a
   fixed seed, removes their PV (`city_<city>.csv`), and gives every eligible home a PV system whose size and
   orientation are drawn from ResStock's distributions for its state (`pv_<city>.csv`). Eligible homes are
   occupied, owner-occupied, single-family detached or attached houses. `meta.csv` holds, per dwelling, the city,
   the weight (dwelling units represented) and the eligibility.
3. `src/split_samples.py` writes the samples of the eligible homes, per city, with ResStock's equipment sizing and
   with cooling capacity oversized by 40%.

Shipped: `all_city.csv.gz`, `all_pv.csv.gz`, `meta.csv.gz`. `scripts/unpack_inputs.sh` unpacks them and runs step 3.

## Stage 2: the housing stock without servers

```bash
bash scripts/02_stock_runs.sh
```

| Run | Sample | Simulations | Used for |
|---|---|---:|---|
| `stock_base` | `all_city.csv` | 29,604 | The city's residential load; the homes without a server |
| `stock_pv` | `all_pv.csv` | 9,674 | Hourly PV generation of every eligible home |
| `stock_ac40_base` | `all_elig_ac40.csv` | 9,674 | Reference for the oversized-cooling case |

PV is simulated once for every eligible home, and adoption is applied in the analysis as a probability
(`src/city_model.py`), so the city results are expected values and do not depend on which homes are assumed to
have PV.

Each set of simulations goes through the same three steps (`run_homes` in `scripts/lib.sh`):
`src/build_config.py` writes the buildstockbatch project file `runs/configs/<run>.yml`,
`scripts/run_resstock.sh` runs it, and `src/extract.py` turns the hourly output into arrays of
homes × 8,760 hours in `data/processed/<run>/up00.npz`.

A few simulations fail in ResStock (two in `stock_pv`, one in each of two host runs in the paper). The analysis
drops those homes and rescales the weights of the others.

## Stage 3: a server in every eligible home, no load shifting

```bash
bash scripts/03_noshift_runs.sh            # all cities
bash scripts/03_noshift_runs.sh denver     # or selected cities
```

`src/make_noshift_schedules.py` writes the schedule of each city: inference follows the weekly profile on local
clock time and batch work runs at constant power. All eligible homes are simulated, not only the hosts, so that the
analysis can vary the host selection (top third by PV surplus, other shares, random hosts) without new simulations.

## Stage 4: host homes and schedules

```bash
bash scripts/04_hosts_and_schedules.sh               # with the shipped commercial load
bash scripts/04_hosts_and_schedules.sh --commercial  # rebuild the commercial load from ComStock first
```

- `src/make_host_samples.py` ranks the eligible homes of each city by the annual PV surplus without a server and
  keeps the top third (`data/samples/host_<city>.csv`).
- `src/make_schedules.py` designs the IT load of every case in standard time (`src/schedules.py`: daily
  water-filling of the forecast signal with the day's batch energy) and writes three kinds of file per case:

| File | Content |
|---|---|
| `<city>__<case>.csv` | The IT load x(t), fraction of rated power, 8,760 hours in local standard time. Input of the data-center model and of the analysis |
| `<city>__<case>__file.csv` | The schedule file read by the home simulation, on clock time (shifted by one hour during daylight saving time; Phoenix has none) |
| `<city>__<case>__rejfile.csv` | Rejection cases only: the part of the load whose heat is rejected outdoors |

| Case | Signal that the batch work follows | Cities |
|---|---|---|
| `infl_fb50` | none (no load shifting) | ten |
| `vf_fb50` | the city's net residential load (valley filling) | ten |
| `pv_fb50`, `pv_fb25`, `pv_fb75` | the host homes' aggregate net load (PV following), batch share 50%, 25%, 75% | ten; five; five |
| `rej_infl`, `rej_pv` | as `infl_fb50` and `pv_fb50`, heat rejected outdoors when the outdoor temperature exceeds 18 °C | five and Phoenix |
| `vftot_fb50` | residential plus commercial load | five |
| `vfpers_fb50`, `pvpers_fb50` | valley filling and PV following with the previous day's signal as the forecast | five |

"Five" are Baltimore, Seattle, Chicago, Denver and Minneapolis.

## Stage 5: host homes under load shifting

```bash
bash scripts/05_host_runs.sh                         # all cases, one after the other
bash scripts/05_host_runs.sh pv_fb50 vf_fb50:denver  # selected cases and cities
```

To run chains in parallel, give each its own copy of the ResStock folder, because buildstockbatch rewrites files
inside it during a run:

```bash
rsync -a --exclude '/weather' tools/resstock/ tools/resstock_c1/
ln -sfn $RDC_ROOT/measures/ITEquipmentLoad tools/resstock_c1/measures/ITEquipmentLoad
J=25 BSD=$RDC_ROOT/tools/resstock_c1 bash scripts/05_host_runs.sh vf_fb50 &
J=25 bash scripts/05_host_runs.sh pv_fb50 &
```

Exclude only the top-level `weather` folder (`--exclude '/weather'`); a plain `--exclude weather` also drops folders
of that name deeper in the tree, and every simulation then fails.

## Stage 6: data center

```bash
bash scripts/06_datacenter_runs.sh
```

For each schedule, `src/prepare_dc.py` takes the EnergyPlus reference model
`data/dc_model/2ZoneDataCenterHVAC_wEconomizer.idf`, sets a full-year run period on the same calendar as the homes
(2007, 1 January a Monday), replaces location and design days by those of the city's TMY3 station, reads the IT
power from the schedule file, and sets the efficiency of the power supply to 96%. `src/run_dc.py` runs it with the
county weather file of the homes and writes `dc_hourly.csv`: IT power and facility power per kW of design IT
power. The analysis uses only their hourly ratio.

## Stage 7: analysis

```bash
bash scripts/07_analysis.sh
```

| Script | Output in `results/` | Content |
|---|---|---|
| `src/analyze.py` | `summary.csv` | City × case × placement: change in peaks, minimum and daily swing; energy; emissions under both accountings of the surplus |
| | `hosts.csv`, `group.csv` | Per host home and for the hosts together: export, reverse power flow, own-PV share, hours above the cooling setpoint |
| | `monthly.csv`, `hostchar.csv`, `selection.csv`, `bounds.csv` | Monthly balance; hosts against all eligible homes; other host shares; what a flexible load of 1 to 5 kW could absorb |
| | `hourly_<city>.npz` | Hourly series for the figures |
| `src/robust.py` | `robust.csv` | Robustness cases, long format: city, block, case, placement, metric, value |
| `src/key_numbers.py` | `summary_per_mw.csv`, `key_numbers.md`, `table_<case>.csv`, `hosts_<case>.csv` | Values per MW of servers and per kWh of IT energy |
| `src/tables.py` | `tables.md` | Tables 1 to 5, 8 and B1 of the paper and the ranges quoted in the text |
| `src/tables_robust.py` | `tables_robust.md` | Tables 6 and 7 and the ranges of Section 3.6 |
| `src/breakeven.py` | `breakeven.md`, `breakeven.csv` | Break-even computing overhead (Section 4.4) |
| `src/figures.py` | `figures/fig1_method.png` to `fig8_energy_carbon.png` | Figures 1 to 8; set `FIG_EXPORT=<folder>` for vector PDF and 600-dpi PNG |

`src/analyze.py` checks, for every case, that the IT load simulated in the homes equals the schedule hour by hour,
and stops otherwise.

The last five scripts need only the files in `results/` (`scripts/tables_and_figures.sh`).

## Modules

| Module | Role |
|---|---|
| `paths.py` | Root folder and tool locations |
| `cities.py` | The ten cities: ResStock city name, climate zone, county, TMY3 station |
| `make_config.py`, `build_config.py` | buildstockbatch project file for one set of simulations |
| `extract.py` | Hourly output of a set of simulations → arrays |
| `make_city_samples.py`, `split_samples.py`, `make_host_samples.py` | Samples |
| `make_inference_week.py`, `workload.py` | Weekly inference profile; IT load of the no-shifting case |
| `schedules.py`, `make_noshift_schedules.py`, `make_schedules.py`, `measure_yml.py` | Daylight saving time, load-shifting rules, schedule files, measure settings |
| `puma_share.py`, `commercial_load.py` | Commercial load of each city from ComStock |
| `prepare_dc.py`, `run_dc.py` | Data-center model |
| `city_base.py`, `city_model.py` | City load, PV adoption, host selection, hosted-minus-unhosted differences |
| `common.py`, `load_shape.py` | Calendar, emission factors, load-shape metrics |
| `analyze.py`, `robust.py`, `key_numbers.py`, `tables.py`, `tables_robust.py`, `breakeven.py`, `figures.py` | Results |
| `smoke_check.py`, `weather_sensitivity.py` | Comparison of the smoke test with the paper; sensitivity to the weather files |
