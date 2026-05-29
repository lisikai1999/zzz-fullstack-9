CREATE EXTENSION IF NOT EXISTS postgis;
CREATE EXTENSION IF NOT EXISTS postgis_topology;
CREATE EXTENSION IF NOT EXISTS pg_trgm;

CREATE TABLE IF NOT EXISTS poi (
    id BIGSERIAL PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    category VARCHAR(100) NOT NULL,
    sub_category VARCHAR(100),
    geom GEOMETRY(Point, 4326) NOT NULL,
    address TEXT,
    city VARCHAR(50),
    district VARCHAR(50),
    population_weight FLOAT DEFAULT 1.0,
    metadata JSONB DEFAULT '{}',
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_poi_geom ON poi USING GIST(geom);
CREATE INDEX idx_poi_category ON poi(category);
CREATE INDEX idx_poi_city_district ON poi(city, district);

CREATE TABLE IF NOT EXISTS competitor (
    id BIGSERIAL PRIMARY KEY,
    brand VARCHAR(100) NOT NULL,
    name VARCHAR(255) NOT NULL,
    geom GEOMETRY(Point, 4326) NOT NULL,
    address TEXT,
    city VARCHAR(50),
    district VARCHAR(50),
    monthly_revenue_estimate FLOAT,
    opened_date DATE,
    metadata JSONB DEFAULT '{}',
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_competitor_geom ON competitor USING GIST(geom);
CREATE INDEX idx_competitor_brand ON competitor(brand);

CREATE TABLE IF NOT EXISTS candidate_site (
    id BIGSERIAL PRIMARY KEY,
    name VARCHAR(255),
    geom GEOMETRY(Point, 4326) NOT NULL,
    address TEXT,
    city VARCHAR(50),
    district VARCHAR(50),
    rent_monthly FLOAT,
    area_sqm FLOAT,
    floor_level INT,
    frontage_m FLOAT,
    metadata JSONB DEFAULT '{}',
    score FLOAT,
    score_details JSONB DEFAULT '{}',
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_candidate_geom ON candidate_site USING GIST(geom);

CREATE TABLE IF NOT EXISTS residential_block (
    id BIGSERIAL PRIMARY KEY,
    name VARCHAR(255),
    geom GEOMETRY(MultiPolygon, 4326) NOT NULL,
    population INT NOT NULL DEFAULT 0,
    households INT DEFAULT 0,
    avg_income FLOAT,
    city VARCHAR(50),
    district VARCHAR(50),
    metadata JSONB DEFAULT '{}'
);

CREATE INDEX idx_residential_geom ON residential_block USING GIST(geom);

CREATE TABLE IF NOT EXISTS poi_cluster (
    id BIGSERIAL PRIMARY KEY,
    cluster_label INT NOT NULL,
    zoom_level INT NOT NULL,
    centroid GEOMETRY(Point, 4326) NOT NULL,
    point_count INT NOT NULL,
    bbox GEOMETRY(Polygon, 4326),
    category VARCHAR(100),
    metadata JSONB DEFAULT '{}'
);

CREATE INDEX idx_cluster_zoom ON poi_cluster(zoom_level);
CREATE INDEX idx_cluster_centroid ON poi_cluster USING GIST(centroid);

CREATE TABLE IF NOT EXISTS isochrone_cache (
    id BIGSERIAL PRIMARY KEY,
    origin GEOMETRY(Point, 4326) NOT NULL,
    profile VARCHAR(20) NOT NULL,
    duration_minutes INT NOT NULL,
    polygon GEOMETRY(Polygon, 4326) NOT NULL,
    computed_at TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE(origin, profile, duration_minutes)
);

CREATE INDEX idx_isochrone_origin ON isochrone_cache USING GIST(origin);
