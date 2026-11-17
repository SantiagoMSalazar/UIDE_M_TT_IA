export type EstadoComponente = 'disponible' | 'no_disponible';

export interface ComponenteSalud {
  nombre: string;
  estado: EstadoComponente;
  detalle: string;
}

export interface ReporteSalud {
  estado: EstadoComponente;
  componentes: ComponenteSalud[];
}
