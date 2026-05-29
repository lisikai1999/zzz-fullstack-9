from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.schemas.spatial import SiteEvaluationRequest, SiteEvaluationResponse, Coordinate
from app.services.osrm import compute_isochrone
from app.services.spatial import (
    count_population_in_polygon,
    get_competitors_in_polygon,
    get_candidates,
)

router = APIRouter()

SCORE_WEIGHTS = {
    "population_walk": 0.35,
    "population_drive": 0.15,
    "competitor_penalty": -0.20,
    "rent_factor": -0.15,
    "frontage_bonus": 0.10,
    "floor_penalty": -0.05,
}


def compute_score(
    walk_pop: int,
    drive_pop: int,
    walk_competitors: int,
    drive_competitors: int,
    rent: float | None,
    frontage: float | None,
    floor_level: int | None,
) -> tuple[float, dict]:
    """Compute composite site score 0-100."""
    details = {}

    pop_score = min(walk_pop / 50000, 1.0) * 100
    details["walk_population_score"] = round(pop_score, 1)

    drive_pop_score = min(drive_pop / 200000, 1.0) * 100
    details["drive_population_score"] = round(drive_pop_score, 1)

    comp_penalty = min(walk_competitors / 10, 1.0) * 100
    details["competitor_penalty"] = round(comp_penalty, 1)

    rent_penalty = 0
    if rent:
        rent_penalty = min(rent / 100000, 1.0) * 100
    details["rent_penalty"] = round(rent_penalty, 1)

    frontage_bonus = 0
    if frontage:
        frontage_bonus = min(frontage / 15, 1.0) * 100
    details["frontage_bonus"] = round(frontage_bonus, 1)

    floor_pen = 0
    if floor_level and floor_level > 1:
        floor_pen = min((floor_level - 1) / 4, 1.0) * 100
    details["floor_penalty"] = round(floor_pen, 1)

    final = (
        SCORE_WEIGHTS["population_walk"] * pop_score
        + SCORE_WEIGHTS["population_drive"] * drive_pop_score
        + SCORE_WEIGHTS["competitor_penalty"] * comp_penalty
        + SCORE_WEIGHTS["rent_factor"] * rent_penalty
        + SCORE_WEIGHTS["frontage_bonus"] * frontage_bonus
        + SCORE_WEIGHTS["floor_penalty"] * floor_pen
    )
    final = max(0, min(100, final))
    details["final"] = round(final, 1)

    return round(final, 1), details


@router.post("", response_model=SiteEvaluationResponse)
async def evaluate_site(
    req: SiteEvaluationRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    综合评估候选铺位：计算步行/驾车等时圈，统计覆盖人群和竞品，
    结合租金、门面等因素输出综合评分。
    """
    if req.candidate_id:
        candidates = await get_candidates(db, [req.candidate_id])
        if not candidates:
            raise HTTPException(404, "候选铺位不存在")
        c = candidates[0]
        lng, lat = c["lng"], c["lat"]
        rent = c.get("rent_monthly")
        frontage = c.get("frontage_m")
        floor_level = c.get("floor_level")
    elif req.location:
        lng, lat = req.location.lng, req.location.lat
        rent = None
        frontage = None
        floor_level = None
    else:
        raise HTTPException(400, "需提供 candidate_id 或 location")

    walk_polygon = await compute_isochrone(lng, lat, "foot", req.walk_minutes)
    drive_polygon = await compute_isochrone(lng, lat, "car", req.drive_minutes)

    walk_pop = await count_population_in_polygon(db, walk_polygon)
    drive_pop = await count_population_in_polygon(db, drive_polygon)
    walk_comps = await get_competitors_in_polygon(db, walk_polygon)
    drive_comps = await get_competitors_in_polygon(db, drive_polygon)

    score, details = compute_score(
        walk_pop, drive_pop,
        len(walk_comps), len(drive_comps),
        rent, frontage, floor_level,
    )

    return SiteEvaluationResponse(
        location=Coordinate(lng=lng, lat=lat),
        walk_isochrone=walk_polygon,
        drive_isochrone=drive_polygon,
        walk_population=walk_pop,
        drive_population=drive_pop,
        walk_competitors=walk_comps,
        drive_competitors=drive_comps,
        score=score,
        score_details=details,
    )
