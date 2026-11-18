import { Component, DestroyRef, ElementRef, afterRenderEffect, inject, input, output, viewChild } from '@angular/core';
import * as L from 'leaflet';
import { Bodega, Coordenadas, UBICACION_INICIAL } from '../../../dominio/bodega';

/** Icono de pin rojo de bodega; atenuado para las bodegas que no se están ubicando. */
function iconoBodega(atenuada: boolean): L.DivIcon {
  return L.divIcon({
    className: '',
    html: `<span class="marcador-bodega${atenuada ? ' marcador-bodega--guardada' : ''}"></span>`,
    iconSize: [28, 36],
    iconAnchor: [14, 36],
  });
}

@Component({
  selector: 'app-mapa-bodega',
  templateUrl: './mapa-bodega.html',
})
export class MapaBodega {
  readonly bodegas = input<Bodega[]>([]);
  readonly ubicacion = input<Coordenadas | null>(null);
  readonly mover = output<Coordenadas>();
  private readonly contenedor = viewChild.required<ElementRef<HTMLElement>>('contenedor');
  private readonly capas = L.layerGroup();
  private mapa?: L.Map;

  /** Redibuja las bodegas y el pin cuando cambian, y libera el mapa al destruir el componente. */
  constructor() {
    afterRenderEffect(() => this.dibujar(this.bodegas(), this.ubicacion()));
    inject(DestroyRef).onDestroy(() => this.mapa?.remove());
  }

  /** Crea el mapa centrado en Ibarra; un clic mueve el pin cuando se está ubicando una bodega. */
  private crearMapa(): L.Map {
    const mapa = L.map(this.contenedor().nativeElement, { zoomControl: false }).setView(
      [UBICACION_INICIAL.latitud, UBICACION_INICIAL.longitud],
      15,
    );
    L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
      maxZoom: 19,
      attribution: 'Datos del mapa &copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> · Rutas OSRM',
    }).addTo(mapa);
    L.control.zoom({ position: 'bottomright' }).addTo(mapa);
    mapa.on('click', (evento: L.LeafletMouseEvent) => {
      if (this.ubicacion()) this.mover.emit({ latitud: evento.latlng.lat, longitud: evento.latlng.lng });
    });
    this.capas.addTo(mapa);
    return mapa;
  }

  /** Dibuja las bodegas guardadas y, si se está ubicando una, su pin arrastrable; encuadra lo dibujado. */
  private dibujar(bodegas: Bodega[], ubicacion: Coordenadas | null): void {
    const mapa = (this.mapa ??= this.crearMapa());
    this.capas.clearLayers();
    const puntos = bodegas.map((bodega) => L.latLng(bodega.latitud, bodega.longitud));
    bodegas.forEach((bodega, indice) =>
      L.marker(puntos[indice], { icon: iconoBodega(ubicacion !== null) }).bindTooltip(bodega.nombre).addTo(this.capas),
    );
    if (ubicacion) {
      const punto = L.latLng(ubicacion.latitud, ubicacion.longitud);
      const pin = L.marker(punto, { icon: iconoBodega(false), draggable: true, zIndexOffset: 1000 })
        .bindTooltip('Arrastra el pin para ajustar', { permanent: true, direction: 'top', offset: [0, -40] })
        .on('dragend', () => this.mover.emit({ latitud: pin.getLatLng().lat, longitud: pin.getLatLng().lng }))
        .addTo(this.capas);
      if (mapa.getZoom() < 14 || !mapa.getBounds().contains(punto)) mapa.setView(punto, 16);
    } else if (puntos.length) {
      mapa.fitBounds(L.latLngBounds(puntos), { paddingTopLeft: [440, 40], paddingBottomRight: [40, 40], maxZoom: 15 });
    }
  }
}
