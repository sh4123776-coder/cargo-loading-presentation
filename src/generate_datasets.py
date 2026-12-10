"""Regenerate only the synthetic stress manifests and their minimum-load variants."""
import argparse
from pathlib import Path

import numpy as np

from opl.export_datasets import write_dat

DATA_SEED = 20261208
SIZES = {f"S{i}": 1000 * 2 ** (i - 6) for i in range(6, 16)}
MINIMUMS = (0, 15, 30, 45)


def make_dataset(count):
    # Drawing rows keeps the smaller instances as prefixes of the larger ones.
    sample = np.random.default_rng(DATA_SEED).random((count, 3))
    available = np.floor(10 + 15 * sample[:, 0])
    volume = np.floor(360 + 350 * sample[:, 1])
    profit = np.round(175 + 0.28 * volume + 90 * (sample[:, 2] - 0.5))
    # Use the baseline aircraft dimensions and weight ratio as scale constants.
    scale = available.sum() / 68.0
    return {
        "name": f"Scaled cargo LP ({count} cargoes)",
        "compartments": ["Front", "Middle", "Back"],
        "cargoes": [f"C{i}" for i in range(1, count + 1)],
        "available": available,
        "volume_per_ton": volume,
        "profit": profit,
        "weight_capacity": np.round(np.array([10, 16, 8], dtype=float) * scale, 6),
        "volume_capacity": np.round(np.array([6800, 8700, 5300], dtype=float) * scale, 6),
        "min_percentage": 0.30,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    for case, count in SIZES.items():
        data = make_dataset(count)
        target = args.output / "balanced-200gen" / case
        target.mkdir(parents=True, exist_ok=True)
        write_dat(target / f"{case}.dat", case, data)
        if count <= 64_000:
            for percentage in MINIMUMS:
                target = args.output / "minimum-load-sweep" / f"minimum-{percentage:02}" / case
                target.mkdir(parents=True, exist_ok=True)
                write_dat(target / f"{case}.dat", case, dict(data, min_percentage=percentage / 100))


if __name__ == "__main__":
    main()
