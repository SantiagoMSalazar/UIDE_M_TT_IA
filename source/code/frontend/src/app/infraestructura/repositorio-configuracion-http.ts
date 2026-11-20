import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';
import { RepositorioConfiguracion } from '../aplicacion/repositorio-configuracion';
import { Configuracion } from '../dominio/configuracion';
import { traducirErrores } from './repositorio-bodegas-http';

const URL = '/api/ruteo/configuracion/';

@Injectable()
export class RepositorioConfiguracionHttp extends RepositorioConfiguracion {
  private readonly http = inject(HttpClient);

  /** Consulta GET /api/ruteo/configuracion/. */
  obtener(): Observable<Configuracion> {
    return traducirErrores(this.http.get<Configuracion>(URL));
  }

  /** Fija los días hábiles con PUT /api/ruteo/configuracion/. */
  fijarDiasHabiles(dias: number): Observable<Configuracion> {
    return traducirErrores(this.http.put<Configuracion>(URL, { dias_habiles: dias }));
  }
}
