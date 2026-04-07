from pathlib import Path

from sunspot_validation.config import ValidationConfig
from sunspot_validation.data import generate_synthetic_panel
from sunspot_validation.symbolic_checks import run_symbolic_audit


def test_config_loads() -> None:
    cfg = ValidationConfig.from_json(Path("experiments/sunspot_validation/configs/validation_config.json"))
    assert cfg.experiment_id == "sunspot_validation"
    assert cfg.iteration_index > 0


def test_synthetic_panel_has_columns() -> None:
    panel = generate_synthetic_panel(seed=1, n_countries=4, n_months=24)
    required = {"country", "month_index", "solar", "incidence", "count", "severe_threshold"}
    assert required.issubset(set(panel.columns))
    assert len(panel) == 96


def test_symbolic_report_writes(tmp_path: Path) -> None:
    out = tmp_path / "sympy.json"
    results = run_symbolic_audit(out)
    assert out.exists()
    assert len(results) >= 3
