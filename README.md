# 奶茶选址评估系统

连锁奶茶品牌拓店决策支持工具——基于空间分析自动评估候选铺位。

## 架构

```
┌─────────────────────────────────────────────────────────┐
│  Frontend: Vue3 + MapboxGL + ElementPlus                │
│  - 地图等时圈可视化                                      │
│  - POI 动态聚合（zoom-aware DBSCAN）                    │
│  - 批量选址交互界面                                      │
├─────────────────────────────────────────────────────────┤
│  Backend: FastAPI                                        │
│  - /api/isochrone     等时圈计算                         │
│  - /api/evaluate      单点综合评估                       │
│  - /api/batch/select  P-中位数批量选址                   │
│  - /api/poi/clusters  DBSCAN 聚合层                     │
│  - /api/candidates    候选铺位 CRUD                      │
├─────────────────────────────────────────────────────────┤
│  Data Layer                                              │
│  - PostgreSQL + PostGIS (空间数据存储/查询)              │
│  - Redis (等时圈缓存/聚类缓存)                           │
│  - OSRM foot/car (路网等时圈计算)                        │
└─────────────────────────────────────────────────────────┘
```

## 核心功能

### 1. 等时圈分析
输入候选点坐标 + 出行方式 + 时间，调用 OSRM Table API 采样可达点，
构建凸包并平滑，得到"N分钟内可达"的多边形。再通过 PostGIS 空间查询
统计该范围内的居住人口和竞品门店数。

### 2. 综合评估评分
加权打分模型：
- 步行覆盖人口 (35%)
- 驾车覆盖人口 (15%)
- 竞品密度惩罚 (-20%)
- 租金惩罚 (-15%)
- 门面宽度加分 (10%)
- 非一楼惩罚 (-5%)

### 3. P-中位数批量选址
从 N 个候选点中选出最优 K 个：
- 构建候选点×需求点(住宅区重心)的距离矩阵（OSRM / haversine fallback）
- 贪心初始化 + Teitz-Bart 交换局部搜索
- 输出最优选址组合及覆盖率

### 4. POI 动态聚合
- 百万级 POI 按缩放级别预计算 DBSCAN 聚类
- zoom < 16: 返回聚类质心(圈圈+数字)
- zoom >= 16: 返回原始点
- 前端根据 moveend 事件动态加载当前视窗

## 快速开始

```bash
# 1. 准备 OSRM 数据
bash scripts/prepare_osrm.sh

# 2. 启动所有服务
docker-compose up -d

# 3. 灌入测试数据
cd backend && python -m scripts.seed_data

# 4. 触发聚类预计算
curl -X POST http://localhost:8000/api/poi/clusters/recompute

# 5. 访问前端
open http://localhost:3000
```

## 环境变量

| 变量 | 说明 | 默认值 |
|------|------|--------|
| `DATABASE_URL` | PostgreSQL 连接串 | `postgresql+asyncpg://postgres:postgres@db:5432/siteselection` |
| `REDIS_URL` | Redis 连接 | `redis://redis:6379/0` |
| `OSRM_FOOT_URL` | 步行路网服务 | `http://osrm-foot:5000` |
| `OSRM_CAR_URL` | 驾车路网服务 | `http://osrm-car:5000` |
| `MAPBOX_TOKEN` | Mapbox GL token | - |

## 目录结构

```
├── backend/
│   ├── app/
│   │   ├── api/            # FastAPI 路由
│   │   ├── models/         # SQLAlchemy + GeoAlchemy2 模型
│   │   ├── services/       # 业务逻辑 (OSRM, spatial, p-median, clustering)
│   │   └── schemas/        # Pydantic 请求/响应模型
│   └── Dockerfile
├── frontend/
│   └── src/
│       ├── views/          # MapView (等时圈) + BatchView (批量选址)
│       ├── composables/    # API 调用封装
│       └── stores/         # Pinia 状态管理
├── scripts/
│   ├── init_db.sql         # 建表 DDL
│   ├── seed_data.py        # 测试数据生成
│   └── prepare_osrm.sh    # OSRM 数据准备
└── docker-compose.yml
```
