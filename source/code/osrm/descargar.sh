#!/bin/sh
set -eu
if [ -f /datos/ecuador.osm.pbf ]; then
  echo "El extracto de Ecuador ya está descargado."
  exit 0
fi
echo "Descargando $OSRM_URL_EXTRACTO"
curl -fL --retry 3 -o /datos/ecuador.osm.pbf.parcial "$OSRM_URL_EXTRACTO"
mv /datos/ecuador.osm.pbf.parcial /datos/ecuador.osm.pbf
