import { Component, DestroyRef, ElementRef, afterRenderEffect, inject, input, viewChild } from '@angular/core';
import * as L from 'leaflet';
import { CapaMapa } from '../../../dominio/comparacion';

const ICONO_BODEGA = L.divIcon({
  className: '',
  html: '<span class="marcador-bodega"></span>',
  iconSize: [28, 36],
  iconAnchor: [14, 36],
});

/** Marcador numerado de una parada con el color de su algoritmo y su nombre como tooltip. */
function marcadorParada(latitud: number, longitud: number, orden: number, color: string, nombre: string): L.Marker {
  const icono = L.divIcon({
    className: '',
    html: `<span class="marcador-parada" style="background:${color}">${orden}</span>`,
    iconSize: [24, 24],
  });
  const texto = document.createElement('span');
  texto.textContent = `${orden}. ${nombre}`;
  return L.marker([latitud, longitud], { icon: icono }).bindTooltip(texto);
}

@Component({
  selector: 'app-mapa-comparacion',
  templateUrl: './mapa-comparacion.html',
})
export class MapaComparacion {
  readonly capas = input<CapaMapa[]>([]);
  readonly deposito = input<{ latitud: number; longitud: number } | null>(null);
  private readonly contenedor = viewChild.required<ElementRef<HTMLElement>>('contenedor');
  private readonly dibujo = L.layerGroup();
  private mapa?: L.Map;

  /** Redibuja las capas cuando cambian los algoritmos visibles, el día y vehículo o el depósito. */
  constructor() {
    afterRenderEffect(() => this.dibujar(this.capas(), this.deposito()));
    inject(DestroyRef).onDestroy(() => this.mapa?.remove());
  }

  /** Crea el mapa con las teselas de OpenStreetMap centrado en Ibarra. */
  private crearMapa(): L.Map {
    const mapa = L.map(this.contenedor().nativeElement, { zoomControl: false }).setView([0.35, -78.12], 10);
    L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
      maxZoom: 19,
      attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> · Rutas OSRM',
    }).addTo(mapa);
    L.control.zoom({ position: 'bottomright' }).addTo(mapa);
    this.dibujo.addTo(mapa);
    return mapa;
  }

  /** Dibuja por calles las rutas de cada algoritmo visible con su color, ACO encima y más gruesa, y encuadra. */
  private dibujar(capas: CapaMapa[], deposito: { latitud: number; longitud: number } | null): void {
    const mapa = (this.mapa ??= this.crearMapa());
    const encuadre = L.latLngBounds([]);
    this.dibujo.clearLayers();
    for (const capa of [...capas].reverse()) {
      const calles = new Map(capa.geometrias.map((geometria) => [geometria.numero, geometria.coordenadas]));
      const principal = capa.algoritmo === 'aco';
      for (const ruta of capa.rutas) {
        const puntos = (calles.get(ruta.numero) ?? ruta.paradas.map((parada) => [parada.latitud, parada.longitud])) as L.LatLngExpression[];
        if (principal) L.polyline(puntos, { color: '#1557B0', weight: 8 }).addTo(this.dibujo);
        const linea = L.polyline(puntos, { color: capa.color, weight: principal ? 5 : 3, opacity: principal ? 1 : 0.7 }).addTo(this.dibujo);
        ruta.paradas.forEach((parada, indice) =>
          marcadorParada(parada.latitud, parada.longitud, indice + 1, capa.color, parada.nombre).addTo(this.dibujo),
        );
        encuadre.extend(linea.getBounds());
      }
    }
    if (deposito) {
      const punto: L.LatLngTuple = [deposito.latitud, deposito.longitud];
      L.marker(punto, { icon: ICONO_BODEGA, zIndexOffset: 1000 }).addTo(this.dibujo);
      encuadre.extend(punto);
    }
    if (encuadre.isValid()) mapa.fitBounds(encuadre, { paddingTopLeft: [600, 80], paddingBottomRight: [40, 100] });
  }
}
