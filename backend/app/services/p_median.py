"""
P-Median Facility Location Solver

Given:
  - A set of candidate facility locations (potential store sites)
  - A set of demand points (residential blocks with population weights)
  - A cost/distance matrix between candidates and demand points
  - K: number of facilities to open

Find: The K candidate locations that minimize the total weighted distance
from each demand point to its nearest open facility.

Uses a greedy + local-search heuristic:
  1. Greedy initialization: iteratively pick the candidate that reduces
     objective the most
  2. Swap-based local search (Teitz-Bart style): try swapping each selected
     with each unselected, keep improvements
"""

import numpy as np
from itertools import combinations


def solve_p_median(
    cost_matrix: np.ndarray,
    weights: np.ndarray,
    k: int,
    max_iterations: int = 500,
) -> tuple[list[int], float, int]:
    """
    Solve P-median problem.

    Args:
        cost_matrix: shape (n_candidates, n_demand_points), travel costs
        weights: shape (n_demand_points,), demand weights
        k: number of facilities to select
        max_iterations: max swap iterations for local search

    Returns:
        (selected_indices, objective_value, iterations_used)
    """
    n_candidates, n_demand = cost_matrix.shape
    assert len(weights) == n_demand
    assert k <= n_candidates

    if k == n_candidates:
        obj = _compute_objective(list(range(n_candidates)), cost_matrix, weights)
        return list(range(n_candidates)), obj, 0

    selected = _greedy_init(cost_matrix, weights, k)
    best_obj = _compute_objective(selected, cost_matrix, weights)

    iterations = 0
    improved = True

    while improved and iterations < max_iterations:
        improved = False
        iterations += 1

        unselected = [i for i in range(n_candidates) if i not in selected]

        for i_idx, i in enumerate(selected):
            best_swap_obj = best_obj
            best_swap_j = None

            for j in unselected:
                trial = selected.copy()
                trial[i_idx] = j
                trial_obj = _compute_objective(trial, cost_matrix, weights)

                if trial_obj < best_swap_obj:
                    best_swap_obj = trial_obj
                    best_swap_j = j

            if best_swap_j is not None:
                unselected.remove(best_swap_j)
                unselected.append(selected[i_idx])
                selected[i_idx] = best_swap_j
                best_obj = best_swap_obj
                improved = True
                break

    return selected, best_obj, iterations


def _greedy_init(
    cost_matrix: np.ndarray, weights: np.ndarray, k: int
) -> list[int]:
    """Greedy initialization: pick candidates one by one to minimize objective."""
    n_candidates = cost_matrix.shape[0]
    selected = []
    remaining = list(range(n_candidates))

    for _ in range(k):
        best_candidate = None
        best_obj = float("inf")

        for c in remaining:
            trial = selected + [c]
            obj = _compute_objective(trial, cost_matrix, weights)
            if obj < best_obj:
                best_obj = obj
                best_candidate = c

        selected.append(best_candidate)
        remaining.remove(best_candidate)

    return selected


def _compute_objective(
    selected: list[int], cost_matrix: np.ndarray, weights: np.ndarray
) -> float:
    """
    Compute weighted total distance:
    sum over demand points of (weight_j * min distance from j to any open facility)
    """
    if not selected:
        return float("inf")
    selected_costs = cost_matrix[selected, :]  # (k, n_demand)
    min_costs = selected_costs.min(axis=0)  # (n_demand,)
    return float(np.dot(weights, min_costs))


def compute_demand_coverage(
    selected: list[int],
    cost_matrix: np.ndarray,
    weights: np.ndarray,
    max_cost: float,
) -> float:
    """Compute total demand weight within max_cost of a selected facility."""
    if not selected:
        return 0.0
    selected_costs = cost_matrix[selected, :]
    min_costs = selected_costs.min(axis=0)
    covered_mask = min_costs <= max_cost
    return float(np.dot(weights, covered_mask))
