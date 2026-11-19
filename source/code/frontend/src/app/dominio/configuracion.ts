export interface ParametrosAco {
  hormigas: number;
  iteraciones: number;
  alfa: number;
  beta: number;
  rho: number;
  p_mejor: number;
  semilla: number;
}

export interface Configuracion {
  dias_habiles: number;
  aco: ParametrosAco;
  comparacion: number | null;
}

export interface ErrorConfiguracion {
  mensaje: string;
  campos: Partial<Record<'dias_habiles', string>>;
}

/** Días hábiles del ciclo en texto, por ejemplo "15 días hábiles" o "1 día hábil". */
export function textoDiasHabiles(dias: number): string {
  return dias === 1 ? '1 día hábil' : `${dias} días hábiles`;
}
