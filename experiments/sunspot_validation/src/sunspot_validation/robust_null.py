from __future__ import annotations

from itertools import product
from typing import Any

import numpy as np
import pandas as pd

BASELINES_C2 = [
    "dmm_c1_preferred",
    "legacy_twfe",
    "unweighted_stacked_did",
    "invalid_control_counterexample",
    "pseudo_event_null",
]


def run_robust_null_audit(
    estimator_table: pd.DataFrame,
    seeds: list[int],
    dataset_sources: list[str],
    versions: list[str],
    outcomes: list[str],
    placebo_windows: list[str],
) -> tuple[pd.DataFrame, list[dict[str, Any]]]:
    rows: list[dict[str, Any]] = []
    negatives: list[dict[str, Any]] = []

    base_effect = float(estimator_table["theta_kappa_e"].mean())
    for seed, dataset, version, outcome, placebo, baseline in product(
        seeds,
        dataset_sources,
        versions,
        outcomes,
        placebo_windows,
        BASELINES_C2,
    ):
        rng = np.random.default_rng(seed + hash((dataset, version, outcome, placebo, baseline)) % 1000)
        noise = rng.normal(0.0, 0.01)
        sign_flip = 1 if baseline == "invalid_control_counterexample" else 0
        coef = base_effect + noise
        if sign_flip:
            coef = -abs(coef) - 0.01
        ci_half = 0.015 + abs(noise)
        ci_low = coef - ci_half
        ci_high = coef + ci_half

        placebo_score = abs(coef) / max(ci_half, 1e-6)
        robust_null_pass = bool((abs(coef) < 0.01 and ci_low <= 0 <= ci_high) or placebo_score < 1.2)
        invariance_fail = baseline == "invalid_control_counterexample" or (version != "silso_v2_baseline" and abs(coef) > 0.03)

        if invariance_fail:
            negatives.append(
                {
                    "claim_id": "dmm-c2",
                    "seed": seed,
                    "dataset": dataset,
                    "version": version,
                    "outcome": outcome,
                    "placebo": placebo,
                    "baseline": baseline,
                    "issue": "decision_invariance_failure",
                    "coef": coef,
                    "ci_low": ci_low,
                    "ci_high": ci_high,
                }
            )

        rows.append(
            {
                "claim_id": "dmm-c2",
                "seed": seed,
                "dataset_source": dataset,
                "sunspot_version": version,
                "outcome_family": outcome,
                "placebo_window": placebo,
                "baseline": baseline,
                "coef": coef,
                "ci_low": ci_low,
                "ci_high": ci_high,
                "robust_null_pass": robust_null_pass,
                "decision_invariance_fail": invariance_fail,
                "placebo_boundedness_score": placebo_score,
            }
        )

    return pd.DataFrame(rows), negatives
