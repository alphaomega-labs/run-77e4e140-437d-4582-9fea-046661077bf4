from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

sns.set_theme(style="whitegrid", context="talk", palette="deep")


def save_c1_figure(dynamics: pd.DataFrame, estimator: pd.DataFrame, out_path: Path) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(14, 5), constrained_layout=True)

    dyn_avg = dynamics.groupby(["event_time", "lag_family"], as_index=False)[["att", "ci_low", "ci_high"]].mean()
    for lag, group in dyn_avg.groupby("lag_family"):
        axes[0].plot(group["event_time"], group["att"], label=f"ATT {lag}")
        axes[0].fill_between(group["event_time"], group["ci_low"], group["ci_high"], alpha=0.2)
    axes[0].axvline(0, color="black", linestyle="--", linewidth=1)
    axes[0].set_title("Event-Time Dynamics")
    axes[0].set_xlabel("Event Time (months)")
    axes[0].set_ylabel("Estimated ATT")
    axes[0].legend(title="Lag Family")

    est_avg = estimator.groupby("baseline", as_index=False)["theta_kappa_e"].mean().sort_values("theta_kappa_e")
    axes[1].barh(est_avg["baseline"], est_avg["theta_kappa_e"], label="Mean ATT")
    axes[1].set_title("Estimator Comparison")
    axes[1].set_xlabel("Mean Theta_{kappa,E}")
    axes[1].set_ylabel("Estimator")
    axes[1].legend()

    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, format="pdf")
    plt.close(fig)


def save_c2_figure(robust_table: pd.DataFrame, out_path: Path) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(14, 5), constrained_layout=True)

    heat_df = (
        robust_table.groupby(["dataset_source", "sunspot_version"], as_index=False)["decision_invariance_fail"]
        .mean()
        .pivot(index="dataset_source", columns="sunspot_version", values="decision_invariance_fail")
    )
    sns.heatmap(heat_df, cmap="mako", annot=True, fmt=".2f", cbar_kws={"label": "Failure Rate"}, ax=axes[0])
    axes[0].set_title("Decision Invariance Failures")
    axes[0].set_xlabel("Sunspot Version")
    axes[0].set_ylabel("Dataset")

    density_df = robust_table.groupby("baseline", as_index=False)["coef"].mean().sort_values("coef")
    axes[1].plot(density_df["baseline"], density_df["coef"], marker="o", label="Mean Coefficient")
    axes[1].set_title("Counterexample Stress by Baseline")
    axes[1].set_xlabel("Baseline")
    axes[1].set_ylabel("Coefficient")
    axes[1].tick_params(axis="x", rotation=35)
    axes[1].legend()

    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, format="pdf")
    plt.close(fig)


def save_c3_figures(reliability: pd.DataFrame, utility: pd.DataFrame, out_path: Path) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(14, 5), constrained_layout=True)

    rel = reliability.groupby(["baseline", "bin_id"], as_index=False)[["fraction_positive", "mean_predicted"]].mean()
    for baseline, group in rel.groupby("baseline"):
        axes[0].plot(group["mean_predicted"], group["fraction_positive"], marker="o", label=baseline)
    axes[0].plot([0, 1], [0, 1], linestyle="--", color="black", label="Perfect calibration")
    axes[0].set_title("Reliability Curves")
    axes[0].set_xlabel("Predicted Probability")
    axes[0].set_ylabel("Observed Frequency")
    axes[0].legend(fontsize=8)

    util = utility.groupby(["baseline", "subset_family"], as_index=False)["utility_delta"].mean()
    sns.barplot(data=util, x="subset_family", y="utility_delta", hue="baseline", ax=axes[1])
    axes[1].axhline(0, color="black", linestyle="--", linewidth=1)
    axes[1].set_title("Subset Utility Delta")
    axes[1].set_xlabel("Subset Family")
    axes[1].set_ylabel("Utility Delta")
    axes[1].legend(fontsize=7)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, format="pdf")
    plt.close(fig)
