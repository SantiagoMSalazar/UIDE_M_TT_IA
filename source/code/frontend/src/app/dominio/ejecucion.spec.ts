import { Ruta, textoRuta } from './ejecucion';

const ruta: Ruta = { numero: 3, dia: 2, vehiculo: 1, salida: '07:12', distancia_km: 40.2, carga: 500, paradas: [] };

describe('textoRuta', () => {
  it('nombra la ruta con su día, su vehículo y su hora de salida', () => {
    expect(textoRuta(ruta)).toBe('Ruta 3 · Día 2 · Vehículo 1\nSale 07:12');
  });

  it('omite la salida en las rutas anteriores al horario', () => {
    expect(textoRuta({ ...ruta, salida: null })).toBe('Ruta 3 · Día 2 · Vehículo 1');
  });
});
