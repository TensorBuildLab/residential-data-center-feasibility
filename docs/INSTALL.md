# Installation

Two levels of installation exist.

- **Tables and figures only.** Any operating system, Python 3.10 or newer, and four packages:
  `pip install numpy pandas matplotlib tabulate`. Then `bash scripts/tables_and_figures.sh`. Nothing else on this
  page is needed.
- **Simulations.** Everything below.

The procedure below was tested from an empty folder on Ubuntu 22.04 (x86_64). It needs no root access and no
Docker.

## 1. Requirements

| Item | Requirement |
|---|---|
| Operating system | Linux x86_64. The installer downloads the Ubuntu 22.04 build of OpenStudio 3.9.0; on another distribution install OpenStudio 3.9.0 yourself and set `OPENSTUDIO_EXE` |
| Python | 3.11 (the pinned packages in `requirements.txt` are for 3.11) |
| Programs | `git`, `curl`, `unzip`, `zip`, `tar` |
| Disk | 10 GB for the tools and the smoke test; about 300 GB for the full reproduction |
| Memory | 8 GB for the smoke test; 64 GB for the analysis of the full runs |
| Processor | Any for the smoke test. The full reproduction is about 87,000 annual simulations of 10 to 13 s each per core |

## 2. Python environment

Use a fresh environment. With the standard library:

```bash
cd residential-data-center-feasibility
python3.11 -m venv tools/venv
echo 'source "$RDC_ROOT/tools/venv/bin/activate"' > env.local.sh
source env.sh
```

`env.sh` sets the paths that the scripts use and then reads `env.local.sh`, which is yours and is not tracked by
git. Put there whatever activates your Python environment (a conda environment works as well, for example
`conda activate rdc`) and any setting you want to change:

| Variable | Default | Meaning |
|---|---|---|
| `J` | number of processor threads | Parallel home simulations |
| `JDC` | 8 | Parallel data-center runs |
| `RDC_TMPDIR` | `tmp/` in the repository | Temporary files of buildstockbatch; several GB during a run, so keep it off a small `/tmp` |
| `OPENSTUDIO_EXE` | `tools/openstudio-3.9.0/bin/openstudio` | OpenStudio command-line program |
| `ENERGYPLUS_EXE` | the EnergyPlus inside OpenStudio | EnergyPlus 24.2 for the data-center model |
| `RESSTOCK_DIR` | `tools/resstock` | ResStock checkout |
| `WEATHER_ZIP` | the archive rebuilt for the paper if present, else the official one | County weather archive |

Run `source env.sh` in every new shell before using the scripts (the stage scripts do it themselves).

## 3. Tools

```bash
bash scripts/install_tools.sh
```

The script installs into `tools/`:

| Component | Version | Source |
|---|---|---|
| ResStock | tag `2025_Release_1` (commit dfb702d) | github.com/NREL/resstock |
| buildstockbatch | tag `ResStock_SDR_2025_Release_1` (commit fe513ce) | github.com/NREL/buildstockbatch |
| OpenStudio | 3.9.0+c77fbb9569, which contains EnergyPlus 24.2.0 | github.com/NREL/OpenStudio releases |
| County weather | `Buildstock_TMY3_FIPS.zip`, 3,142 county TMY3 files, 760 MB | data.nlr.gov, submission 156 |
| Station archives | 12 TMY3 station archives for the 13 counties of the study | climate.onebuilding.org |
| Python packages | `requirements.txt` (pandas 2.2.3, numpy 2.2.4, dask 2025.5.1, bokeh 3.7.3, matplotlib 3.11.2, ...) | PyPI |

It also links `measures/ITEquipmentLoad` into `tools/resstock/measures/`, because buildstockbatch looks for
measures only inside the ResStock folder.

It ends with `INSTALL COMPLETE`. ResStock 2025 requires OpenStudio 3.9.0 exactly; the script prints the version.

Why local runs work without Docker: in this version of buildstockbatch, `buildstock_local` calls the OpenStudio
program at `$OPENSTUDIO_EXE` directly and runs the simulations in parallel with joblib.

## 4. Weather files of the paper

```bash
python scripts/weather/build_paper_weather.py
```

The paper used county weather files rebuilt from TMY3 station files (see [DATA.md](DATA.md), section "Weather").
The script rebuilds the 13 county files, compares each with the checksum of the file used for the paper, and writes
`tools/weather/Buildstock_TMY3_FIPS_paper.zip`, which all scripts then use automatically. Every line should end with
`identical to the file used for the paper`. If the station source has changed and a file differs, or if you skip
this step, the simulations run with other weather files and the results differ slightly from the paper.

## 5. Inputs shipped with the repository

```bash
bash scripts/unpack_inputs.sh
```

Unpacks the samples in `data/samples/`, derives the per-city samples of the eligible homes, and writes the
measure settings for every schedule (`runs/configs/measures/`, with the absolute paths of your machine).

## 6. Smoke test

```bash
bash scripts/smoke_test.sh
```

About five minutes. It simulates four host homes of Denver with a server under the PV-following schedule, runs the
data-center model under the same schedule, and prints the annual results next to those of the paper:

```
largest relative difference: 1.72e-16
SMOKE TEST PASSED: identical to the simulations of the paper
```

With the weather files of the paper the results are identical on the machine used for the paper. On another
processor or operating system EnergyPlus can differ in the last digits. With the official weather archive the
annual heating and cooling of a home differ by a few percent.

## Troubleshooting

| Symptom | Cause and remedy |
|---|---|
| `buildstock_local` stops with a version error | OpenStudio is not 3.9.0+c77fbb9569. Check `$OPENSTUDIO_EXE openstudio_version` |
| A run finishes with exit code 0 but has no results | buildstockbatch returns 0 even if every simulation failed. The stage scripts count the successful simulations (`success/total` in `runs/campaign.log`); look at `runs/configs/<run>.console.log` |
| `Measure ITEquipmentLoad not found` | The link in `tools/resstock/measures/` is missing (also in every copy of the ResStock folder). Run `ln -sfn $RDC_ROOT/measures/ITEquipmentLoad <resstock>/measures/ITEquipmentLoad` |
| Errors from pandas or bokeh during postprocessing | Newer versions were installed. buildstockbatch of this release needs the pinned versions: `pip install -r requirements.txt` |
| Two runs at the same time fail or mix results | Each buildstockbatch run rewrites files inside the ResStock folder. Parallel chains need separate copies of it (see [PIPELINE.md](PIPELINE.md)) |
| Disk fills up in `/tmp` | Set `RDC_TMPDIR` in `env.local.sh` |
| The data-center log ends with "Severe Errors" | The EnergyPlus reference model reports severe warnings in every run, also in the runs of the paper. A run is complete when `dc_hourly.csv` exists |
