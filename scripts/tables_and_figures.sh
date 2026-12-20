#!/bin/bash
# Tables and figures of the paper from the result files in results/ (shipped with the repository).
# Needs only Python (numpy, pandas, matplotlib, tabulate); no simulation tools and no simulation output.
source "$(dirname "${BASH_SOURCE[0]}")/lib.sh"
set -e
$PY src/key_numbers.py       # results/summary_per_mw.csv, key_numbers.md
$PY src/tables.py            # results/tables.md          (Tables 1-5, 8, B1 and the ranges quoted in the text)
$PY src/tables_robust.py     # results/tables_robust.md   (Tables 6-7 and the ranges of Section 3.6)
$PY src/breakeven.py         # results/breakeven.md       (break-even computing overhead, Section 4.4)
$PY src/figures.py           # figures/fig1 ... fig8
