#!/bin/bash
# Install the third-party tools into tools/ (about 4 GB download, 9 GB on disk after the first simulation):
#   ResStock 2025 Release 1, buildstockbatch, OpenStudio 3.9.0 (with EnergyPlus 24.2), county TMY3 weather,
#   and the TMY3 station archives of the ten cities.
# Linux x86_64 only: the OpenStudio archive is the Ubuntu 22.04 build. No root access is needed.
# Run it inside the activated Python 3.11 environment (see docs/INSTALL.md).
set -e
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"; T=$ROOT/tools
mkdir -p "$T/downloads" "$T/weather"; cd "$T"

[ -d resstock ] || git clone --depth 1 --branch 2025_Release_1 https://github.com/NREL/resstock.git resstock
[ -d buildstockbatch ] || git clone --depth 1 --branch ResStock_SDR_2025_Release_1 https://github.com/NREL/buildstockbatch.git buildstockbatch

OS=OpenStudio-3.9.0+c77fbb9569-Ubuntu-22.04-x86_64
if [ ! -x openstudio-3.9.0/bin/openstudio ]; then
  [ -f downloads/$OS.tar.gz ] || curl -L --fail -o downloads/$OS.tar.gz \
    "https://github.com/NREL/OpenStudio/releases/download/v3.9.0/$OS.tar.gz"
  tar xzf downloads/$OS.tar.gz
  mv "$OS/usr/local/openstudio-3.9.0" ./openstudio-3.9.0 && rm -rf "$OS"
fi
./openstudio-3.9.0/bin/openstudio openstudio_version          # must print 3.9.0+c77fbb9569

# The server measure must be visible inside the ResStock checkout (and inside every copy of it).
ln -sfn "$ROOT/measures/ITEquipmentLoad" resstock/measures/ITEquipmentLoad

# County TMY3 weather for ResStock and ComStock (760 MB, 3,142 county files)
W=weather/Buildstock_TMY3_FIPS.zip
if [ ! -f $W ]; then
  curl -L --fail -o $W.part "https://data.nlr.gov/system/files/156/Buildstock_TMY3_FIPS-1678817889.zip" && mv $W.part $W
fi
unzip -tq $W

# TMY3 station archives (design days of the data-center model)
"$ROOT/scripts/weather/fetch_station_zips.sh"

# Python packages: pinned versions first, then the two packages that are installed from the checkouts
python -m pip install -r "$ROOT/requirements.txt"
python -m pip install --no-deps -e buildstockbatch
python -m pip install --no-deps resstock/postprocessing
python -m pip check || true
echo "INSTALL COMPLETE"
