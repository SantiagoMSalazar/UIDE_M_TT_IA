import { HttpClient, HttpErrorResponse } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable, catchError, throwError } from 'rxjs';
import { RepositorioEjecuciones } from '../aplicacion/repositorio-ejecuciones';
import { ErrorRuteo, Ejecucion, GeometriaRuta, ParametrosEjecucion } from '../dominio/ejecucion';

const URL = '/api/ruteo/ejecuciones/';

/** Traduce un error HTTP del backend en un mensaje en español y los errores de cada campo. */
function traducir(error: HttpErrorResponse): ErrorRuteo {
  const cuerpo = error.error;
  if (error.status === 0) return { mensaje: 'No se pudo conectar con el servidor.', campos: {} };
  if (error.status === 400 && cuerpo && typeof cuerpo === 'object') {
    const campos = Object.fromEntries(
      Object.entries(cuerpo).map(([campo, mensajes]) => [campo, ([] as string[]).concat(mensajes as string).join(' ')]),
    );
    return { mensaje: 'Revise los parámetros marcados.', campos };
  }
  const detalle: unknown = cuerpo?.detalle;
  return typeof detalle === 'string' && detalle
    ? { mensaje: detalle[0].toUpperCase() + detalle.slice(1), campos: {} }
    : { mensaje: `Error inesperado del servidor (${error.status}).`, campos: {} };
}

@Injectable()
export class RepositorioEjecucionesHttp extends RepositorioEjecuciones {
  private readonly http = inject(HttpClient);

  /** Ejecuta ACO con POST /api/ruteo/ejecuciones/. */
  ejecutar(parametros: ParametrosEjecucion): Observable<Ejecucion> {
    return this.traducirErrores(this.http.post<Ejecucion>(URL, parametros));
  }

  /** Consulta GET /api/ruteo/ejecuciones/<id>/. */
  obtener(id: number): Observable<Ejecucion> {
    return this.traducirErrores(this.http.get<Ejecucion>(`${URL}${id}/`));
  }

  /** Consulta GET /api/ruteo/ejecuciones/<id>/geometrias/. */
  geometrias(id: number): Observable<GeometriaRuta[]> {
    return this.traducirErrores(this.http.get<GeometriaRuta[]>(`${URL}${id}/geometrias/`));
  }

  /** Convierte los errores HTTP de la petición en errores de ruteo. */
  private traducirErrores<T>(peticion: Observable<T>): Observable<T> {
    return peticion.pipe(catchError((error: HttpErrorResponse) => throwError(() => traducir(error))));
  }
}
