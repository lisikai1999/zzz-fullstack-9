from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/siteselection"
    redis_url: str = "redis://localhost:6379/0"
    osrm_foot_url: str = "http://localhost:5001"
    osrm_car_url: str = "http://localhost:5002"
    isochrone_cache_ttl: int = 86400
    cluster_cache_ttl: int = 3600

    class Config:
        env_file = ".env"


@lru_cache
def get_settings() -> Settings:
    return Settings()
