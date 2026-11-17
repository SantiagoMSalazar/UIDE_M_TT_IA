import { Observable } from 'rxjs';
import { Ejecucion, GeometriaRuta, ParametrosEjecucion } from '../dominio/ejecucion';

export abstract class RepositorioEjecuciones {
  /** Ejecuta ACO con los parámetros indicados y entrega la ejecución guardada. */
  abstract ejecutar(parametros: ParametrosEjecucion): Observable<Ejecucion>;

  /** Obtiene una ejecución guardada. */
  abstract obtener(id: number): Observable<Ejecucion>;

  /** Obtiene la geometría por las calles de cada ruta de una ejecución. */
  abstract geometrias(id: number): Observable<GeometriaRuta[]>;
}
