from sqlalchemy import text, func
from sqlalchemy.ext.asyncio import AsyncSession
from shapely.geometry import shape
from geoalchemy2.functions import ST_Within, ST_Intersects, ST_AsGeoJSON, ST_GeomFromGeoJSON
import json


async def count_population_in_polygon(db: AsyncSession, polygon_geojson: dict) -> int:
    """
    Count population in residential blocks weighted by the fraction of
    the block's area that actually falls within the polygon.
    This avoids overcounting when a block only has a small overlap.
    """
    geojson_str = json.dumps(polygon_geojson)
    query = text("""
        SELECT COALESCE(SUM(
            population * (
                ST_Area(ST_Intersection(geom, iso.poly)) /
                NULLIF(ST_Area(geom), 0)
            )
        ), 0)::int as total_pop
        FROM residential_block,
             LATERAL (SELECT ST_SetSRID(ST_GeomFromGeoJSON(:polygon), 4326) AS poly) iso
        WHERE ST_Intersects(geom, iso.poly)
    """)
    result = await db.execute(query, {"polygon": geojson_str})
    row = result.fetchone()
    return row.total_pop if row else 0


async def count_residential_blocks_in_polygon(db: AsyncSession, polygon_geojson: dict) -> int:
    geojson_str = json.dumps(polygon_geojson)
    query = text("""
        SELECT COUNT(*) as cnt
        FROM residential_block
        WHERE ST_Intersects(
            geom,
            ST_SetSRID(ST_GeomFromGeoJSON(:polygon), 4326)
        )
    """)
    result = await db.execute(query, {"polygon": geojson_str})
    row = result.fetchone()
    return row.cnt if row else 0


async def get_competitors_in_polygon(db: AsyncSession, polygon_geojson: dict) -> list[dict]:
    """Find all competitor stores within the isochrone polygon."""
    geojson_str = json.dumps(polygon_geojson)
    query = text("""
        SELECT
            id, brand, name, address,
            ST_X(geom) as lng, ST_Y(geom) as lat,
            monthly_revenue_estimate
        FROM competitor
        WHERE ST_Within(
            geom,
            ST_SetSRID(ST_GeomFromGeoJSON(:polygon), 4326)
        )
    """)
    result = await db.execute(query, {"polygon": geojson_str})
    rows = result.fetchall()
    return [
        {
            "id": r.id,
            "brand": r.brand,
            "name": r.name,
            "address": r.address,
            "lng": r.lng,
            "lat": r.lat,
            "monthly_revenue_estimate": r.monthly_revenue_estimate,
        }
        for r in rows
    ]


async def get_poi_in_bbox(
    db: AsyncSession,
    west: float, south: float, east: float, north: float,
    category: str | None = None,
    limit: int = 5000,
) -> list[dict]:
    """Get POI points within bounding box."""
    params = {"west": west, "south": south, "east": east, "north": north, "limit": limit}
    category_filter = ""
    if category:
        category_filter = "AND category = :category"
        params["category"] = category

    query = text(f"""
        SELECT id, name, category, sub_category,
               ST_X(geom) as lng, ST_Y(geom) as lat,
               population_weight
        FROM poi
        WHERE geom && ST_MakeEnvelope(:west, :south, :east, :north, 4326)
        {category_filter}
        LIMIT :limit
    """)
    result = await db.execute(query, params)
    rows = result.fetchall()
    return [
        {
            "id": r.id,
            "name": r.name,
            "category": r.category,
            "sub_category": r.sub_category,
            "lng": r.lng,
            "lat": r.lat,
            "population_weight": r.population_weight,
        }
        for r in rows
    ]


async def get_clusters_in_bbox(
    db: AsyncSession,
    west: float, south: float, east: float, north: float,
    zoom: int,
    category: str | None = None,
) -> list[dict]:
    """Get pre-computed clusters for the given zoom and bbox."""
    params = {"west": west, "south": south, "east": east, "north": north, "zoom": zoom}
    category_filter = ""
    if category:
        category_filter = "AND category = :category"
        params["category"] = category

    query = text(f"""
        SELECT cluster_label, ST_X(centroid) as lng, ST_Y(centroid) as lat,
               point_count, category, metadata
        FROM poi_cluster
        WHERE zoom_level = :zoom
          AND centroid && ST_MakeEnvelope(:west, :south, :east, :north, 4326)
          {category_filter}
    """)
    result = await db.execute(query, params)
    rows = result.fetchall()
    return [
        {
            "cluster_label": r.cluster_label,
            "lng": r.lng,
            "lat": r.lat,
            "point_count": r.point_count,
            "category": r.category,
            "metadata": r.metadata,
        }
        for r in rows
    ]


async def get_candidates(db: AsyncSession, ids: list[int] | None = None) -> list[dict]:
    """Get candidate sites, optionally filtered by IDs."""
    if ids:
        query = text("""
            SELECT id, name, ST_X(geom) as lng, ST_Y(geom) as lat,
                   address, city, district, rent_monthly, area_sqm,
                   floor_level, frontage_m, score, score_details
            FROM candidate_site
            WHERE id = ANY(:ids)
        """)
        result = await db.execute(query, {"ids": ids})
    else:
        query = text("""
            SELECT id, name, ST_X(geom) as lng, ST_Y(geom) as lat,
                   address, city, district, rent_monthly, area_sqm,
                   floor_level, frontage_m, score, score_details
            FROM candidate_site
            ORDER BY id
        """)
        result = await db.execute(query)
    rows = result.fetchall()
    return [
        {
            "id": r.id,
            "name": r.name,
            "lng": r.lng,
            "lat": r.lat,
            "address": r.address,
            "city": r.city,
            "district": r.district,
            "rent_monthly": r.rent_monthly,
            "area_sqm": r.area_sqm,
            "floor_level": r.floor_level,
            "frontage_m": r.frontage_m,
            "score": r.score,
            "score_details": r.score_details,
        }
        for r in rows
    ]


async def get_demand_points(db: AsyncSession, bbox: tuple | None = None) -> list[dict]:
    """Get demand points (residential block centroids with population as weight)."""
    if bbox:
        query = text("""
            SELECT id, name,
                   ST_X(ST_Centroid(geom)) as lng,
                   ST_Y(ST_Centroid(geom)) as lat,
                   population as weight
            FROM residential_block
            WHERE ST_Centroid(geom) && ST_MakeEnvelope(:west, :south, :east, :north, 4326)
        """)
        result = await db.execute(
            query, {"west": bbox[0], "south": bbox[1], "east": bbox[2], "north": bbox[3]}
        )
    else:
        query = text("""
            SELECT id, name,
                   ST_X(ST_Centroid(geom)) as lng,
                   ST_Y(ST_Centroid(geom)) as lat,
                   population as weight
            FROM residential_block
        """)
        result = await db.execute(query)
    rows = result.fetchall()
    return [
        {"id": r.id, "name": r.name, "lng": r.lng, "lat": r.lat, "weight": r.weight}
        for r in rows
    ]
