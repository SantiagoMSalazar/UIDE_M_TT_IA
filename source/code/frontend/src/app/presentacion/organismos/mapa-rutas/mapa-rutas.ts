import { Component, DestroyRef, ElementRef, afterRenderEffect, inject, input, viewChild } from '@angular/core';
import * as L from 'leaflet';
import { GeometriaRuta, Parada, Ruta, colorVehiculo } from '../../../dominio/ejecucion';

const ICONO_BODEGA = L.divIcon({
  className: '',
  html: '<span class="marcador-bodega"></span>',
  iconSize: [28, 36],
  iconAnchor: [14, 36],
});

/** Texto plano para un tooltip, sin interpretar HTML. */
function texto(contenido: string): HTMLElement {
  const elemento = document.createElement('span');
  elemento.textContent = contenido;
  return elemento;
}

/** Marcador numerado de una parada con el color de su vehículo. */
function marcadorParada(parada: Parada, orden: number, color: string, atenuada: boolean): L.Marker {
  const icono = L.divIcon({
    className: '',
    html: `<span class="marcador-parada" style="background:${color}">${orden}</span>`,
    iconSize: [24, 24],
  });
  return L.marker([parada.latitud, parada.longitud], { icon: icono, opacity: atenuada ? 0.35 : 1 }).bindTooltip(
    texto(`${orden}. ${parada.amie} · ${parada.nombre} · ${parada.fin_servicio}`),
  );
}

@Component({
  selector: 'app-mapa-rutas',
  templateUrl: './mapa-rutas.html',
})
export class MapaRutas {
  readonly rutas = input<Ruta[]>([]);
  readonly geometrias = input<GeometriaRuta[]>([]);
  readonly seleccionada = input<number | null>(null);
  private readonly contenedor = viewChild.required<ElementRef<HTMLElement>>('contenedor');
  private readonly capas = L.layerGroup();
  private mapa?: L.Map;

  /** Redibuja el mapa cada vez que cambian las rutas, sus geometrías o la ruta elegida. */
  constructor() {
    afterRenderEffect(() => this.dibujar(this.rutas(), this.geometrias(), this.seleccionada()));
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
    this.capas.addTo(mapa);
    return mapa;
  }

  /** Dibuja la bodega, las paradas y cada ruta con el color de su vehículo, resalta la elegida y encuadra. */
  private dibujar(rutas: Ruta[], geometrias: GeometriaRuta[], seleccionada: number | null): void {
    const mapa = (this.mapa ??= this.crearMapa());
    const calles = new Map(geometrias.map((geometria) => [geometria.numero, geometria.coordenadas]));
    const encuadre = L.latLngBounds([]);
    this.capas.clearLayers();
    for (const ruta of rutas) {
      const elegida = ruta.numero === seleccionada;
      const atenuada = seleccionada !== null && !elegida;
      const color = colorVehiculo(ruta.vehiculo);
      const puntos = calles.get(ruta.numero) ?? ruta.paradas.map((parada) => [parada.latitud, parada.longitud]);
      const linea = L.polyline(puntos as L.LatLngExpression[], {
        color,
        weight: elegida ? 7 : 4,
        opacity: atenuada ? 0.25 : 0.9,
      }).addTo(this.capas);
      ruta.paradas.forEach((parada, indice) => marcadorParada(parada, indice + 1, color, atenuada).addTo(this.capas));
      if (elegida) linea.bringToFront();
      if (!atenuada) encuadre.extend(linea.getBounds());
    }
    const bodega = geometrias[0]?.coordenadas[0];
    if (bodega) L.marker(bodega, { icon: ICONO_BODEGA, zIndexOffset: 1000 }).bindTooltip('Bodega').addTo(this.capas);
    if (encuadre.isValid()) mapa.fitBounds(encuadre, { paddingTopLeft: [440, 40], paddingBottomRight: [40, 40] });
  }
}
