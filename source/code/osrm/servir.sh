#!/bin/sh
set -eu
red=/datos/ecuador.osrm
aplicada=/datos/velocidades_aplicadas
leer() { cat "$1" 2>/dev/null || true; }
servir() { osrm-routed --algorithm mld --max-table-size 500 "$red" & pid=$!; }
[ -f "$red.geometry.base" ] || cp "$red.geometry" "$red.geometry.base"
trap 'kill "$pid"; exit 0' TERM INT
servir
while true; do
  pedida=$(leer /velocidades/version)
  if [ "$pedida" != "$(leer "$aplicada")" ]; then
    echo "Aplicando las velocidades ${pedida:-base}"
    cp "$red.geometry.base" "$red.geometry"
    if [ -s /velocidades/velocidades.csv ]; then
      osrm-customize "$red" --segment-speed-file /velocidades/velocidades.csv
    else
      osrm-customize "$red"
    fi
    kill "$pid"
    wait "$pid" || true
    servir
    printf %s "$pedida" > "$aplicada"
  fi
  sleep 2
done
