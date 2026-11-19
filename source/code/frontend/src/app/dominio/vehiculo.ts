import { formatear } from './ejecucion';

export type TipoVehiculo = 'Camión' | 'Furgón' | 'Camioneta';

export interface DatosVehiculo {
  nombre: string;
  tipo: TipoVehiculo;
  placa: string;
  conductor: string;
  capacidad_kits: number;
  disponible: boolean;
}

export interface Vehiculo extends DatosVehiculo {
  id: number;
}

export interface VehiculoEjecucion extends Omit<DatosVehiculo, 'disponible'> {
  numero: number;
}

export interface Demanda {
  instituciones: number;
  kits: number;
}

export interface ErrorVehiculo {
  mensaje: string;
  campos: Partial<Record<keyof DatosVehiculo, string>>;
}

export const TIPOS_VEHICULO: TipoVehiculo[] = ['Camión', 'Furgón', 'Camioneta'];

export const CAPACIDAD_MINIMA = 500;

export const CAPACIDAD_MAXIMA = 50000;

export const PATRON_PLACA = /^[A-Za-z]{3}-\d{3,4}$/;

export const MENSAJES_VEHICULO: Record<Exclude<keyof DatosVehiculo, 'disponible'>, string> = {
  nombre: 'El nombre debe tener entre 1 y 40 caracteres.',
  tipo: 'El tipo debe ser Camión, Furgón o Camioneta.',
  placa: 'La placa debe tener el formato ABC-1234 o ABC-123.',
  conductor: 'El conductor debe tener entre 1 y 80 caracteres.',
  capacidad_kits: 'La capacidad debe estar entre 500 y 50000 kits.',
};

export const MENSAJE_SIN_FLOTA = 'Registra al menos un vehículo disponible antes de ejecutar.';

export const VEHICULO_NUEVO: DatosVehiculo = {
  nombre: '',
  tipo: 'Camión',
  placa: '',
  conductor: '',
  capacidad_kits: 15000,
  disponible: true,
};

/** Vehículos marcados como disponibles, en el orden recibido. */
export function disponibles(vehiculos: Vehiculo[]): Vehiculo[] {
  return vehiculos.filter((vehiculo) => vehiculo.disponible);
}

/** Kits que la flota disponible puede llevar en un día: la suma de sus cargas máximas. */
export function capacidadDiaria(vehiculos: Vehiculo[]): number {
  return disponibles(vehiculos).reduce((total, vehiculo) => total + vehiculo.capacidad_kits, 0);
}

/** Días mínimos para entregar la demanda con la capacidad diaria, ⌈demanda / capacidad⌉; sin capacidad no hay estimación. */
export function diasMinimos(demanda: number, capacidad: number): number | null {
  return capacidad > 0 ? Math.ceil(demanda / capacidad) : null;
}

/** Resumen de la flota disponible, por ejemplo "3 vehículos · 15.000 + 9.000 + 6.500 kits". */
export function resumenFlota(vehiculos: Vehiculo[]): string {
  const flota = disponibles(vehiculos);
  const cantidad = `${flota.length} ${flota.length === 1 ? 'vehículo' : 'vehículos'}`;
  return `${cantidad} · ${flota.map((vehiculo) => formatear(vehiculo.capacidad_kits)).join(' + ')} kits`;
}

/** Línea de la tarjeta del vehículo: "tipo · placa · Conductor: nombre". */
export function descripcionVehiculo(vehiculo: Pick<DatosVehiculo, 'tipo' | 'placa' | 'conductor'>): string {
  return `${vehiculo.tipo} · ${vehiculo.placa} · Conductor: ${vehiculo.conductor}`;
}

/** Vehículo de la flota de la ejecución que hace la ruta, "Vehículo N · placa · Conductor: nombre"; null si la ejecución no tiene flota. */
export function vehiculoDeRuta(numero: number, flota: VehiculoEjecucion[]): string | null {
  const vehiculo = flota.find((candidato) => candidato.numero === numero);
  return vehiculo ? `Vehículo ${numero} · ${vehiculo.placa} · Conductor: ${vehiculo.conductor}` : null;
}

/** Datos editables del vehículo, sin su id. */
export function datosDeVehiculo({ id: _id, ...datos }: Vehiculo): DatosVehiculo {
  return datos;
}

/** Datos listos para enviar: textos sin espacios en los extremos y la placa en mayúsculas. */
export function normalizarVehiculo(datos: DatosVehiculo): DatosVehiculo {
  return {
    ...datos,
    nombre: datos.nombre.trim(),
    placa: datos.placa.trim().toUpperCase(),
    conductor: datos.conductor.trim(),
  };
}
