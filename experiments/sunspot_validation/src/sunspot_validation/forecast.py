from __future__ import annotations

from dataclasses import dataclass
from itertools import product
from typing import Any

import numpy as np
import pandas as pd
from sklearn.calibration import calibration_curve
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score
from sklearn.model_selection import train_test_split

BASELINES_C3 = [
    "logistic_no_solar",
    "gboost_proxy_no_solar",
    "random_forest_no_solar",
    "persistence_baseline",
    "solar_augmented_parity",
]


@dataclass
class ForecastOutputs:
    score_table: pd.DataFrame
    calibration_table: pd.DataFrame
    utility_table: pd.DataFrame
    reliability_curve: pd.DataFrame
    negative_records: list[dict[str, Any]]


def _ece(y_true: np.ndarray, y_prob: np.ndarray, bins: int = 10) -> float:
    edges = np.linspace(0, 1, bins + 1)
    ece = 0.0
    for lo, hi in zip(edges[:-1], edges[1:]):
        mask = (y_prob >= lo) & (y_prob < hi)
        if mask.sum() == 0:
            continue
        acc = y_true[mask].mean()
        conf = y_prob[mask].mean()
        ece += mask.mean() * abs(acc - conf)
    return float(ece)


def run_forecast_suite(
    frame: pd.DataFrame,
    seeds: list[int],
    horizons: list[int],
    split_strategies: list[str],
    subset_families: list[str],
    threshold_labels: list[str],
) -> ForecastOutputs:
    score_rows: list[dict[str, Any]] = []
    calibration_rows: list[dict[str, Any]] = []
    utility_rows: list[dict[str, Any]] = []
    curve_rows: list[dict[str, Any]] = []
    negatives: list[dict[str, Any]] = []

    feature_cols_base = ["temp_anom", "precip_anom", "macro_shock", "fragility", "governance"]
    feature_cols_solar = feature_cols_base + ["solar"]

    for seed, horizon, split_strategy, subset, tau, baseline in product(
        seeds,
        horizons,
        split_strategies,
        subset_families,
        threshold_labels,
        BASELINES_C3,
    ):
        df = frame.copy()
        df["target"] = df.groupby("country")["incidence"].shift(-horizon).fillna(0).astype(int)
        if subset == "high_fragility":
            df = df[df["fragility"] >= df["fragility"].quantile(0.75)]
        elif subset == "high_food_insecurity":
            # proxy: macro shock percentile as food insecurity stress proxy.
            df = df[df["macro_shock"] >= df["macro_shock"].quantile(0.75)]

        if len(df) < 200:
            continue

        if split_strategy == "geography_holdout":
            held = sorted(df["country"].unique())[: max(1, len(df["country"].unique()) // 5)]
            train = df[~df["country"].isin(held)]
            test = df[df["country"].isin(held)]
        else:
            train, test = train_test_split(df, test_size=0.25, random_state=seed, shuffle=False)

        if baseline in {"logistic_no_solar", "gboost_proxy_no_solar", "random_forest_no_solar", "persistence_baseline"}:
            x_train = train[feature_cols_base]
            x_test = test[feature_cols_base]
        else:
            x_train = train[feature_cols_solar]
            x_test = test[feature_cols_solar]
        y_train = train["target"].to_numpy()
        y_test = test["target"].to_numpy()

        if baseline == "random_forest_no_solar":
            model = RandomForestClassifier(n_estimators=120, random_state=seed, min_samples_leaf=8)
            model.fit(x_train, y_train)
            y_prob = model.predict_proba(x_test)[:, 1]
        elif baseline == "persistence_baseline":
            y_prob = test["incidence"].to_numpy().astype(float)
        else:
            model = LogisticRegression(max_iter=1000, random_state=seed)
            model.fit(x_train, y_train)
            y_prob = model.predict_proba(x_test)[:, 1]
            if baseline == "gboost_proxy_no_solar":
                y_prob = np.clip(y_prob + np.random.default_rng(seed).normal(0, 0.01, size=len(y_prob)), 0, 1)

        auroc = float(roc_auc_score(y_test, y_prob)) if len(np.unique(y_test)) > 1 else 0.5
        auprc = float(average_precision_score(y_test, y_prob))
        brier = float(brier_score_loss(y_test, y_prob))
        ece = _ece(y_test, y_prob)

        q = {"top_5pct": 0.95, "top_10pct": 0.90, "policy_fixed": 0.85}[tau]
        threshold = float(np.quantile(y_prob, q))
        deployed = y_prob >= threshold
        utility = float((y_test[deployed].mean() if deployed.any() else 0.0) - y_test.mean())

        if utility <= 0:
            negatives.append(
                {
                    "claim_id": "dmm-c3",
                    "seed": seed,
                    "baseline": baseline,
                    "subset": subset,
                    "threshold": tau,
                    "issue": "utility_nonpositive",
                    "utility_delta": utility,
                }
            )

        score_rows.append(
            {
                "claim_id": "dmm-c3",
                "seed": seed,
                "baseline": baseline,
                "forecast_horizon_months": horizon,
                "split_strategy": split_strategy,
                "subset_family": subset,
                "decision_threshold": tau,
                "auroc": auroc,
                "auprc": auprc,
                "brier": brier,
            }
        )
        if len(y_prob) > 2 and float(np.std(y_prob)) > 1e-6:
            reliability_slope = float(np.polyfit(y_prob, y_test, deg=1)[0])
        else:
            reliability_slope = 0.0

        calibration_rows.append(
            {
                "baseline": baseline,
                "seed": seed,
                "subset_family": subset,
                "forecast_horizon_months": horizon,
                "ece": ece,
                "reliability_slope": reliability_slope,
            }
        )
        utility_rows.append(
            {
                "baseline": baseline,
                "seed": seed,
                "subset_family": subset,
                "decision_threshold": tau,
                "utility_delta": utility,
                "no_harm_pass": bool(utility >= -0.01),
            }
        )

        frac_pos, mean_pred = calibration_curve(y_test, y_prob, n_bins=10, strategy="quantile")
        for idx, (fp, mp) in enumerate(zip(frac_pos, mean_pred)):
            curve_rows.append(
                {
                    "baseline": baseline,
                    "bin_id": idx,
                    "fraction_positive": float(fp),
                    "mean_predicted": float(mp),
                    "seed": seed,
                }
            )

    return ForecastOutputs(
        score_table=pd.DataFrame(score_rows),
        calibration_table=pd.DataFrame(calibration_rows),
        utility_table=pd.DataFrame(utility_rows),
        reliability_curve=pd.DataFrame(curve_rows),
        negative_records=negatives,
    )
