# Sunspot Validation Experiments (Iteration-Aware)

## Goal
This package executes the `validation_simulation` phase for claims `dmm-c1`, `dmm-c2`, and `dmm-c3` using a reproducible hybrid workflow with symbolic theorem audits and empirical stress simulations.

## Layout
- `run_experiments.py`: CLI entrypoint.
- `configs/validation_config.json`: seeds, sweeps, output paths, and phase requirements.
- `src/sunspot_validation/`: reusable experiment modules.
- `tests/`: smoke tests.
- `iter_<n>/`: run outputs, metadata manifests, figure audits, and SymPy report for each retry iteration.

## Environment
Use the shared phase virtual environment:
- `experiments/.venv/bin/python`

Suggested install command:
- `uv pip install --python experiments/.venv/bin/python numpy pandas scipy scikit-learn statsmodels matplotlib seaborn sympy jinja2 pytest ruff mypy`

## Execute
From workspace root:
- `PYTHONPATH=experiments/sunspot_validation/src experiments/.venv/bin/python experiments/sunspot_validation/run_experiments.py --config experiments/sunspot_validation/configs/validation_config.iter_1.json --workspace-root .`
- `PYTHONPATH=experiments/sunspot_validation/src experiments/.venv/bin/python experiments/sunspot_validation/run_figure_audit.py --iter-tag iter_1 --workspace-root .`

## Verification
- Lint: `PYTHONPATH=experiments/sunspot_validation/src experiments/.venv/bin/python -m ruff check experiments/sunspot_validation`
- Type check: `PYTHONPATH=experiments/sunspot_validation/src experiments/.venv/bin/python -m mypy experiments/sunspot_validation/src`
- Tests: `PYTHONPATH=experiments/sunspot_validation/src experiments/.venv/bin/python -m pytest experiments/sunspot_validation/tests -q`

## Artifacts
Figures are emitted as PDF vector graphics to `paper/figures/iter_<n>/`.
Tables and CSV exports are emitted to `paper/tables/iter_<n>/`.
Datasets are emitted to `paper/data/iter_<n>/`.
SymPy reports are emitted to `experiments/sunspot_validation/iter_<n>/sympy/`.

## Notes
This run attempts local real-data discovery and SILSO retrieval; if ACLED/UCDP licensed data are absent, the package executes the strongest available synthetic+symbolic validation and records the missing real-data prerequisites in manifests.
