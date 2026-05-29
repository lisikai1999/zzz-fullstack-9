"""
DBSCAN-based POI clustering for multi-zoom aggregation.

Pre-computes clusters at different zoom levels so the frontend can
request aggregated data at coarse zooms and raw points at fine zooms.

Zoom level -> eps mapping (approximate):
  zoom 5:  ~50km
  zoom 8:  ~5km
  zoom 10: ~1.5km
  zoom 12: ~400m
  zoom 14: ~100m
  zoom 16+: raw points, no clustering
"""

import numpy as np
from sklearn.cluster import DBSCAN
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

ZOOM_EPS_MAP = {
    5: 0.5,
    6: 0.3,
    7: 0.15,
    8: 0.08,
    9: 0.04,
    10: 0.02,
    11: 0.01,
    12: 0.005,
    13: 0.0025,
    14: 0.001,
    15: 0.0005,
}

MIN_SAMPLES_MAP = {
    5: 10,
    6: 8,
    7: 6,
    8: 5,
    9: 4,
    10: 3,
    11: 3,
    12: 2,
    13: 2,
    14: 2,
    15: 2,
}


async def compute_clusters_for_zoom(
    db: AsyncSession,
    zoom: int,
    category: str | None = None,
) -> int:
    """
    Run DBSCAN on all POI at a given zoom level and store clusters.
    Returns number of clusters created.
    """
    if zoom > 15:
        return 0

    eps = ZOOM_EPS_MAP.get(zoom, 0.001)
    min_samples = MIN_SAMPLES_MAP.get(zoom, 2)

    params = {}
    category_filter = ""
    if category:
        category_filter = "WHERE category = :category"
        params["category"] = category

    query = text(f"""
        SELECT id, ST_X(geom) as lng, ST_Y(geom) as lat, category
        FROM poi
        {category_filter}
    """)
    result = await db.execute(query, params)
    rows = result.fetchall()

    if not rows:
        return 0

    coords = np.array([(r.lng, r.lat) for r in rows])
    categories = [r.category for r in rows]

    clustering = DBSCAN(eps=eps, min_samples=min_samples, metric="euclidean")
    labels = clustering.fit_predict(coords)

    unique_labels = set(labels)
    unique_labels.discard(-1)

    delete_params = {"zoom": zoom}
    delete_filter = ""
    if category:
        delete_filter = "AND category = :category"
        delete_params["category"] = category

    await db.execute(
        text(f"DELETE FROM poi_cluster WHERE zoom_level = :zoom {delete_filter}"),
        delete_params,
    )

    clusters_created = 0
    for label in unique_labels:
        mask = labels == label
        cluster_coords = coords[mask]
        cluster_cats = [categories[i] for i, m in enumerate(mask) if m]

        centroid_lng = float(cluster_coords[:, 0].mean())
        centroid_lat = float(cluster_coords[:, 1].mean())
        point_count = int(mask.sum())

        min_lng = float(cluster_coords[:, 0].min())
        max_lng = float(cluster_coords[:, 0].max())
        min_lat = float(cluster_coords[:, 1].min())
        max_lat = float(cluster_coords[:, 1].max())

        from collections import Counter
        dominant_category = Counter(cluster_cats).most_common(1)[0][0]

        await db.execute(
            text("""
                INSERT INTO poi_cluster (cluster_label, zoom_level, centroid,
                                         point_count, bbox, category, metadata)
                VALUES (:label, :zoom,
                        ST_SetSRID(ST_MakePoint(:lng, :lat), 4326),
                        :count,
                        ST_MakeEnvelope(:min_lng, :min_lat, :max_lng, :max_lat, 4326),
                        :category,
                        :metadata)
            """),
            {
                "label": int(label),
                "zoom": zoom,
                "lng": centroid_lng,
                "lat": centroid_lat,
                "count": point_count,
                "min_lng": min_lng,
                "min_lat": min_lat,
                "max_lng": max_lng,
                "max_lat": max_lat,
                "category": dominant_category,
                "metadata": "{}",
            },
        )
        clusters_created += 1

    await db.commit()
    return clusters_created


async def recompute_all_clusters(db: AsyncSession) -> dict:
    """Recompute DBSCAN clusters for all zoom levels."""
    results = {}
    for zoom in range(5, 16):
        count = await compute_clusters_for_zoom(db, zoom)
        results[zoom] = count
    return results
