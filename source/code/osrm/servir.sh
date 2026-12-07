#!/bin/sh
set -eu
datos=${OSRM_DATOS:-/datos}
pedidas=${OSRM_VELOCIDADES:-/velocidades}
red=$datos/ecuador.osrm
aplicada=$datos/velocidades_aplicadas
vigentes=$datos/velocidades_aplicadas.csv
fallida=ninguna
leer() { cat "$1" 2>/dev/null || true; }
servir() { osrm-routed --port 9002 --algorithm mld --max-table-size 500 "$red" & pid=$!; }
reiniciar() { kill "$pid" 2>/dev/null || true; wait "$pid" || true; servir; }
recustomizar() {
  cp "$red.geometry.base" "$red.geometry" || return 1
  if [ -s "$1" ]; then osrm-customize "$red" --segment-speed-file "$1"; else osrm-customize "$red"; fi
}
[ -f "$red.geometry.base" ] || cp "$red.geometry" "$red.geometry.base"
trap 'kill "$pid"; exit 0' TERM INT
servir
while true; do
  if ! kill -0 "$pid" 2>/dev/null; then
    echo "osrm-routed no está corriendo; se vuelve a arrancar" >&2
    servir
  fi
  pedida=$(leer "$pedidas/version")
  if [ "$pedida" != "$(leer "$aplicada")" ] && [ "$pedida" != "$fallida" ]; then
    echo "Aplicando las velocidades ${pedida:-base}"
    leer "$pedidas/velocidades.csv" > "$vigentes.nuevas"
    if recustomizar "$vigentes.nuevas"; then
      mv "$vigentes.nuevas" "$vigentes"
      reiniciar
      printf %s "$pedida" > "$aplicada"
      fallida=ninguna
    else
      [ -f "$vigentes" ] || : > "$aplicada"
      anterior=$(leer "$aplicada")
      echo "Error: osrm-customize falló con las velocidades ${pedida:-base}; se vuelve a las ${anterior:-base}" >&2
      fallida=$pedida
      recustomizar "$vigentes" || echo "Error: osrm-customize también falló con las velocidades ${anterior:-base}" >&2
      reiniciar
    fi
  fi
  sleep 2
done
