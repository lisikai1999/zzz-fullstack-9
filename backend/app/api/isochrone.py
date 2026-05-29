from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.schemas.spatial import IsochroneRequest, IsochroneResponse, Coordinate
from app.services.osrm import compute_isochrone
from app.services.spatial import (
    count_population_in_polygon,
    get_competitors_in_polygon,
    count_residential_blocks_in_polygon,
)

router = APIRouter()


@router.post("", response_model=IsochroneResponse)
async def calculate_isochrone(
    req: IsochroneRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    计算等时圈：给定原点、出行方式和时间，返回可达范围多边形，
    以及该范围内的覆盖人口、竞品门店。
    """
    polygon = await compute_isochrone(
        lng=req.origin.lng,
        lat=req.origin.lat,
        profile=req.profile.value,
        duration_minutes=req.duration_minutes,
    )

    population = await count_population_in_polygon(db, polygon)
    competitors = await get_competitors_in_polygon(db, polygon)
    blocks = await count_residential_blocks_in_polygon(db, polygon)

    return IsochroneResponse(
        origin=req.origin,
        profile=req.profile,
        duration_minutes=req.duration_minutes,
        polygon=polygon,
        population_covered=population,
        competitors_count=len(competitors),
        competitors=competitors,
        residential_blocks=blocks,
    )


@router.get("/presets")
async def get_presets():
    """返回常用等时圈预设参数。"""
    return {
        "presets": [
            {"label": "步行5分钟", "profile": "foot", "minutes": 5},
            {"label": "步行10分钟", "profile": "foot", "minutes": 10},
            {"label": "步行15分钟", "profile": "foot", "minutes": 15},
            {"label": "骑行10分钟", "profile": "foot", "minutes": 20},
            {"label": "驾车15分钟", "profile": "car", "minutes": 15},
            {"label": "驾车30分钟", "profile": "car", "minutes": 30},
        ]
    }
