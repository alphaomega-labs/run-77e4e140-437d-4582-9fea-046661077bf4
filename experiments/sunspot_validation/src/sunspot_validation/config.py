from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass
class Paths:
    output_dir: Path
    figure_dir: Path
    table_dir: Path
    data_dir: Path
    negative_results_dir: Path


@dataclass
class ValidationConfig:
    experiment_id: str
    iteration_index: int
    datasets: list[str]
    claims: list[str]
    seeds: dict[str, list[int]]
    sweeps: dict[str, list[Any]]
    paths: Paths
    requirements: dict[str, Any]

    @classmethod
    def from_json(cls, path: Path) -> "ValidationConfig":
        raw = json.loads(path.read_text(encoding="utf-8"))
        paths = Paths(
            output_dir=Path(raw["paths"]["output_dir"]),
            figure_dir=Path(raw["paths"]["figure_dir"]),
            table_dir=Path(raw["paths"]["table_dir"]),
            data_dir=Path(raw["paths"]["data_dir"]),
            negative_results_dir=Path(raw["paths"]["negative_results_dir"]),
        )
        return cls(
            experiment_id=raw["experiment_id"],
            iteration_index=int(raw["iteration_index"]),
            datasets=list(raw["datasets"]),
            claims=list(raw["claims"]),
            seeds={k: list(v) for k, v in raw["seeds"].items()},
            sweeps={k: list(v) for k, v in raw["sweeps"].items()},
            paths=paths,
            requirements=dict(raw["requirements"]),
        )


def ensure_directories(cfg: ValidationConfig) -> None:
    for path in [
        cfg.paths.output_dir,
        cfg.paths.figure_dir,
        cfg.paths.table_dir,
        cfg.paths.data_dir,
        cfg.paths.negative_results_dir,
        cfg.paths.output_dir / "metadata",
        cfg.paths.output_dir / "sympy",
    ]:
        path.mkdir(parents=True, exist_ok=True)
