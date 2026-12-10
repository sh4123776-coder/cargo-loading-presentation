
import numpy as np

from config import (
    WEIGHT_CAPACITY,
    VOLUME_CAPACITY,
    AVAILABLE,
    VOLUME_PER_TON,
    PROFIT,
    MIN_TRANSPORT
)

# Penalty coefficient
PENALTY_FACTOR = 1_000_000


def evaluate_individual(individual, dataset=None):

    # ======================================
    # 1. Select dataset
    # ======================================

    if dataset is None:

        weight_capacity = WEIGHT_CAPACITY
        volume_capacity = VOLUME_CAPACITY
        available = AVAILABLE
        volume_per_ton = VOLUME_PER_TON
        profit = PROFIT
        min_transport = MIN_TRANSPORT

    else:

        weight_capacity = dataset["weight_capacity"]
        volume_capacity = dataset["volume_capacity"]
        available = dataset["available"]
        volume_per_ton = dataset["volume_per_ton"]
        profit = dataset["profit"]
        min_transport = dataset["min_percentage"] * available

    # ======================================
    # 2. Validate chromosome
    # ======================================

    individual = np.asarray(individual, dtype=float)

    expected_shape = (len(weight_capacity), len(available))

    if individual.shape != expected_shape:
        raise ValueError(
            f"Invalid chromosome shape: {individual.shape}. "
            f"Expected: {expected_shape}"
        )

    # ======================================
    # 3. Calculate total profit
    # ======================================

    total_profit = np.sum(
        individual * profit[None, :]
    )

    # ======================================
    # 4. Calculate compartment weights
    # ======================================

    weight_used = np.sum(individual, axis=1)

    weight_violation = np.maximum(
        weight_used - weight_capacity,
        0
    )

    # ======================================
    # 5. Calculate compartment volumes
    # ======================================

    volume_used = np.sum(
        individual * volume_per_ton[None, :],
        axis=1
    )

    volume_violation = np.maximum(
        volume_used - volume_capacity,
        0
    )

    # ======================================
    # 6. Cargo availability
    # ======================================

    cargo_transported = np.sum(individual, axis=0)

    availability_violation = np.maximum(
        cargo_transported - available,
        0
    )

    # ======================================
    # 7. Minimum transport
    # ======================================

    minimum_violation = np.maximum(
        min_transport - cargo_transported,
        0
    )

    # ======================================
    # 8. Normalize violations
    # ======================================

    weight_penalty = np.sum(
        weight_violation / weight_capacity
    )

    volume_penalty = np.sum(
        volume_violation / volume_capacity
    )

    availability_penalty = np.sum(
        availability_violation / available
    )

    minimum_penalty = np.sum(
        minimum_violation / available
    )

    total_violation = (
        weight_penalty
        + volume_penalty
        + availability_penalty
        + minimum_penalty
    )

    # ======================================
    # 9. Fitness
    # ======================================

    fitness = (
        total_profit
        - PENALTY_FACTOR * total_violation
    )

    # ======================================
    # 10. Feasibility
    # ======================================

    feasible = total_violation <= 1e-9

    return {
        "profit": float(total_profit),
        "fitness": float(fitness),
        "feasible": bool(feasible),
        "weight_used": weight_used,
        "volume_used": volume_used,
        "cargo_transported": cargo_transported,
        "weight_violation": weight_violation,
        "volume_violation": volume_violation,
        "availability_violation": availability_violation,
        "minimum_violation": minimum_violation,
        "total_violation": float(total_violation)
    }
