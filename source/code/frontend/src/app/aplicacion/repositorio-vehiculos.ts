import { Observable } from 'rxjs';
import { DatosVehiculo, Demanda, Vehiculo } from '../dominio/vehiculo';

export abstract class RepositorioVehiculos {
  /** Lista los vehículos del proveedor de la sesión, ordenados por id. */
  abstract listar(): Observable<Vehiculo[]>;

  /** Registra un vehículo nuevo. */
  abstract crear(datos: DatosVehiculo): Observable<Vehiculo>;

  /** Cambia los datos o la disponibilidad de un vehículo. */
  abstract actualizar(id: number, datos: DatosVehiculo): Observable<Vehiculo>;

  /** Elimina un vehículo. */
  abstract eliminar(id: number): Observable<void>;

  /** Consulta la demanda total del ciclo: instituciones PAE y kits pedidos. */
  abstract demanda(): Observable<Demanda>;
}
