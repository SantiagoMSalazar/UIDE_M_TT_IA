import { Observable } from 'rxjs';
import { Corredor, EstadoVia, EstadoVias } from '../dominio/via';

export abstract class RepositorioVias {
  /** Consulta el estado de los corredores viales del ECU 911. */
  abstract consultar(): Observable<EstadoVias>;

  /** Fuerza el estado de un corredor para las próximas ejecuciones. */
  abstract forzar(id: string, estado: EstadoVia): Observable<Corredor>;

  /** Quita el estado forzado de un corredor y vuelve al oficial. */
  abstract quitarForzado(id: string): Observable<Corredor>;
}
