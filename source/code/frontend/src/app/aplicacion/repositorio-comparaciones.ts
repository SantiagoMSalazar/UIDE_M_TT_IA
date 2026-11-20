import { Observable } from 'rxjs';
import { ClaveAlgoritmo, Comparacion, ResumenComparacion } from '../dominio/comparacion';
import { Configuracion } from '../dominio/configuracion';
import { GeometriaRuta } from '../dominio/ejecucion';

export abstract class RepositorioComparaciones {
  /** Lista las comparaciones guardadas, de la más nueva a la más vieja. */
  abstract listar(): Observable<ResumenComparacion[]>;

  /** Obtiene una comparación con sus algoritmos, corridas, rutas y estadística. */
  abstract obtener(id: number): Observable<Comparacion>;

  /** Obtiene la geometría por las calles de las rutas de la mejor corrida de un algoritmo. */
  abstract geometrias(id: number, algoritmo: ClaveAlgoritmo): Observable<GeometriaRuta[]>;

  /** Publica los parámetros de ACO de la comparación como configuración vigente y la entrega. */
  abstract publicar(id: number): Observable<Configuracion>;

  /** Dirección del CSV con las corridas de la comparación. */
  abstract urlCsv(id: number): string;
}
