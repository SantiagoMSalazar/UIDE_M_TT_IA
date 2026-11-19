import { Component, DestroyRef, ElementRef, afterNextRender, inject, viewChild } from '@angular/core';
import * as L from 'leaflet';

@Component({
  selector: 'app-mapa-decorativo',
  templateUrl: './mapa-decorativo.html',
})
export class MapaDecorativo {
  private readonly contenedor = viewChild.required<ElementRef<HTMLElement>>('contenedor');
  private mapa?: L.Map;

  /** Crea el mapa al primer renderizado y lo libera al destruir el componente. */
  constructor() {
    afterNextRender(() => (this.mapa = this.crearMapa()));
    inject(DestroyRef).onDestroy(() => this.mapa?.remove());
  }

  /** Mapa fijo de Imbabura con las teselas de OpenStreetMap, sin interacción ni datos de rutas. */
  private crearMapa(): L.Map {
    const mapa = L.map(this.contenedor().nativeElement, {
      zoomControl: false,
      dragging: false,
      scrollWheelZoom: false,
      doubleClickZoom: false,
      boxZoom: false,
      keyboard: false,
      touchZoom: false,
    }).setView([0.3, -78.2], 11);
    L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
      maxZoom: 19,
      attribution: 'Datos del mapa &copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> · Rutas OSRM',
    }).addTo(mapa);
    return mapa;
  }
}
