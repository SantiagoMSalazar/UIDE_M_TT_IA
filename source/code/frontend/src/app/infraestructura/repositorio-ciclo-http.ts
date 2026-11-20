import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';
import { RepositorioCiclo } from '../aplicacion/repositorio-ciclo';
import { Ciclo, RespuestaEntrega } from '../dominio/ciclo';
import { traducirErrores } from './repositorio-bodegas-http';

const URL = '/api/ruteo/ciclo/';

@Injectable()
export class RepositorioCicloHttp extends RepositorioCiclo {
  private readonly http = inject(HttpClient);

  /** Consulta GET /api/ruteo/ciclo/. */
  obtener(): Observable<Ciclo> {
    return traducirErrores(this.http.get<Ciclo>(URL));
  }

  /** Inicia un nuevo ciclo con POST /api/ruteo/ciclo/. */
  iniciar(): Observable<Ciclo> {
    return traducirErrores(this.http.post<Ciclo>(URL, {}));
  }

  /** Registra los kits con PUT /api/ruteo/ejecuciones/<id>/rutas/<numero>/paradas/<orden>/entrega/. */
  registrarEntrega(ejecucion: number, numero: number, orden: number, kits: number | null): Observable<RespuestaEntrega> {
    const url = `/api/ruteo/ejecuciones/${ejecucion}/rutas/${numero}/paradas/${orden}/entrega/`;
    return traducirErrores(this.http.put<RespuestaEntrega>(url, { kits }));
  }
}
