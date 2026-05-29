from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text

from app.database import get_db
from app.schemas.spatial import CandidateCreate

router = APIRouter()


@router.get("")
async def list_candidates(
    city: str | None = None,
    district: str | None = None,
    db: AsyncSession = Depends(get_db),
):
    """列出所有候选铺位。"""
    params = {}
    filters = []
    if city:
        filters.append("city = :city")
        params["city"] = city
    if district:
        filters.append("district = :district")
        params["district"] = district

    where = f"WHERE {' AND '.join(filters)}" if filters else ""
    query = text(f"""
        SELECT id, name, ST_X(geom) as lng, ST_Y(geom) as lat,
               address, city, district, rent_monthly, area_sqm,
               floor_level, frontage_m, score, score_details
        FROM candidate_site
        {where}
        ORDER BY score DESC NULLS LAST
    """)
    result = await db.execute(query, params)
    rows = result.fetchall()
    return [
        {
            "id": r.id, "name": r.name, "lng": r.lng, "lat": r.lat,
            "address": r.address, "city": r.city, "district": r.district,
            "rent_monthly": r.rent_monthly, "area_sqm": r.area_sqm,
            "floor_level": r.floor_level, "frontage_m": r.frontage_m,
            "score": r.score, "score_details": r.score_details,
        }
        for r in rows
    ]


@router.post("")
async def create_candidate(
    candidate: CandidateCreate,
    db: AsyncSession = Depends(get_db),
):
    """新增候选铺位。"""
    query = text("""
        INSERT INTO candidate_site (name, geom, address, city, district,
                                    rent_monthly, area_sqm, floor_level, frontage_m)
        VALUES (:name, ST_SetSRID(ST_MakePoint(:lng, :lat), 4326),
                :address, :city, :district, :rent, :area, :floor, :frontage)
        RETURNING id
    """)
    result = await db.execute(query, {
        "name": candidate.name,
        "lng": candidate.lng,
        "lat": candidate.lat,
        "address": candidate.address,
        "city": candidate.city,
        "district": candidate.district,
        "rent": candidate.rent_monthly,
        "area": candidate.area_sqm,
        "floor": candidate.floor_level,
        "frontage": candidate.frontage_m,
    })
    await db.commit()
    row = result.fetchone()
    return {"id": row.id, "message": "候选铺位创建成功"}


@router.delete("/{candidate_id}")
async def delete_candidate(
    candidate_id: int,
    db: AsyncSession = Depends(get_db),
):
    query = text("DELETE FROM candidate_site WHERE id = :id")
    await db.execute(query, {"id": candidate_id})
    await db.commit()
    return {"message": "已删除"}
