from sqlalchemy import Column, BigInteger, String, Float, Integer, DateTime, Date, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase
from geoalchemy2 import Geometry


class Base(DeclarativeBase):
    pass


class POI(Base):
    __tablename__ = "poi"

    id = Column(BigInteger, primary_key=True)
    name = Column(String(255), nullable=False)
    category = Column(String(100), nullable=False)
    sub_category = Column(String(100))
    geom = Column(Geometry("POINT", srid=4326), nullable=False)
    address = Column(String)
    city = Column(String(50))
    district = Column(String(50))
    population_weight = Column(Float, default=1.0)
    metadata = Column(JSONB, default={})
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class Competitor(Base):
    __tablename__ = "competitor"

    id = Column(BigInteger, primary_key=True)
    brand = Column(String(100), nullable=False)
    name = Column(String(255), nullable=False)
    geom = Column(Geometry("POINT", srid=4326), nullable=False)
    address = Column(String)
    city = Column(String(50))
    district = Column(String(50))
    monthly_revenue_estimate = Column(Float)
    opened_date = Column(Date)
    metadata = Column(JSONB, default={})
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class CandidateSite(Base):
    __tablename__ = "candidate_site"

    id = Column(BigInteger, primary_key=True)
    name = Column(String(255))
    geom = Column(Geometry("POINT", srid=4326), nullable=False)
    address = Column(String)
    city = Column(String(50))
    district = Column(String(50))
    rent_monthly = Column(Float)
    area_sqm = Column(Float)
    floor_level = Column(Integer)
    frontage_m = Column(Float)
    metadata = Column(JSONB, default={})
    score = Column(Float)
    score_details = Column(JSONB, default={})
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class ResidentialBlock(Base):
    __tablename__ = "residential_block"

    id = Column(BigInteger, primary_key=True)
    name = Column(String(255))
    geom = Column(Geometry("MULTIPOLYGON", srid=4326), nullable=False)
    population = Column(Integer, nullable=False, default=0)
    households = Column(Integer)
    avg_income = Column(Float)
    city = Column(String(50))
    district = Column(String(50))
    metadata = Column(JSONB, default={})


class POICluster(Base):
    __tablename__ = "poi_cluster"

    id = Column(BigInteger, primary_key=True)
    cluster_label = Column(Integer, nullable=False)
    zoom_level = Column(Integer, nullable=False)
    centroid = Column(Geometry("POINT", srid=4326), nullable=False)
    point_count = Column(Integer, nullable=False)
    bbox = Column(Geometry("POLYGON", srid=4326))
    category = Column(String(100))
    metadata = Column(JSONB, default={})


class IsochroneCache(Base):
    __tablename__ = "isochrone_cache"

    id = Column(BigInteger, primary_key=True)
    origin = Column(Geometry("POINT", srid=4326), nullable=False)
    profile = Column(String(20), nullable=False)
    duration_minutes = Column(Integer, nullable=False)
    polygon = Column(Geometry("POLYGON", srid=4326), nullable=False)
    computed_at = Column(DateTime(timezone=True), server_default=func.now())
