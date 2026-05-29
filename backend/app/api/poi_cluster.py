from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.schemas.spatial import ClusterRequest, ClusterResponse
from app.services.spatial import get_clusters_in_bbox, get_poi_in_bbox
from app.services.clustering import recompute_all_clusters, compute_clusters_for_zoom

router = APIRouter()

CLUSTER_ZOOM_THRESHOLD = 16


@router.post("/clusters", response_model=ClusterResponse)
async def get_poi_clustered(
    req: ClusterRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    按缩放级别返回 POI 数据：
    - zoom < 16: 返回预计算的 DBSCAN 聚类质心（聚合圈）
    - zoom >= 16: 返回原始 POI 点
    """
    west, south, east, north = req.bbox

    if req.zoom >= CLUSTER_ZOOM_THRESHOLD:
        points = await get_poi_in_bbox(db, west, south, east, north, req.category)
        features = [
            {
                "type": "Feature",
                "geometry": {
                    "type": "Point",
                    "coordinates": [p["lng"], p["lat"]],
                },
                "properties": {
                    "id": p["id"],
                    "name": p["name"],
                    "category": p["category"],
                    "sub_category": p["sub_category"],
                    "cluster": False,
                    "point_count": 1,
                },
            }
            for p in points
        ]
        return ClusterResponse(
            features=features,
            total_points=len(features),
            cluster_count=0,
        )

    clusters = await get_clusters_in_bbox(
        db, west, south, east, north, req.zoom, req.category
    )
    features = [
        {
            "type": "Feature",
            "geometry": {
                "type": "Point",
                "coordinates": [c["lng"], c["lat"]],
            },
            "properties": {
                "cluster_label": c["cluster_label"],
                "point_count": c["point_count"],
                "category": c["category"],
                "cluster": True,
            },
        }
        for c in clusters
    ]
    total_points = sum(c["point_count"] for c in clusters)

    return ClusterResponse(
        features=features,
        total_points=total_points,
        cluster_count=len(clusters),
    )


@router.post("/clusters/recompute")
async def trigger_cluster_recompute(
    zoom: int | None = Query(None, ge=5, le=15),
    category: str | None = None,
    db: AsyncSession = Depends(get_db),
):
    """
    触发 DBSCAN 聚类重新计算。
    可指定特定 zoom 或全量重算。
    """
    if zoom is not None:
        count = await compute_clusters_for_zoom(db, zoom, category)
        return {"zoom": zoom, "clusters_created": count}

    results = await recompute_all_clusters(db)
    return {"message": "全部缩放级别聚类已重算", "results": results}
