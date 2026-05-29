from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api import isochrone, site_evaluation, batch_selection, poi_cluster, candidates

app = FastAPI(
    title="奶茶选址评估系统",
    description="基于空间分析的连锁奶茶品牌拓店决策支持工具",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(isochrone.router, prefix="/api/isochrone", tags=["等时圈"])
app.include_router(site_evaluation.router, prefix="/api/evaluate", tags=["选址评估"])
app.include_router(batch_selection.router, prefix="/api/batch", tags=["批量选址"])
app.include_router(poi_cluster.router, prefix="/api/poi", tags=["POI聚合"])
app.include_router(candidates.router, prefix="/api/candidates", tags=["候选铺位"])


@app.get("/health")
async def health():
    return {"status": "ok"}
