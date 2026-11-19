import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable, map } from 'rxjs';
import { RepositorioVehiculos } from '../aplicacion/repositorio-vehiculos';
import { DatosVehiculo, Demanda, Vehiculo } from '../dominio/vehiculo';
import { traducirErrores } from './repositorio-bodegas-http';

const URL = '/api/ruteo/vehiculos/';

@Injectable()
export class RepositorioVehiculosHttp extends RepositorioVehiculos {
  private readonly http = inject(HttpClient);

  /** Consulta GET /api/ruteo/vehiculos/. */
  listar(): Observable<Vehiculo[]> {
    return traducirErrores(this.http.get<Vehiculo[]>(URL));
  }

  /** Registra el vehículo con POST /api/ruteo/vehiculos/. */
  crear(datos: DatosVehiculo): Observable<Vehiculo> {
    return traducirErrores(this.http.post<Vehiculo>(URL, datos));
  }

  /** Actualiza el vehículo con PUT /api/ruteo/vehiculos/<id>/. */
  actualizar(id: number, datos: DatosVehiculo): Observable<Vehiculo> {
    return traducirErrores(this.http.put<Vehiculo>(`${URL}${id}/`, datos));
  }

  /** Elimina el vehículo con DELETE /api/ruteo/vehiculos/<id>/. */
  eliminar(id: number): Observable<void> {
    return traducirErrores(this.http.delete<void>(`${URL}${id}/`).pipe(map(() => undefined)));
  }

  /** Consulta GET /api/ruteo/demanda/. */
  demanda(): Observable<Demanda> {
    return traducirErrores(this.http.get<Demanda>('/api/ruteo/demanda/'));
  }
}
