
import os
import numpy as np
import matplotlib.pyplot as plt

from config import (
    SELECTED_DATASET,
    GENERATIONS,
    RESULTS_DIR,
    PLOTS_DIR
)


def plot_convergence():

    # Load convergence histories
    best_file = os.path.join(
        RESULTS_DIR,
        f"{SELECTED_DATASET}_best_profit_history.npy"
    )

    average_file = os.path.join(
        RESULTS_DIR,
        f"{SELECTED_DATASET}_average_profit_history.npy"
    )

    if not os.path.exists(best_file):
        raise FileNotFoundError(
            f"Missing file: {best_file}. Run main.py first."
        )

    if not os.path.exists(average_file):
        raise FileNotFoundError(
            f"Missing file: {average_file}. Run main.py first."
        )

    best_history = np.load(best_file)
    average_history = np.load(average_file)

    generations = np.arange(1, len(best_history) + 1)

    # CPLEX reference for original dataset only
    cplex_optimum = 11900.0 if SELECTED_DATASET == "S0" else None

    # Create output folder
    os.makedirs(PLOTS_DIR, exist_ok=True)

    # Plot
    plt.figure(figsize=(12, 7))

    plt.plot(
        generations,
        best_history,
        color="blue",
        linewidth=2.5,
        label="Best Profit"
    )

    plt.plot(
        generations,
        average_history,
        color="orange",
        linewidth=2,
        linestyle="--",
        label="Average Profit"
    )

    if cplex_optimum is not None:
        plt.axhline(
            y=cplex_optimum,
            color="red",
            linewidth=2,
            linestyle=":",
            label="CPLEX Optimal = 11,900 $"
        )

    plt.title(
        f"Genetic Algorithm Convergence - {SELECTED_DATASET}",
        fontsize=15,
        fontweight="bold"
    )

    plt.xlabel("Generation", fontsize=12)
    plt.ylabel("Profit ($)", fontsize=12)

    plt.xlim(1, len(best_history))
    plt.xticks(np.arange(0, len(best_history) + 1, 20))

    plt.grid(
        True,
        linestyle="--",
        alpha=0.5
    )

    plt.legend(fontsize=11)
    plt.tight_layout()

    output_file = os.path.join(
        PLOTS_DIR,
        f"{SELECTED_DATASET}_convergence.png"
    )

    plt.savefig(
        output_file,
        dpi=300,
        bbox_inches="tight"
    )

    print("\nConvergence graph saved successfully:")
    print(output_file)

    plt.show()


if __name__ == "__main__":
    plot_convergence()
