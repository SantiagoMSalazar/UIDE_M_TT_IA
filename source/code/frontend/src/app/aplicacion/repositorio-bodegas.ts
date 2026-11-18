import { Observable } from 'rxjs';
import { Bodega, Coordenadas, DatosBodega, VerificacionBodega } from '../dominio/bodega';

export abstract class RepositorioBodegas {
  /** Lista las bodegas del proveedor de la sesión. */
  abstract listar(): Observable<Bodega[]>;

  /** Registra una bodega nueva. */
  abstract crear(datos: DatosBodega): Observable<Bodega>;

  /** Cambia el nombre, la ubicación o la hora de salida de una bodega. */
  abstract actualizar(id: number, datos: DatosBodega): Observable<Bodega>;

  /** Elimina una bodega. */
  abstract eliminar(id: number): Observable<void>;

  /** Marca una bodega como la principal del proveedor. */
  abstract marcarPrincipal(id: number): Observable<Bodega>;

  /** Comprueba si un punto está dentro de Imbabura y conectado a la red vial. */
  abstract verificar(coordenadas: Coordenadas): Observable<VerificacionBodega>;
}
