import hashlib
import json as json_module

import httpx
import numpy as np
import redis.asyncio as aioredis
from shapely.geometry import shape, mapping, MultiPoint
from shapely.ops import unary_union, transform
from scipy.spatial import ConvexHull
import pyproj
from functools import partial

from app.config import get_settings


settings = get_settings()

_redis: aioredis.Redis | None = None


async def _get_redis() -> aioredis.Redis:
    global _redis
    if _redis is None:
        _redis = aioredis.from_url(settings.redis_url, decode_responses=True)
    return _redis


def _isochrone_cache_key(lng: float, lat: float, profile: str, duration_minutes: int) -> str:
    # Round to 5 decimal places (~1m precision) to allow minor coordinate jitter to hit cache
    raw = f"iso:{round(lng, 5)}:{round(lat, 5)}:{profile}:{duration_minutes}"
    return raw


async def compute_isochrone(
    lng: float, lat: float, profile: str, duration_minutes: int
) -> dict:
    """
    Compute isochrone polygon by sampling reachable points from OSRM
    and building a concave hull approximation.
    Results are cached in Redis with configurable TTL.
    """
    # --- Cache lookup ---
    cache_key = _isochrone_cache_key(lng, lat, profile, duration_minutes)
    try:
        r = await _get_redis()
        cached = await r.get(cache_key)
        if cached is not None:
            return json_module.loads(cached)
    except Exception:
        pass  # Redis down — fall through to compute

    osrm_url = settings.osrm_foot_url if profile == "foot" else settings.osrm_car_url
    duration_seconds = duration_minutes * 60

    bearings = np.linspace(0, 360, 36, endpoint=False)
    if profile == "foot":
        speed_ms = 1.4  # ~5 km/h
    else:
        speed_ms = 11.1  # ~40 km/h urban avg

    max_distance = speed_ms * duration_seconds
    destinations = []
    for bearing in bearings:
        for frac in [0.3, 0.6, 0.8, 1.0]:
            dist = max_distance * frac
            dx = dist * np.sin(np.radians(bearing))
            dy = dist * np.cos(np.radians(bearing))
            dest_lng = lng + (dx / 111320) / np.cos(np.radians(lat))
            dest_lat = lat + (dy / 110540)
            destinations.append((dest_lng, dest_lat))

    reachable_points = [(lng, lat)]
    batch_size = 50

    async with httpx.AsyncClient(timeout=30.0) as client:
        for i in range(0, len(destinations), batch_size):
            batch = destinations[i:i + batch_size]
            coords_str = f"{lng},{lat};" + ";".join(
                f"{d[0]},{d[1]}" for d in batch
            )
            url = f"{osrm_url}/table/v1/{profile}/{coords_str}"
            params = {"sources": "0", "annotations": "duration"}

            try:
                resp = await client.get(url, params=params)
                data = resp.json()
                if data.get("code") != "Ok":
                    continue
                durations = data["durations"][0]
                for idx, dur in enumerate(durations[1:], 0):
                    if dur is not None and dur <= duration_seconds:
                        ratio = dur / duration_seconds
                        reachable_points.append(batch[idx])
            except Exception:
                continue

    if len(reachable_points) < 4:
        from shapely.geometry import Point
        buffer_deg = max_distance / 111320
        polygon = Point(lng, lat).buffer(buffer_deg)
        return mapping(polygon)

    points = np.array(reachable_points)
    try:
        hull = ConvexHull(points)
        hull_points = points[hull.vertices]
        polygon = MultiPoint([(p[0], p[1]) for p in hull_points]).convex_hull

        project_to_meters = partial(
            pyproj.transform,
            pyproj.Proj("EPSG:4326"),
            pyproj.Proj("EPSG:3857"),
        )
        project_to_deg = partial(
            pyproj.transform,
            pyproj.Proj("EPSG:3857"),
            pyproj.Proj("EPSG:4326"),
        )
        polygon_m = transform(project_to_meters, polygon)
        smoothed = polygon_m.buffer(50).buffer(-30)
        polygon = transform(project_to_deg, smoothed)
    except Exception:
        polygon = MultiPoint(
            [(p[0], p[1]) for p in reachable_points]
        ).convex_hull

    result_geojson = mapping(polygon)

    # --- Cache write ---
    try:
        r = await _get_redis()
        await r.set(
            cache_key,
            json_module.dumps(result_geojson),
            ex=settings.isochrone_cache_ttl,
        )
    except Exception:
        pass  # Redis down — skip caching

    return result_geojson


async def get_route_duration(
    origin: tuple[float, float],
    destination: tuple[float, float],
    profile: str,
) -> float | None:
    """Get travel duration in seconds between two points."""
    osrm_url = settings.osrm_foot_url if profile == "foot" else settings.osrm_car_url
    coords = f"{origin[0]},{origin[1]};{destination[0]},{destination[1]}"
    url = f"{osrm_url}/route/v1/{profile}/{coords}"

    async with httpx.AsyncClient(timeout=10.0) as client:
        try:
            resp = await client.get(url, params={"overview": "false"})
            data = resp.json()
            if data.get("code") == "Ok":
                return data["routes"][0]["duration"]
        except Exception:
            pass
    return None


async def get_distance_matrix(
    origins: list[tuple[float, float]],
    destinations: list[tuple[float, float]],
    profile: str = "car",
) -> np.ndarray | None:
    """Compute full distance matrix via OSRM table service."""
    osrm_url = settings.osrm_foot_url if profile == "foot" else settings.osrm_car_url

    all_coords = origins + destinations
    coords_str = ";".join(f"{c[0]},{c[1]}" for c in all_coords)

    n_origins = len(origins)
    sources = ";".join(str(i) for i in range(n_origins))
    dests = ";".join(str(i) for i in range(n_origins, len(all_coords)))

    url = f"{osrm_url}/table/v1/{profile}/{coords_str}"
    params = {
        "sources": sources,
        "destinations": dests,
        "annotations": "duration",
    }

    async with httpx.AsyncClient(timeout=60.0) as client:
        try:
            resp = await client.get(url, params=params)
            data = resp.json()
            if data.get("code") == "Ok":
                return np.array(data["durations"])
        except Exception:
            pass
    return None
