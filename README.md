# Hosting AI servers in homes or in a data center: replication package

Code, inputs and result files for the paper

> L. Zhang, "Hosting AI servers in cold-climate homes with surplus rooftop solar: a city-scale energy
> feasibility study and comparison with a data center" (manuscript submitted for publication, 2026).

The study places the same AI servers, doing the same hourly work, either in one data center or one per home in
the homes whose rooftop PV exports the largest surplus, and compares the electricity load, energy use, use of
rooftop PV and emissions of the two placements in ten U.S. cities. Every home is simulated with
[ResStock](https://github.com/NREL/resstock) (OpenStudio-HPXML, EnergyPlus) and the data center with EnergyPlus,
under the same weather.

## What you can do with this repository

| Goal | Needs | Time | Go to |
|---|---|---|---|
| Rebuild every table and figure of the paper from the result files | Python only | 2 minutes | [Quick start](#quick-start-tables-and-figures) |
| Check that the simulation tools work on your machine | Linux, 10 GB disk | 30 minutes, mostly downloads | [Smoke test](#smoke-test-of-the-simulation-tools) |
| Repeat all simulations and the analysis | Linux workstation or server, 300 GB disk, 64 GB memory | 1 to 3 days | [docs/PIPELINE.md](docs/PIPELINE.md) |

## Contents

| Path | Content |
|---|---|
| `src/` | Python code: samples, workload and schedules, city model, data-center model, analysis, tables, figures |
| `scripts/` | One shell script per stage of the pipeline, the installer, and the smoke test |
| `measures/ITEquipmentLoad/` | OpenStudio measure that adds the server to a ResStock home (heat to the living space, or rejected outdoors) |
| `data/samples/` | The dwellings simulated: city samples, PV systems, and the host homes of each city |
| `data/schedules/` | Hourly IT load of every city and case, as read by the homes and by the data center |
| `data/workload/` | Weekly profile of the interactive (inference) workload |
| `data/dc_model/` | EnergyPlus reference model of the data center |
| `data/weather/` | Which weather station each county uses, and checksums of the weather files of the paper |
| `results/` | Result files behind every number, table and figure of the paper |
| `figures/` | The figures of the paper |
| `docs/` | [INSTALL.md](docs/INSTALL.md), [PIPELINE.md](docs/PIPELINE.md), [DATA.md](docs/DATA.md) |

The raw simulation output (about 220 GB) and the hourly arrays extracted from it (67 GB) are not in the
repository; `docs/DATA.md` says how they are regenerated.

## Quick start: tables and figures

Any system with Python 3.10 or newer.

```bash
git clone https://github.com/TensorBuildLab/residential-data-center-feasibility.git
cd residential-data-center-feasibility
python -m venv .venv && source .venv/bin/activate
pip install numpy pandas matplotlib tabulate
bash scripts/tables_and_figures.sh
```

This rewrites

| File | Content in the paper |
|---|---|
| `results/tables.md` | Tables 1 to 5, Table 8 (Phoenix, headed "Table 6 (Phoenix contrast)"), Table B1 (headed "Table A1"), and every range quoted in Sections 3.1 to 3.5 and 4 |
| `results/tables_robust.md` | Tables 6 and 7 (headed R1 and R2) and the ranges of Section 3.6 |
| `results/breakeven.md` | Break-even computing overhead of Section 4.4 |
| `results/key_numbers.md` | Longer tables per city and case |
| `figures/fig1_method.png` to `fig8_energy_carbon.png` | Figures 1 to 8 |

The Markdown tables and the figures come out unchanged (`git status`). The `.csv` files that the scripts rewrite
can differ from the shipped ones in the last decimal digits (about 1e-12) with other versions of numpy and pandas.

## Smoke test of the simulation tools

Linux x86_64 with Python 3.11, git, curl and unzip. No root access is needed.

```bash
python3.11 -m venv tools/venv
echo 'source "$RDC_ROOT/tools/venv/bin/activate"' > env.local.sh
source env.sh
bash scripts/install_tools.sh                      # ResStock, buildstockbatch, OpenStudio 3.9.0, weather (4 GB)
python scripts/weather/build_paper_weather.py      # the weather files used for the paper
bash scripts/unpack_inputs.sh
bash scripts/smoke_test.sh
```

The smoke test simulates four host homes of Denver with a server and runs the data-center model, both under the
PV-following schedule, and compares the annual results with the same simulations of the paper. On the machine
used for the paper it ends with `SMOKE TEST PASSED: identical to the simulations of the paper`.
Details and troubleshooting: [docs/INSTALL.md](docs/INSTALL.md).

## Full reproduction

```bash
source env.sh
bash scripts/unpack_inputs.sh          # samples shipped with the repository
bash scripts/02_stock_runs.sh          # 48,952 simulations: the housing stock without servers
bash scripts/03_noshift_runs.sh        # 19,348 simulations: a server in every eligible home, no load shifting
bash scripts/05_host_runs.sh           # 18,861 simulations: host homes under load shifting and robustness cases
bash scripts/06_datacenter_runs.sh     # 67 annual data-center runs
bash scripts/07_analysis.sh            # results/ and figures/
```

Stages 1 and 4 (drawing the samples, selecting the hosts and designing the schedules) are optional because their
results are shipped; [docs/PIPELINE.md](docs/PIPELINE.md) explains every stage, its inputs and outputs, run times
and disk use, and how to run chains in parallel.

## Method in brief

| Item | Choice |
|---|---|
| Cities | Baltimore, Seattle, Chicago, Denver, Minneapolis (main text); Phoenix (contrast); Miami, Houston, Atlanta, Los Angeles (appendix) |
| Homes | ResStock 2025 Release 1, up to 3,000 dwellings per city, county TMY3 weather |
| Hosts | The third of the PV homes with the largest annual surplus, one 1 kW server each; random hosts as a reference |
| Rooftop PV | Today's adoption per city (EIA, 2026), identical in both placements |
| Workload | One week of a public production trace of LLM inference, repeated; average load 70% of rating; half of the energy is batch work |
| Operating rules | No load shifting; valley filling of the city's net residential load; PV following (the hosts' net load) |
| Data center | EnergyPlus 24.2 two-zone reference model with economizer, same city and weather; best-in-class PUE of 1.10 as a second case |
| Robustness cases | Server heat rejected outdoors above 18 °C; residential plus commercial load (ComStock); previous-day forecast; 100 highest hours; other emission scenarios |
| Emissions | Cambium 2024 long-run marginal CO2e rates, Mid-case, levelized over 15 years |

## Things to know

- **Run names.** `stock_base`, `stock_pv`, `stock_ac40_base` are the housing stock without servers;
  `homes_<city>__<case>` are homes with a server; `homesac40_...` have cooling capacity oversized by 40%.
- **Daylight saving time.** ResStock homes read schedule files on clock time, while the data-center model and all
  load signals are in standard time. `src/schedules.py` converts between the two, and `src/analyze.py` stops if the
  IT load simulated in the homes differs from the schedule.
- **Weather.** The paper used county files rebuilt from TMY3 station files, because the official archive was not
  available at the time. `scripts/weather/build_paper_weather.py` rebuilds them and checks them against the
  checksums in `data/weather/`. With the official archive the results change slightly; see [docs/DATA.md](docs/DATA.md).
- **Scope.** The paper studies energy feasibility. Whether servers can be operated securely and reliably in
  private homes is a precondition that it does not assess.

## License and citation

The code is released under the BSD 3-Clause License (see `LICENSE`). ResStock, buildstockbatch, OpenStudio and
EnergyPlus are separate works with their own licenses and are downloaded by the installer, not redistributed here.
`data/dc_model/2ZoneDataCenterHVAC_wEconomizer.idf` is an example file of EnergyPlus 24.2. Sources and terms of
the data are listed in [docs/DATA.md](docs/DATA.md). To cite this work, see `CITATION.cff`.

Questions and problems: please open an issue in this repository.
