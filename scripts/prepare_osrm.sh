#!/bin/bash
# OSRM Data Preparation
# Download OSM data for your region and pre-process for foot/car routing.
#
# Example for Beijing:
# 1. Download PBF:
#    wget https://download.geofabrik.de/asia/china-latest.osm.pbf -O data/osrm/china.osm.pbf
#
# 2. Extract foot profile:
#    docker run -t -v $(pwd)/data/osrm:/data osrm/osrm-backend:v5.27.1 \
#      osrm-extract -p /opt/foot.lua /data/china.osm.pbf
#    docker run -t -v $(pwd)/data/osrm:/data osrm/osrm-backend:v5.27.1 \
#      osrm-partition /data/china.osrm
#    docker run -t -v $(pwd)/data/osrm:/data osrm/osrm-backend:v5.27.1 \
#      osrm-customize /data/china.osrm
#    mv data/osrm/china.osrm* -> rename to foot.osrm*
#
# 3. Extract car profile:
#    docker run -t -v $(pwd)/data/osrm:/data osrm/osrm-backend:v5.27.1 \
#      osrm-extract -p /opt/car.lua /data/china.osm.pbf
#    docker run -t -v $(pwd)/data/osrm:/data osrm/osrm-backend:v5.27.1 \
#      osrm-partition /data/china.osrm
#    docker run -t -v $(pwd)/data/osrm:/data osrm/osrm-backend:v5.27.1 \
#      osrm-customize /data/china.osrm
#    mv data/osrm/china.osrm* -> rename to car.osrm*
#
# For development, use a smaller extract (e.g. beijing from BBBike):
#    wget https://download.bbbike.org/osm/bbbike/Beijing/Beijing.osm.pbf

echo "Please download and prepare OSRM data. See comments in this script."
echo "Place processed files in data/osrm/ as foot.osrm* and car.osrm*"

mkdir -p data/osrm
