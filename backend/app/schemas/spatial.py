from pydantic import BaseModel, Field
from typing import Optional
from enum import Enum


class TravelProfile(str, Enum):
    FOOT = "foot"
    CAR = "car"


class Coordinate(BaseModel):
    lng: float = Field(..., ge=-180, le=180)
    lat: float = Field(..., ge=-90, le=90)


class IsochroneRequest(BaseModel):
    origin: Coordinate
    profile: TravelProfile = TravelProfile.FOOT
    duration_minutes: int = Field(15, ge=1, le=120)


class IsochroneResponse(BaseModel):
    origin: Coordinate
    profile: TravelProfile
    duration_minutes: int
    polygon: dict  # GeoJSON Polygon
    population_covered: int
    competitors_count: int
    competitors: list[dict]
    residential_blocks: int


class SiteEvaluationRequest(BaseModel):
    candidate_id: Optional[int] = None
    location: Optional[Coordinate] = None
    walk_minutes: int = Field(15, ge=1, le=60)
    drive_minutes: int = Field(30, ge=1, le=120)


class SiteEvaluationResponse(BaseModel):
    location: Coordinate
    walk_isochrone: dict
    drive_isochrone: dict
    walk_population: int
    drive_population: int
    walk_competitors: list[dict]
    drive_competitors: list[dict]
    score: float
    score_details: dict


class BatchSelectionRequest(BaseModel):
    candidate_ids: list[int] = Field(..., min_length=2)
    k: int = Field(..., ge=1, description="选出的最优点数量")
    demand_weight_field: str = Field("population", description="需求点权重字段")
    max_distance_km: float = Field(5.0, ge=0.1, le=50.0)


class BatchSelectionResponse(BaseModel):
    selected_ids: list[int]
    selected_sites: list[dict]
    total_demand_covered: float
    objective_value: float
    iterations: int


class ClusterRequest(BaseModel):
    bbox: list[float] = Field(..., min_length=4, max_length=4, description="[west, south, east, north]")
    zoom: int = Field(..., ge=0, le=20)
    category: Optional[str] = None


class ClusterResponse(BaseModel):
    type: str = "FeatureCollection"
    features: list[dict]
    total_points: int
    cluster_count: int


class CandidateCreate(BaseModel):
    name: Optional[str] = None
    lng: float
    lat: float
    address: Optional[str] = None
    city: Optional[str] = None
    district: Optional[str] = None
    rent_monthly: Optional[float] = None
    area_sqm: Optional[float] = None
    floor_level: Optional[int] = None
    frontage_m: Optional[float] = None
