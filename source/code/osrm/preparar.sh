#!/bin/sh
set -eu
if [ -f /datos/.preparado ]; then
  echo "La red vial de Ecuador ya está preparada."
  exit 0
fi
rm -f /datos/ecuador.osrm.geometry.base /datos/velocidades_aplicadas /datos/velocidades_aplicadas.csv
osrm-extract -p /opt/car.lua /datos/ecuador.osm.pbf
osrm-partition /datos/ecuador.osrm
osrm-customize /datos/ecuador.osrm
touch /datos/.preparado
