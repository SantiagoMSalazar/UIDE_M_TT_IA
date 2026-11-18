import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';
import { RepositorioVias } from '../aplicacion/repositorio-vias';
import { Corredor, EstadoVia, EstadoVias } from '../dominio/via';
import { traducirErrores } from './repositorio-ejecuciones-http';

const URL = '/api/ruteo/vias/';

@Injectable()
export class RepositorioViasHttp extends RepositorioVias {
  private readonly http = inject(HttpClient);

  /** Consulta GET /api/ruteo/vias/. */
  consultar(): Observable<EstadoVias> {
    return traducirErrores(this.http.get<EstadoVias>(URL));
  }

  /** Fuerza el estado con PUT /api/ruteo/vias/<id>/forzado/. */
  forzar(id: string, estado: EstadoVia): Observable<Corredor> {
    return traducirErrores(this.http.put<Corredor>(`${URL}${id}/forzado/`, { estado }));
  }

  /** Quita el estado forzado con DELETE /api/ruteo/vias/<id>/forzado/. */
  quitarForzado(id: string): Observable<Corredor> {
    return traducirErrores(this.http.delete<Corredor>(`${URL}${id}/forzado/`));
  }
}
