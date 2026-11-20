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
  provincia: string;
  estado_oficial: EstadoVia;
  estado_forzado: EstadoVia | null;
  estado_efectivo: EstadoVia;
  observaciones: string;
  consultado_en: string;
  geometria: [number, number][];
}

export type ClaseEstadoVia = 'habilitada' | 'parcial' | 'cerrada';

export interface ProvinciaVias {
  provincia: string;
  corredores: Corredor[];
  conteo: Record<ClaseEstadoVia, number>;
}

const PROVINCIA_PROPIA = 'IMBABURA';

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
export function claseEstadoVia(estado: EstadoVia): ClaseEstadoVia {
  if (estado === 'HABILITADA') return 'habilitada';
  return estado === 'CERRADA' ? 'cerrada' : 'parcial';
}

/** Agrupa los corredores por provincia, Imbabura primero y las vecinas en orden alfabético, con cuántos están habilitados, parciales y cerrados; los que no tienen estado no se cuentan. */
export function agruparPorProvincia(corredores: Corredor[]): ProvinciaVias[] {
  const grupos = new Map<string, ProvinciaVias>();
  for (const corredor of corredores) {
    const grupo = grupos.get(corredor.provincia) ?? {
      provincia: corredor.provincia,
      corredores: [],
      conteo: { habilitada: 0, parcial: 0, cerrada: 0 },
    };
    grupo.corredores.push(corredor);
    if (corredor.estado_efectivo) grupo.conteo[claseEstadoVia(corredor.estado_efectivo)]++;
    grupos.set(corredor.provincia, grupo);
  }
  return [...grupos.values()].sort(
    (a, b) =>
      Number(b.provincia === PROVINCIA_PROPIA) - Number(a.provincia === PROVINCIA_PROPIA) ||
      a.provincia.localeCompare(b.provincia),
  );
}

/** Fecha y hora local de Ecuador de una marca de tiempo ISO. */
export function formatearFecha(iso: string): string {
  return new Date(iso).toLocaleString('es-EC', { dateStyle: 'short', timeStyle: 'short' });
}
