
from time import perf_counter

import numpy as np

from fitness import evaluate_individual


# =====================================================
# 1. REPAIR INDIVIDUAL
# =====================================================

def repair_individual(individual, dataset, rng=None):

    if rng is None:
        rng = np.random.default_rng()

    W = dataset["weight_capacity"]
    V = dataset["volume_capacity"]
    D = dataset["available"]
    VOL = dataset["volume_per_ton"]

    MIN_TRANSPORT = dataset["min_percentage"] * D

    nb_compartments = len(W)
    nb_cargoes = len(D)

    # Start with a non-negative chromosome
    x = np.maximum(individual.copy(), 0)

    # Remaining capacities
    weight_remaining = W.copy()
    volume_remaining = V.copy()
    cargo_remaining = D.copy()

    # Recalculate remaining resources from zero
    x = np.zeros((nb_compartments, nb_cargoes))

    def load(k, j, quantity):

        quantity = max(
            0.0,
            min(
                quantity,
                weight_remaining[k],
                volume_remaining[k] / VOL[j],
                cargo_remaining[j]
            )
        )

        x[k, j] += quantity

        weight_remaining[k] -= quantity
        volume_remaining[k] -= quantity * VOL[j]
        cargo_remaining[j] -= quantity

        return quantity

    # =================================================
    # STEP 1: LOAD MINIMUM 30% OF EACH CARGO
    # =================================================

    for j in rng.permutation(nb_cargoes):

        need = MIN_TRANSPORT[j]

        compartments_order = np.argsort(
            -individual[:, j]
        )

        for k in compartments_order:

            if need <= 1e-9:
                break

            loaded = load(k, j, need)
            need -= loaded

    # =================================================
    # STEP 2: REPRODUCE THE ORIGINAL CHROMOSOME
    # =================================================

    for g in rng.permutation(individual.size):

        k, j = divmod(int(g), nb_cargoes)

        desired_quantity = max(
            0,
            individual[k, j] - x[k, j]
        )

        load(k, j, desired_quantity)

    # =================================================
    # STEP 3: FILL REMAINING CAPACITY
    # =================================================

    profit = dataset["profit"]

    cargo_order = np.argsort(-profit)

    for j in cargo_order:

        for k in rng.permutation(nb_compartments):

            if cargo_remaining[j] <= 1e-9:
                break

            load(k, j, cargo_remaining[j])

    return x


# =====================================================
# 2. LOCAL SEARCH
# =====================================================

def local_search(individual, dataset, rng=None, iterations=500, *, deadline=None):

    if rng is None:
        rng = np.random.default_rng()

    current = individual.copy()

    current_result = evaluate_individual(
        current,
        dataset
    )

    if not current_result["feasible"]:
        return current

    current_profit = current_result["profit"]

    profit = dataset["profit"]

    nb_compartments = len(dataset["weight_capacity"])
    # Count higher-profit receivers per donor without materializing every pair.
    higher_profit = len(profit) - np.searchsorted(np.sort(profit), profit, side="right")
    move_ends = np.cumsum(higher_profit, dtype=np.int64)

    if not move_ends.size or not move_ends[-1]:
        return current

    for _ in range(iterations):
        if deadline is not None and perf_counter() >= deadline:
            break

        k = rng.integers(0, nb_compartments)

        move = rng.integers(0, move_ends[-1])
        donor = np.searchsorted(move_ends, move, side="right")

        if current[k, donor] <= 1e-9:
            continue
        receiver_offset = move - move_ends[donor] + higher_profit[donor]
        receiver = np.flatnonzero(profit > profit[donor])[receiver_offset]

        max_delta = min(0.50, current[k, donor])
        delta = rng.uniform(min(0.05, max_delta), max_delta)

        candidate = current.copy()

        candidate[k, donor] -= delta
        candidate[k, receiver] += delta

        result = evaluate_individual(
            candidate,
            dataset
        )

        if (
            result["feasible"]
            and result["profit"] > current_profit + 1e-9
        ):

            current = candidate
            current_profit = result["profit"]

    return current
