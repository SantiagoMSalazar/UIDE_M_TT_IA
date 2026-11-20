import { Observable } from 'rxjs';
import { Configuracion, DatosConfiguracion } from '../dominio/configuracion';

export abstract class RepositorioConfiguracion {
  /** Consulta la configuración vigente: días hábiles del ciclo, horario de visita, parámetros de ACO y comparación de origen. */
  abstract obtener(): Observable<Configuracion>;

  /** Fija los días hábiles del ciclo y el horario de visita enviados; solo lo puede hacer el especialista TI. */
  abstract actualizar(datos: Partial<DatosConfiguracion>): Observable<Configuracion>;
}
