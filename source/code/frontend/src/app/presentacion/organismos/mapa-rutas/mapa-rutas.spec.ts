import { TestBed } from '@angular/core/testing';
import * as L from 'leaflet';
import { Ruta } from '../../../dominio/ejecucion';
import { MapaRutas } from './mapa-rutas';

/** Ruta de prueba con una parada y la hora de salida indicada. */
function ruta(numero: number, salida: string | null): Ruta {
  return {
    numero,
    dia: 1,
    vehiculo: numero,
    salida,
    distancia_km: 12.5,
    carga: 500,
    paradas: [{ amie: `10H0000${numero}`, nombre: `UE ${numero}`, latitud: 0.3, longitud: -78.1, fin_servicio: '07:50', kits: 500 }],
  };
}

/** Renderiza el mapa con las rutas indicadas y entrega el texto del tooltip de cada línea de ruta. */
async function tooltipsDeRutas(rutas: Ruta[]): Promise<string[]> {
  const textos: string[] = [];
  const original = L.Polyline.prototype.bindTooltip;
  vi.spyOn(L.Polyline.prototype, 'bindTooltip').mockImplementation(function (this: L.Polyline, contenido, opciones) {
    if (contenido instanceof HTMLElement) textos.push(contenido.textContent ?? '');
    return original.call(this, contenido, opciones);
  });
  const fixture = TestBed.createComponent(MapaRutas);
  fixture.componentRef.setInput('rutas', rutas);
  await fixture.whenStable();
  return textos;
}

describe('MapaRutas', () => {
  afterEach(() => vi.restoreAllMocks());

  it('el tooltip de cada ruta dice cuándo sale y lo omite en las rutas anteriores al horario', async () => {
    expect(await tooltipsDeRutas([ruta(1, '07:05'), ruta(2, null)])).toEqual([
      'Ruta 1 · Día 1 · Vehículo 1\nSale 07:05',
      'Ruta 2 · Día 1 · Vehículo 2',
    ]);
  });
});
