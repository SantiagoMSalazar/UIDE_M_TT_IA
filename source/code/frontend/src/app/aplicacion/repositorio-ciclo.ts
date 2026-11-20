import { Observable } from 'rxjs';
import { Ciclo, RespuestaEntrega } from '../dominio/ciclo';

export abstract class RepositorioCiclo {
  /** Consulta el ciclo de entregas vigente del proveedor con lo entregado y lo que falta por escuela. */
  abstract obtener(): Observable<Ciclo>;

  /** Inicia un nuevo ciclo del proveedor: la demanda vuelve a ser completa y las entregas anteriores quedan como historial. */
  abstract iniciar(): Observable<Ciclo>;

  /** Fija los kits entregados en la parada de ese orden de la ruta de la ejecución, reemplazando lo anterior. */
  abstract registrarEntrega(ejecucion: number, numero: number, orden: number, kits: number | null): Observable<RespuestaEntrega>;
}
