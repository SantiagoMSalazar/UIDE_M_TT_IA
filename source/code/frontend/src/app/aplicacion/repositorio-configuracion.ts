import { Observable } from 'rxjs';
import { Configuracion } from '../dominio/configuracion';

export abstract class RepositorioConfiguracion {
  /** Consulta la configuración vigente: días hábiles del ciclo, parámetros de ACO y comparación de origen. */
  abstract obtener(): Observable<Configuracion>;

  /** Fija los días hábiles del ciclo; solo lo puede hacer el especialista TI. */
  abstract fijarDiasHabiles(dias: number): Observable<Configuracion>;
}
