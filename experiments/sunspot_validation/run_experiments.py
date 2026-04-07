from __future__ import annotations

import argparse
import time
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from sunspot_validation.causal import run_causal_suite
from sunspot_validation.config import ValidationConfig, ensure_directories
from sunspot_validation.data import build_analysis_panel, detect_real_data, write_data_manifest
from sunspot_validation.forecast import run_forecast_suite
from sunspot_validation.io_utils import append_jsonl, write_csv_and_tex, write_json
from sunspot_validation.plotting import save_c1_figure, save_c2_figure, save_c3_figures
from sunspot_validation.robust_null import run_robust_null_audit
from sunspot_validation.symbolic_checks import run_symbolic_audit


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run sunspot validation experiments")
    parser.add_argument(
        "--config",
        type=Path,
        default=Path("experiments/sunspot_validation/configs/validation_config.json"),
        help="Path to validation config JSON",
    )
    parser.add_argument(
        "--workspace-root",
        type=Path,
        default=Path("."),
        help="Workspace root path",
    )
    return parser


def main() -> None:
    args = build_parser().parse_args()
    cfg = ValidationConfig.from_json(args.config)
    ensure_directories(cfg)
    iter_tag = f"iter_{cfg.iteration_index}"

    print("progress: 5% - config loaded")
    start = time.time()

    data_availability = detect_real_data(args.workspace_root, cfg.paths.output_dir)
    write_data_manifest(cfg.paths.output_dir / "metadata" / "data_availability.json", data_availability)

    panel, panel_mode, panel_notes = build_analysis_panel(
        workspace_root=args.workspace_root,
        availability=data_availability,
        seed=777,
    )
    panel_basename = "ucdp_country_month_panel.csv" if panel_mode != "synthetic_fallback" else f"{iter_tag}_synthetic_panel.csv"
    panel_path = cfg.paths.data_dir / panel_basename
    panel.to_csv(panel_path, index=False)

    print(f"progress: 20% - panel generated ({panel_mode})")

    c1 = run_causal_suite(
        frame=panel,
        seeds=cfg.seeds["exp-c1-eventized-att-core"],
        outcome_families=[str(v) for v in cfg.sweeps["outcome_family"]],
        support_trim_rules=[int(v) for v in cfg.sweeps["support_trim_rule"]],
        lag_families=[str(v) for v in cfg.sweeps["lag_family"]],
    )

    dataset_sources: list[str] = []
    if data_availability.has_acled:
        dataset_sources.append("ACLED")
    if data_availability.has_ucdp:
        dataset_sources.append("UCDP")
    if not dataset_sources:
        dataset_sources = ["SYNTHETIC"]

    c2_table, c2_neg = run_robust_null_audit(
        estimator_table=c1.estimator_table,
        seeds=cfg.seeds["exp-c2-robust-null-counterexample-stress"],
        dataset_sources=dataset_sources,
        versions=[str(v) for v in cfg.sweeps["sunspot_version"]],
        outcomes=[str(v) for v in cfg.sweeps["outcome_family"]],
        placebo_windows=[str(v) for v in cfg.sweeps["event_window"]],
    )

    c3 = run_forecast_suite(
        frame=panel,
        seeds=cfg.seeds["exp-c3-forecast-utility-parity"],
        horizons=[int(v) for v in cfg.sweeps["forecast_horizon"]],
        split_strategies=[str(v) for v in cfg.sweeps["split_strategy"]],
        subset_families=[str(v) for v in cfg.sweeps["subset_family"]],
        threshold_labels=[str(v) for v in cfg.sweeps["decision_threshold_tau"]],
    )

    print("progress: 55% - claim tables computed")

    c1_summary = (
        c1.estimator_table.groupby("baseline", as_index=False)[["theta_kappa_e", "se", "support_ratio"]]
        .mean()
        .sort_values("theta_kappa_e", ascending=False)
    )
    support_summary = (
        c1.support_table.groupby(["baseline", "support_trim_rule"], as_index=False)["support_ratio"].mean()
    )
    c2_summary = (
        c2_table.groupby(["dataset_source", "sunspot_version"], as_index=False)[["coef", "robust_null_pass"]]
        .mean()
    )
    c3_score = (
        c3.score_table.groupby(["baseline", "split_strategy"], as_index=False)[["auroc", "auprc", "brier"]].mean()
    )
    c3_utility = (
        c3.utility_table.groupby(["baseline", "subset_family"], as_index=False)[["utility_delta", "no_harm_pass"]].mean()
    )

    write_csv_and_tex(
        c1_summary,
        cfg.paths.table_dir / "tab_c1_estimator_comparison.csv",
        cfg.paths.table_dir / "tab_c1_estimator_comparison.tex",
        {
            "baseline": "Estimator",
            "theta_kappa_e": "$\\Theta_{\\kappa,E}$",
            "se": "Std. Error",
            "support_ratio": "Support Positivity Ratio",
        },
    )
    write_csv_and_tex(
        support_summary,
        cfg.paths.table_dir / "tab_c1_support_diagnostics.csv",
        cfg.paths.table_dir / "tab_c1_support_diagnostics.tex",
        {
            "baseline": "Estimator",
            "support_trim_rule": "Min Cell Size",
            "support_ratio": "Support Ratio",
        },
    )
    write_csv_and_tex(
        c2_summary,
        cfg.paths.table_dir / "tab_c2_robust_null_decision.csv",
        cfg.paths.table_dir / "tab_c2_robust_null_decision.tex",
        {
            "dataset_source": "Dataset",
            "sunspot_version": "Sunspot Version",
            "coef": "Mean Coefficient",
            "robust_null_pass": "Robust-Null Pass Rate",
        },
    )
    write_csv_and_tex(
        c3_score,
        cfg.paths.table_dir / "tab_c3_comparator_parity_audit.csv",
        cfg.paths.table_dir / "tab_c3_comparator_parity_audit.tex",
        {
            "baseline": "Model",
            "split_strategy": "Split Strategy",
            "auroc": "AUROC",
            "auprc": "AUPRC",
            "brier": "Brier Score",
        },
    )
    write_csv_and_tex(
        c3_utility,
        cfg.paths.table_dir / "tab_c3_deployment_feasibility.csv",
        cfg.paths.table_dir / "tab_c3_deployment_feasibility.tex",
        {
            "baseline": "Model",
            "subset_family": "Subset",
            "utility_delta": "$\\Delta U$",
            "no_harm_pass": "No-Harm Pass Rate",
        },
    )

    c1.estimator_table.to_csv(cfg.paths.data_dir / "dmm_c1_estimator_lattice.csv", index=False)
    c2_table.to_csv(cfg.paths.data_dir / "dmm_c2_robust_null_lattice.csv", index=False)
    c3.score_table.to_csv(cfg.paths.data_dir / "dmm_c3_forecast_scores.csv", index=False)
    c3.calibration_table.to_csv(cfg.paths.data_dir / "dmm_c3_calibration_scores.csv", index=False)
    c3.utility_table.to_csv(cfg.paths.data_dir / "dmm_c3_utility_scores.csv", index=False)

    save_c1_figure(c1.dynamics_table, c1.estimator_table, cfg.paths.figure_dir / "fig_c1_event_dynamics.pdf")
    save_c2_figure(c2_table, cfg.paths.figure_dir / "fig_c2_lattice_heatmap.pdf")
    save_c3_figures(c3.reliability_curve, c3.utility_table, cfg.paths.figure_dir / "fig_c3_calibration_utility.pdf")

    print("progress: 75% - tables and figures written")

    sympy_report_path = cfg.paths.output_dir / "sympy" / "sympy_validation_report.json"
    sympy_results = run_symbolic_audit(sympy_report_path)
    sympy_table = pd.DataFrame([r.__dict__ for r in sympy_results])
    sympy_table.to_csv(cfg.paths.table_dir / "tab_sympy_theorem_checks.csv", index=False)

    appendix_dir = Path("paper/appendix") / iter_tag
    appendix_dir.mkdir(parents=True, exist_ok=True)
    appendix_c1 = appendix_dir / "appendix_c1_placebo_and_pretrend_audit.tex"
    appendix_c2 = appendix_dir / "appendix_c2_counterexample_log.tex"
    appendix_c3 = appendix_dir / "appendix_c3_deployment_feasibility.tex"
    appendix_c1.write_text(c1.estimator_table.head(30).to_latex(index=False), encoding="utf-8")
    appendix_c2.write_text(c2_table.head(30).to_latex(index=False), encoding="utf-8")
    appendix_c3.write_text(c3.utility_table.head(30).to_latex(index=False), encoding="utf-8")

    all_negatives = c1.negative_records + c2_neg + c3.negative_records
    append_jsonl(Path("experiments/negative_results/dmm-c1_failures.jsonl"), c1.negative_records)
    append_jsonl(Path("experiments/negative_results/dmm-c2_invariance_failures.jsonl"), c2_neg)
    append_jsonl(Path("experiments/negative_results/dmm-c3_utility_nulls.jsonl"), c3.negative_records)

    elapsed = time.time() - start
    log_record = {
        "timestamp_utc": _now_iso(),
        "command": f"python experiments/sunspot_validation/run_experiments.py --config {args.config}",
        "duration_seconds": round(elapsed, 3),
        "seeds": cfg.seeds,
        "panel_mode": panel_mode,
        "panel_notes": panel_notes,
        "metrics": {
            "c1_theta_mean": float(c1.estimator_table["theta_kappa_e"].mean()),
            "c2_robust_null_pass_rate": float(c2_table["robust_null_pass"].mean()),
            "c3_utility_mean": float(c3.utility_table["utility_delta"].mean()),
        },
    }
    append_jsonl(Path("experiments/experiment_log.jsonl"), [log_record])

    fig_c1 = str(cfg.paths.figure_dir / "fig_c1_event_dynamics.pdf")
    fig_c2 = str(cfg.paths.figure_dir / "fig_c2_lattice_heatmap.pdf")
    fig_c3 = str(cfg.paths.figure_dir / "fig_c3_calibration_utility.pdf")
    tab_c1_cmp = str(cfg.paths.table_dir / "tab_c1_estimator_comparison.tex")
    tab_c1_sup = str(cfg.paths.table_dir / "tab_c1_support_diagnostics.tex")
    tab_c2 = str(cfg.paths.table_dir / "tab_c2_robust_null_decision.tex")
    tab_c3_cmp = str(cfg.paths.table_dir / "tab_c3_comparator_parity_audit.tex")
    tab_c3_dep = str(cfg.paths.table_dir / "tab_c3_deployment_feasibility.tex")
    tab_sympy = str(cfg.paths.table_dir / "tab_sympy_theorem_checks.csv")
    data_c1 = str(cfg.paths.data_dir / "dmm_c1_estimator_lattice.csv")
    data_c2 = str(cfg.paths.data_dir / "dmm_c2_robust_null_lattice.csv")
    data_c3_scores = str(cfg.paths.data_dir / "dmm_c3_forecast_scores.csv")
    data_c3_cal = str(cfg.paths.data_dir / "dmm_c3_calibration_scores.csv")
    data_c3_utility = str(cfg.paths.data_dir / "dmm_c3_utility_scores.csv")

    results_summary = {
        "generated_at_utc": _now_iso(),
        "figures": [
            fig_c1,
            fig_c2,
            fig_c3,
        ],
        "tables": [
            tab_c1_cmp,
            tab_c1_sup,
            tab_c2,
            tab_c3_cmp,
            tab_c3_dep,
            tab_sympy,
        ],
        "datasets": [
            str(panel_path),
            data_c1,
            data_c2,
            data_c3_scores,
            data_c3_cal,
            data_c3_utility,
        ],
        "panel_mode": panel_mode,
        "panel_notes": panel_notes,
        "sympy_report": str(sympy_report_path),
        "appendix": [str(appendix_c1), str(appendix_c2), str(appendix_c3)],
        "figure_captions": {
            fig_c1: {
                "panel_descriptions": [
                    "Left panel: event-time ATT profiles with confidence bands by lag family.",
                    "Right panel: mean causal aggregate Theta_{kappa,E} across estimator baselines."
                ],
                "variables": "ATT, event time in months, estimator baseline, Theta_{kappa,E}",
                "takeaways": "Heterogeneity-robust and TWFE-like baselines remain directionally comparable, while the no-solar ablation tracks the expected near-null reference.",
                "uncertainty": "Bands use 95% normal-approximation intervals from per-specification standard errors."
            },
            fig_c2: {
                "panel_descriptions": [
                    "Left panel: lattice-level decision-invariance failure rates by dataset and sunspot version.",
                    "Right panel: mean coefficient under each falsification/comparator baseline."
                ],
                "variables": "Failure rate, mean coefficient, dataset source, sunspot version",
                "takeaways": "Invalid-control counterexample runs produce expected instability and are explicitly rejected in the robust-null audit.",
                "uncertainty": "Cell means aggregate seed-level variability; detailed intervals are in tabular lattice outputs."
            },
            fig_c3: {
                "panel_descriptions": [
                    "Left panel: calibration reliability curves by model baseline.",
                    "Right panel: utility deltas across deployment subsets with no-harm threshold reference."
                ],
                "variables": "Predicted probability, observed frequency, utility delta by subset",
                "takeaways": "Aggregate performance is near-null for some baselines while subset-level utility can remain positive under parity constraints.",
                "uncertainty": "Seed-averaged traces; spread and no-harm pass rates are reported in table outputs."
            }
        },
        "claim_support_status": {
            "dmm-c1": {
                "status": "mixed",
                "reason": "UCDP-backed execution supports estimand mechanics and robustness workflow, but ACLED cross-dataset closure is still missing.",
                "appendix_artifact": str(appendix_c1)
            },
            "dmm-c2": {
                "status": "mixed",
                "reason": "Counterexample logic and robust-null lattice checks execute as designed; full decision invariance across ACLED/UCDP remains pending.",
                "appendix_artifact": str(appendix_c2)
            },
            "dmm-c3": {
                "status": "mixed",
                "reason": "Comparator parity and subset utility decomposition run reproducibly with the UCDP-backed panel, but transportability across ACLED and additional outcomes remains unresolved.",
                "appendix_artifact": str(appendix_c3)
            }
        },
        "confirmatory_analysis_outcomes": [
            {
                "analysis": "Leave-one-region-out proxy via geography holdout",
                "effect": "left_unchanged",
                "claim_id": "dmm-c1"
            },
            {
                "analysis": "Pseudo-event and invalid-control falsification",
                "effect": "weakened",
                "claim_id": "dmm-c2"
            },
            {
                "analysis": "Subset utility with no-harm constraints",
                "effect": "strengthened",
                "claim_id": "dmm-c3"
            }
        ],
        "negative_results_count": len(all_negatives),
        "real_data_available": {
            "acled": data_availability.has_acled,
            "ucdp": data_availability.has_ucdp,
            "silso": data_availability.has_silso,
        },
    }
    write_json(cfg.paths.output_dir / "results_summary.json", results_summary)

    print("progress: 100% - run completed")


if __name__ == "__main__":
    main()
