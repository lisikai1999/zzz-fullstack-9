from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
import numpy as np

from app.database import get_db
from app.schemas.spatial import BatchSelectionRequest, BatchSelectionResponse
from app.services.spatial import get_candidates, get_demand_points
from app.services.osrm import get_distance_matrix
from app.services.p_median import solve_p_median, compute_demand_coverage

router = APIRouter()


@router.post("/select", response_model=BatchSelectionResponse)
async def batch_select_sites(
    req: BatchSelectionRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    批量最优选址：基于 P-中位数模型，从候选铺位中选出 K 个最优门店位置，
    最小化需求点到最近门店的加权总距离。
    """
    candidates = await get_candidates(db, req.candidate_ids)
    if len(candidates) < req.k:
        raise HTTPException(400, f"候选点数量({len(candidates)})少于需要选出的数量({req.k})")

    demand_points = await get_demand_points(db)
    if not demand_points:
        raise HTTPException(400, "无需求点数据（住宅区块为空）")

    candidate_coords = [(c["lng"], c["lat"]) for c in candidates]
    demand_coords = [(d["lng"], d["lat"]) for d in demand_points]
    weights = np.array([d["weight"] for d in demand_points], dtype=float)

    if weights.sum() == 0:
        weights = np.ones(len(demand_points))
    else:
        weights = weights / weights.sum()

    cost_matrix = await get_distance_matrix(
        candidate_coords, demand_coords, profile="car"
    )

    if cost_matrix is None:
        cost_matrix = _haversine_matrix(candidate_coords, demand_coords)

    selected_indices, objective, iterations = solve_p_median(
        cost_matrix, weights, req.k
    )

    max_cost_seconds = req.max_distance_km * 1000 / 11.1
    coverage = compute_demand_coverage(
        selected_indices, cost_matrix, weights, max_cost_seconds
    )

    selected_sites = [candidates[i] for i in selected_indices]
    selected_ids = [candidates[i]["id"] for i in selected_indices]

    return BatchSelectionResponse(
        selected_ids=selected_ids,
        selected_sites=selected_sites,
        total_demand_covered=round(coverage * 100, 2),
        objective_value=round(objective, 4),
        iterations=iterations,
    )


def _haversine_matrix(
    origins: list[tuple[float, float]],
    destinations: list[tuple[float, float]],
) -> np.ndarray:
    """Fallback: compute haversine distance matrix in meters."""
    R = 6371000
    origins_arr = np.radians(np.array(origins))
    dests_arr = np.radians(np.array(destinations))

    dlat = dests_arr[:, 1][np.newaxis, :] - origins_arr[:, 1][:, np.newaxis]
    dlng = dests_arr[:, 0][np.newaxis, :] - origins_arr[:, 0][:, np.newaxis]

    lat1 = origins_arr[:, 1][:, np.newaxis]
    lat2 = dests_arr[:, 1][np.newaxis, :]

    a = np.sin(dlat / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin(dlng / 2) ** 2
    c = 2 * np.arcsin(np.sqrt(a))
    return R * c
