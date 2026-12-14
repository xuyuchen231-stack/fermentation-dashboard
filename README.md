# Fermentation Digital Twin Dashboard

Static research website. Open index.html or serve this directory with a static HTTP server. The additional-data directory contains the latest results. Downloadable reports, data tables, figures, and source references are included.

The original website code may be used, modified, and redistributed under the MIT License. Third-party datasets, publications, and other cited materials retain their original rights and terms. See source-audit and individual download packages for provenance.

## Monochrome dashboard

Serve the repository root with `python -m http.server 8000` and open
`http://localhost:8000`. The full result tables are loaded on demand. The first
page retains the original reports, experiment figures, and source links.

The interactive batch plots use `ridge-validation/predictions.csv` and
`ridge-validation/batch_mae.csv`. Baseline results in `result-data/` are
extracted from `Fermentation_Public_Training.zip`. New-task results use
`downloads/Additional_Data_Results_Sources.zip`, and the perturbation table uses
`sensitivity/sensitivity_results_with_cohort.csv`. The ridge configuration
table reads the published CSV directly.


## Forecast horizons · 2026-12-15

Open [the horizon panel](index.html#horizon) for six views and a [print PDF](horizon/horizons.pdf). The [plot script](horizon/figures.py) reads the three aggregate CSV files in its directory. Run it there with Python, pandas and matplotlib. For summary.csv use min_target=0. For matched.csv use Methanol and excluded_from_scoring=none for the full score. In long.csv floor_h=336 fixes the same 24 targets, while floor_h=0 uses all eligible paired targets. UAB DATA2945 and the glucose retentostat study are separate tasks. No experimental raw files are included in this update.


## Multi-rate validation · 2026-12-15

[Five views](index.html#multirate) · [PDF](multirate/multirate.pdf) · [plot data](multirate/figures.csv). Run python plot.py from multirate. Lead in minutes, nominal sample times, zero latency unless specified. stride masks prior assays, period_min thins online records, guard_min shifts the window back. Four-fold probe results exclude F1. Batch MAEs are averaged equally. Clipping uses ±3 training standard deviations. No raw workbooks.
