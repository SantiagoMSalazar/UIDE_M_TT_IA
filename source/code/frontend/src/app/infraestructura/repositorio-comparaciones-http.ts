import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';
import { RepositorioComparaciones } from '../aplicacion/repositorio-comparaciones';
import { ClaveAlgoritmo, Comparacion, ResumenComparacion } from '../dominio/comparacion';
import { Configuracion } from '../dominio/configuracion';
import { GeometriaRuta } from '../dominio/ejecucion';
import { traducirErrores } from './repositorio-bodegas-http';

const URL = '/api/ruteo/comparaciones/';

@Injectable()
export class RepositorioComparacionesHttp extends RepositorioComparaciones {
  private readonly http = inject(HttpClient);

  /** Consulta GET /api/ruteo/comparaciones/. */
  listar(): Observable<ResumenComparacion[]> {
    return traducirErrores(this.http.get<ResumenComparacion[]>(URL));
  }

  /** Consulta GET /api/ruteo/comparaciones/<id>/. */
  obtener(id: number): Observable<Comparacion> {
    return traducirErrores(this.http.get<Comparacion>(`${URL}${id}/`));
  }

  /** Consulta GET /api/ruteo/comparaciones/<id>/geometrias/?algoritmo=<clave>. */
  geometrias(id: number, algoritmo: ClaveAlgoritmo): Observable<GeometriaRuta[]> {
    return traducirErrores(this.http.get<GeometriaRuta[]>(`${URL}${id}/geometrias/`, { params: { algoritmo } }));
  }

  /** Publica los parámetros de ACO con POST /api/ruteo/comparaciones/<id>/publicar/. */
  publicar(id: number): Observable<Configuracion> {
    return traducirErrores(this.http.post<Configuracion>(`${URL}${id}/publicar/`, null));
  }

  /** Dirección de GET /api/ruteo/comparaciones/<id>/csv/. */
  urlCsv(id: number): string {
    return `${URL}${id}/csv/`;
  }
}
