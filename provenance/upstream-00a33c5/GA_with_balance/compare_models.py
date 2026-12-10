import os

from compare_cplex import (
    build_comparison,
    plot_cpu_time_comparison,
    plot_profit_comparison,
)
from config import PLOTS_DIR


if __name__ == "__main__":
    os.makedirs(PLOTS_DIR, exist_ok=True)
    comparison = build_comparison()
    plot_profit_comparison(comparison)
    plot_cpu_time_comparison(comparison)
    print("CPLEX vs balanced-GA comparison regenerated.")
