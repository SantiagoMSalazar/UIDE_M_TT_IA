import { BodegaEjecucion } from './bodega';
import type { VehiculoEjecucion } from './vehiculo';
import { ViaEjecucion } from './via';

export interface ParametrosEjecucion {
  dias_habiles: number;
  hormigas: number;
  iteraciones: number;
  semilla: number;
}

export interface SolicitudEjecucion {
  bodega?: number;
}

export interface Parada {
  amie: string;
  nombre: string;
  latitud: number;
  longitud: number;
  fin_servicio: string;
  kits: number | null;
  entregados?: number | null;
}

export interface Ruta {
  numero: number;
  dia: number;
  vehiculo: number;
  salida: string | null;
  distancia_km: number;
  carga: number | null;
  paradas: Parada[];
}

export interface Pendiente {
  amie: string;
  nombre: string;
  kits_pendientes: number;
}

export interface Pospuesta {
  amie: string;
  nombre: string;
  kits: number;
  corredores: { id: string; descripcion: string }[];
}

export interface Ejecucion {
  id: number;
  factible: boolean;
  incumplimientos: string[];
  distancia_total_km: number;
  duracion_s: number;
  parametros: ParametrosEjecucion & { vehiculos: number; capacidad_camion: number | null };
  rutas: Ruta[];
  version_velocidades: string;
  vias: ViaEjecucion[];
  bodega: BodegaEjecucion | null;
  pendientes: Pendiente[];
  pospuestas: Pospuesta[];
  flota: VehiculoEjecucion[];
  ciclo: number | null;
}

export interface GeometriaRuta {
  numero: number;
  coordenadas: [number, number][];
}

export interface ErrorRuteo {
  mensaje: string;
  campos: Partial<Record<keyof SolicitudEjecucion, string>>;
  escuelas_sin_acceso?: { amie: string; nombre: string }[];
  corredores_cerrados?: { id: string; descripcion: string }[];
}

const COLORES_VEHICULO = ['#1A73E8', '#E8710A', '#9334E6', '#188038', '#D93025', '#00838F'];

/** Color con el que se dibujan las rutas del vehículo indicado. */
export function colorVehiculo(vehiculo: number): string {
  return COLORES_VEHICULO[(vehiculo - 1) % COLORES_VEHICULO.length];
}

/** Nombre de la ruta con su día y su vehículo y, en otra línea, "Sale HH:MM"; sin hora de salida guardada, solo el nombre. */
export function textoRuta(ruta: Ruta): string {
  const nombre = `Ruta ${ruta.numero} · Día ${ruta.dia} · Vehículo ${ruta.vehiculo}`;
  return ruta.salida ? `${nombre}\nSale ${ruta.salida}` : nombre;
}

/** Días que tienen al menos una ruta, en orden. */
export function diasConRutas(rutas: Ruta[]): number[] {
  return [...new Set(rutas.map((ruta) => ruta.dia))].sort((a, b) => a - b);
}

/** Punto de la bodega en el mapa: la guardada en la ejecución o, en ejecuciones sin bodega, el inicio de la primera geometría. */
export function puntoBodega(bodega: BodegaEjecucion | null, geometrias: GeometriaRuta[]): [number, number] | undefined {
  return bodega ? [bodega.latitud, bodega.longitud] : geometrias[0]?.coordenadas[0];
}

/** Total de kits que quedaron pendientes de entregar. */
export function kitsPendientes(pendientes: Pendiente[]): number {
  return pendientes.reduce((total, pendiente) => total + pendiente.kits_pendientes, 0);
}

/** Total de kits de las escuelas pospuestas por vías cerradas. */
export function kitsPospuestos(pospuestas: Pospuesta[]): number {
  return pospuestas.reduce((total, pospuesta) => total + pospuesta.kits, 0);
}

/** Descripciones de los corredores cerrados que aíslan la escuela pospuesta, separadas por comas. */
export function corredoresPospuesta(pospuesta: Pospuesta): string {
  return pospuesta.corredores.map((corredor) => corredor.descripcion).join(', ');
}

/** Número con formato de Ecuador y como máximo un decimal. */
export function formatear(valor: number): string {
  return valor.toLocaleString('es-EC', { maximumFractionDigits: 1 });
}
