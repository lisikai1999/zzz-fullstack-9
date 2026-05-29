"""
Seed script: Generate sample data for development/testing.
Run: python -m scripts.seed_data
"""

import asyncio
import random
import numpy as np
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker

DATABASE_URL = "postgresql+asyncpg://postgres:postgres@localhost:5432/siteselection"

CENTER_LNG = 116.397
CENTER_LAT = 39.908

COMPETITOR_BRANDS = ["喜茶", "奈雪的茶", "蜜雪冰城", "茶百道", "古茗", "沪上阿姨", "书亦烧仙草", "CoCo都可"]
DISTRICTS = ["朝阳区", "海淀区", "西城区", "东城区", "丰台区", "石景山区"]


async def seed():
    engine = create_async_engine(DATABASE_URL)
    session_factory = async_sessionmaker(engine, class_=AsyncSession)

    async with session_factory() as db:
        # Seed residential blocks (~200)
        print("Seeding residential blocks...")
        for i in range(200):
            lng = CENTER_LNG + random.uniform(-0.1, 0.1)
            lat = CENTER_LAT + random.uniform(-0.08, 0.08)
            size = random.uniform(0.002, 0.008)
            pop = random.randint(500, 15000)
            district = random.choice(DISTRICTS)

            await db.execute(text("""
                INSERT INTO residential_block (name, geom, population, households, avg_income, city, district)
                VALUES (:name,
                        ST_Multi(ST_SetSRID(ST_MakeEnvelope(:w, :s, :e, :n), 4326)),
                        :pop, :households, :income, '北京', :district)
            """), {
                "name": f"小区_{i:03d}",
                "w": lng - size, "s": lat - size,
                "e": lng + size, "n": lat + size,
                "pop": pop,
                "households": pop // 3,
                "income": random.uniform(8000, 35000),
                "district": district,
            })

        # Seed competitors (~80)
        print("Seeding competitors...")
        for i in range(80):
            lng = CENTER_LNG + random.uniform(-0.08, 0.08)
            lat = CENTER_LAT + random.uniform(-0.06, 0.06)
            brand = random.choice(COMPETITOR_BRANDS)
            district = random.choice(DISTRICTS)

            await db.execute(text("""
                INSERT INTO competitor (brand, name, geom, address, city, district, monthly_revenue_estimate)
                VALUES (:brand, :name, ST_SetSRID(ST_MakePoint(:lng, :lat), 4326),
                        :address, '北京', :district, :revenue)
            """), {
                "brand": brand,
                "name": f"{brand}({district}店{i})",
                "lng": lng,
                "lat": lat,
                "address": f"{district}某路{random.randint(1,200)}号",
                "district": district,
                "revenue": random.uniform(50000, 300000),
            })

        # Seed candidate sites (~30)
        print("Seeding candidate sites...")
        for i in range(30):
            lng = CENTER_LNG + random.uniform(-0.06, 0.06)
            lat = CENTER_LAT + random.uniform(-0.05, 0.05)
            district = random.choice(DISTRICTS)

            await db.execute(text("""
                INSERT INTO candidate_site (name, geom, address, city, district,
                                           rent_monthly, area_sqm, floor_level, frontage_m)
                VALUES (:name, ST_SetSRID(ST_MakePoint(:lng, :lat), 4326),
                        :address, '北京', :district, :rent, :area, :floor, :frontage)
            """), {
                "name": f"铺位_{i:02d}_{district}",
                "lng": lng,
                "lat": lat,
                "address": f"{district}商业街{random.randint(1,50)}号",
                "district": district,
                "rent": random.uniform(8000, 80000),
                "area": random.uniform(30, 150),
                "floor": random.choice([1, 1, 1, 2, 2, 3]),
                "frontage": random.uniform(3, 15),
            })

        # Seed POI (~10000 for clustering demo)
        print("Seeding POI data (10000 points)...")
        categories = ["餐饮", "购物", "教育", "医疗", "交通", "住宅", "办公", "休闲"]
        batch_values = []
        for i in range(10000):
            lng = CENTER_LNG + random.uniform(-0.15, 0.15)
            lat = CENTER_LAT + random.uniform(-0.12, 0.12)
            cat = random.choice(categories)

            await db.execute(text("""
                INSERT INTO poi (name, category, sub_category, geom, city, district, population_weight)
                VALUES (:name, :category, :sub, ST_SetSRID(ST_MakePoint(:lng, :lat), 4326),
                        '北京', :district, :weight)
            """), {
                "name": f"POI_{i:05d}",
                "category": cat,
                "sub": f"{cat}_子类",
                "lng": lng,
                "lat": lat,
                "district": random.choice(DISTRICTS),
                "weight": random.uniform(0.5, 3.0),
            })

            if i % 1000 == 0:
                print(f"  ...{i}/10000")

        await db.commit()
        print("Seed data complete!")


if __name__ == "__main__":
    asyncio.run(seed())
