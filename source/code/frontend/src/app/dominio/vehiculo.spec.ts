import {
  Vehiculo,
  capacidadDiaria,
  descripcionVehiculo,
  diasMinimos,
  normalizarVehiculo,
  resumenFlota,
  vehiculoDeRuta,
} from './vehiculo';

/** Vehículo de prueba con la capacidad y la disponibilidad indicadas. */
function vehiculo(id: number, capacidad_kits: number, disponible = true): Vehiculo {
  return { id, nombre: `Vehículo ${id}`, tipo: 'Camión', placa: `IBA-12${id}0`, conductor: 'Luis Andrade', capacidad_kits, disponible };
}

describe('capacidad de la flota', () => {
  it('suma solo las cargas máximas de los vehículos disponibles', () => {
    expect(capacidadDiaria([vehiculo(1, 15000), vehiculo(2, 9000, false), vehiculo(3, 6500)])).toBe(21500);
  });

  it('sin vehículos disponibles la capacidad es 0', () => {
    expect(capacidadDiaria([vehiculo(1, 15000, false)])).toBe(0);
  });

  it('estima los días mínimos como ⌈demanda / capacidad diaria⌉', () => {
    expect(diasMinimos(99933, 30500)).toBe(4);
    expect(diasMinimos(99933, 9000)).toBe(12);
    expect(diasMinimos(30000, 15000)).toBe(2);
  });

  it('sin capacidad no estima días', () => {
    expect(diasMinimos(99933, 0)).toBeNull();
  });
});

describe('textos del vehículo', () => {
  it('resume la flota disponible con sus cargas en formato de Ecuador', () => {
    const flota = [vehiculo(1, 15000), vehiculo(2, 9000), vehiculo(3, 6500), vehiculo(4, 800, false)];
    expect(resumenFlota(flota)).toBe('3 vehículos · 15.000 + 9.000 + 6.500 kits');
  });

  it('resume un solo vehículo en singular', () => {
    expect(resumenFlota([vehiculo(1, 15000)])).toBe('1 vehículo · 15.000 kits');
  });

  it('describe el vehículo con tipo, placa y conductor', () => {
    expect(descripcionVehiculo({ tipo: 'Furgón', placa: 'IBA-5521', conductor: 'María Cuasquer' })).toBe(
      'Furgón · IBA-5521 · Conductor: María Cuasquer',
    );
  });

  it('nombra el vehículo de la flota de la ejecución que hace la ruta', () => {
    const flota = [
      { numero: 1, nombre: 'NHR', tipo: 'Camión' as const, placa: 'IBA-1234', conductor: 'Luis Andrade', capacidad_kits: 15000 },
      { numero: 2, nombre: 'Furgón', tipo: 'Furgón' as const, placa: 'IBA-5521', conductor: 'María Cuasquer', capacidad_kits: 9000 },
    ];
    expect(vehiculoDeRuta(2, flota)).toBe('Vehículo 2 · IBA-5521 · Conductor: María Cuasquer');
    expect(vehiculoDeRuta(3, flota)).toBeNull();
    expect(vehiculoDeRuta(1, [])).toBeNull();
  });

  it('envía la placa en mayúsculas y los textos sin espacios en los extremos', () => {
    const datos = { nombre: ' NHR ', tipo: 'Camión' as const, placa: ' iba-123 ', conductor: ' Luis ', capacidad_kits: 500, disponible: true };
    expect(normalizarVehiculo(datos)).toEqual({ ...datos, nombre: 'NHR', placa: 'IBA-123', conductor: 'Luis' });
  });
});
