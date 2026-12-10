import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from datasets import DATASETS
from config import PLOTS_DIR, RESULTS_DIR


SCENARIOS = list(DATASETS)
GA_RESULTS = os.path.join(RESULTS_DIR, "all_scenarios_results.csv")
CPLEX_RESULTS = os.path.join(RESULTS_DIR, "cplex_results.csv")
COMPARISON_FILE = os.path.join(RESULTS_DIR, "ga_cplex_comparison.csv")


def build_comparison():
    ga = pd.read_csv(GA_RESULTS)
    cplex = pd.read_csv(CPLEX_RESULTS)

    required_ga = {"Dataset", "Status", "Best Profit", "CPU Time"}
    required_cplex = {"Dataset", "CPLEX Status", "CPLEX Profit", "CPLEX CPU Time"}
    if not required_ga.issubset(ga.columns):
        raise ValueError(f"GA results need columns: {sorted(required_ga)}")
    if not required_cplex.issubset(cplex.columns):
        raise ValueError(f"CPLEX results need columns: {sorted(required_cplex)}")
    if ga["Dataset"].duplicated().any() or cplex["Dataset"].duplicated().any():
        raise ValueError("Scenario identifiers must be unique in both result files.")

    comparison = pd.DataFrame({"Dataset": SCENARIOS})
    comparison = comparison.merge(
        ga[["Dataset", "Status", "Best Profit", "CPU Time"]],
        on="Dataset",
        how="left",
        validate="one_to_one",
    ).merge(
        cplex[["Dataset", "CPLEX Status", "CPLEX Profit", "CPLEX CPU Time"]],
        on="Dataset",
        how="left",
        validate="one_to_one",
    )

    if comparison[["Status", "CPLEX Status"]].isna().any().any():
        raise ValueError("Both result files must contain all S0-S6 scenarios.")
    if not comparison["Status"].eq(comparison["CPLEX Status"]).all():
        raise ValueError("GA and CPLEX feasibility statuses do not match.")

    feasible = comparison["Status"].eq("Feasible")
    if comparison.loc[feasible, ["Best Profit", "CPLEX Profit"]].isna().any().any():
        raise ValueError("Feasible scenarios must have GA and CPLEX profits.")

    comparison["Profit Gap"] = comparison["CPLEX Profit"] - comparison["Best Profit"]
    comparison["Relative Profit Gap (%)"] = (
        comparison["Profit Gap"] / comparison["CPLEX Profit"] * 100
    )
    comparison.to_csv(COMPARISON_FILE, index=False)
    return comparison


def plot_profit_comparison(comparison):
    x = np.arange(len(SCENARIOS))
    fig, ax = plt.subplots(figsize=(11, 6))
    ax.plot(
        x,
        comparison["CPLEX Profit"],
        marker="s",
        linewidth=2,
        label="CPLEX",
        color="#16803c",
    )
    ax.plot(
        x,
        comparison["Best Profit"],
        marker="o",
        linewidth=2,
        label="GA with balance",
        color="#2563eb",
    )
    ax.set_xticks(x, SCENARIOS)
    ax.set_xlabel("Scenario")
    ax.set_ylabel("Profit")
    ax.set_title("Profit comparison: CPLEX vs balanced GA")
    ax.grid(True, linestyle=":", alpha=0.5)
    ax.legend()
    fig.tight_layout()
    fig.savefig(
        os.path.join(PLOTS_DIR, "comparison_profit_cplex_ga.png"),
        dpi=300,
        bbox_inches="tight",
    )
    plt.close(fig)


def plot_cpu_time_comparison(comparison):
    x = np.arange(len(SCENARIOS))
    fig, (ga_axis, cplex_axis) = plt.subplots(
        2,
        1,
        figsize=(11, 8),
        sharex=True,
    )
    ga_bars = ga_axis.bar(x, comparison["CPU Time"], color="#758F9D")
    ga_axis.set_ylabel("Seconds")
    ga_axis.set_title("Balanced GA")
    ga_axis.grid(axis="y", linestyle=":", alpha=0.5)
    ga_axis.margins(y=0.3)
    for bar, value in zip(ga_bars, comparison["CPU Time"]):
        if pd.notna(value):
            ga_axis.annotate(
                f"{value:.6f} s",
                (bar.get_x() + bar.get_width() / 2, bar.get_height()),
                xytext=(0, 3),
                textcoords="offset points",
                ha="center",
                va="bottom",
                fontsize=8,
            )

    cplex_bars = cplex_axis.bar(
        x,
        comparison["CPLEX CPU Time"],
        color="#C48778",
    )
    cplex_axis.set_xticks(x, SCENARIOS)
    cplex_axis.set_xlabel("Scenario")
    cplex_axis.set_ylabel("Seconds")
    cplex_axis.set_title("CPLEX")
    cplex_axis.grid(axis="y", linestyle=":", alpha=0.5)
    cplex_axis.margins(y=0.3)
    for bar, value in zip(cplex_bars, comparison["CPLEX CPU Time"]):
        if pd.notna(value):
            cplex_axis.annotate(
                f"{value:.6f} s",
                (bar.get_x() + bar.get_width() / 2, bar.get_height()),
                xytext=(0, 3),
                textcoords="offset points",
                ha="center",
                va="bottom",
                fontsize=8,
            )
    if comparison["CPLEX CPU Time"].isna().all():
        cplex_axis.text(
            0.5,
            0.97,
            "CPLEX CPU times are not present in the supplied results.",
            transform=cplex_axis.transAxes,
            ha="center",
            va="top",
            color="#9a3412",
        )
    fig.suptitle("CPU-time comparison: CPLEX vs balanced GA")
    fig.tight_layout(rect=(0, 0, 1, 0.97))
    fig.savefig(
        os.path.join(PLOTS_DIR, "comparison_cpu_time_cplex_ga.png"),
        dpi=300,
        bbox_inches="tight",
    )
    plt.close(fig)


if __name__ == "__main__":
    os.makedirs(PLOTS_DIR, exist_ok=True)
    comparison_results = build_comparison()
    plot_profit_comparison(comparison_results)
    plot_cpu_time_comparison(comparison_results)
    print(f"Comparison table saved: {COMPARISON_FILE}")
    print(comparison_results.to_string(index=False))
