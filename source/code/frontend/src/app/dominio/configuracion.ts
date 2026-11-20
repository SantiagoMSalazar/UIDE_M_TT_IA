export interface ParametrosAco {
  hormigas: number;
  iteraciones: number;
  alfa: number;
  beta: number;
  rho: number;
  p_mejor: number;
  semilla: number;
}

export interface DatosConfiguracion {
  dias_habiles: number;
  hora_inicio_visita: string;
  hora_fin_visita: string;
  velocidad_segura_kmh: number | null;
  margen_contratiempos_pct: number | null;
}

export interface Configuracion extends DatosConfiguracion {
  velocidad_segura_kmh: number;
  margen_contratiempos_pct: number;
  aco: ParametrosAco;
  comparacion: number | null;
}

export interface ErrorConfiguracion {
  mensaje: string;
  campos: Partial<Record<keyof DatosConfiguracion, string>>;
}

/** Días hábiles del ciclo en texto, por ejemplo "15 días hábiles" o "1 día hábil". */
export function textoDiasHabiles(dias: number): string {
  return dias === 1 ? '1 día hábil' : `${dias} días hábiles`;
}
