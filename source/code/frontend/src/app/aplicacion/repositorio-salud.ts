import { Observable } from 'rxjs';
import { ReporteSalud } from '../dominio/salud';

export abstract class RepositorioSalud {
  /** Obtiene el reporte de salud de la plataforma. */
  abstract consultar(): Observable<ReporteSalud>;
}
