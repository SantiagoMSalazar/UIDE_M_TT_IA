export const ESTADOS_VIA = [
  'HABILITADA',
  'PARCIALMENTE HABILITADA',
  'HABILITADA CON RESTRICCIÓN VEHICULAR',
  'CERRADA',
] as const;

export type EstadoVia = (typeof ESTADOS_VIA)[number];

export interface Corredor {
  id: string;
  descripcion: string;
  estado_oficial: EstadoVia;
  estado_forzado: EstadoVia | null;
  estado_efectivo: EstadoVia;
  observaciones: string;
  consultado_en: string;
  geometria: [number, number][];
}

export interface EstadoVias {
  actualizado: boolean;
  aviso: string | null;
  antiguedad_s: number;
  corredores: Corredor[];
}

export interface ViaEjecucion {
  id: string;
  descripcion: string;
  estado: EstadoVia;
}

/** Clase visual del estado: habilitada, parcial (parcial o con restricción) o cerrada. */
export function claseEstadoVia(estado: EstadoVia): 'habilitada' | 'parcial' | 'cerrada' {
  if (estado === 'HABILITADA') return 'habilitada';
  return estado === 'CERRADA' ? 'cerrada' : 'parcial';
}

/** Fecha y hora local de Ecuador de una marca de tiempo ISO. */
export function formatearFecha(iso: string): string {
  return new Date(iso).toLocaleString('es-EC', { dateStyle: 'short', timeStyle: 'short' });
}
