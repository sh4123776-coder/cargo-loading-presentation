
import numpy as np

from constraints import repair_individual


# =====================================================
# 1. TOURNAMENT SELECTION
# =====================================================

def tournament_selection(
    population,
    fitness_values,
    tournament_size=3,
    rng=None
):

    if rng is None:
        rng = np.random.default_rng()

    if tournament_size > len(population):
        raise ValueError(
            "Tournament size cannot exceed population size."
        )

    candidates = rng.choice(
        len(population),
        size=tournament_size,
        replace=False
    )

    winner = candidates[
        np.argmax(fitness_values[candidates])
    ]

    return int(winner)


# =====================================================
# 2. ARITHMETIC CROSSOVER
# =====================================================

def arithmetic_crossover(parent1, parent2, rng=None):

    if rng is None:
        rng = np.random.default_rng()

    alpha = rng.random(parent1.shape)

    child1 = (
        alpha * parent1
        + (1 - alpha) * parent2
    )

    child2 = (
        (1 - alpha) * parent1
        + alpha * parent2
    )

    return child1, child2


# =====================================================
# 3. MUTATION
# =====================================================

def mutation(
    individual,
    dataset,
    mutation_rate=0.20,
    mutation_scale=0.30,
    rng=None
):

    if rng is None:
        rng = np.random.default_rng()

    mutated = individual.copy()

    # Gaussian mutation
    mask = rng.random(mutated.shape) < mutation_rate

    random_changes = rng.normal(
        0,
        mutation_scale,
        mutated.shape
    )

    mutated[mask] += random_changes[mask]

    mutated = np.maximum(mutated, 0)

    # Mutation by cargo transfer
    if rng.random() < 0.5 and mutated.shape[1] >= 2:

        k = rng.integers(mutated.shape[0])

        donor, receiver = rng.choice(
            mutated.shape[1],
            size=2,
            replace=False
        )

        quantity = mutated[k, donor] * rng.random()

        mutated[k, donor] -= quantity
        mutated[k, receiver] += quantity

    # Repair after mutation
    mutated = repair_individual(
        mutated,
        dataset,
        rng
    )

    return mutated
