import { HttpClient, HttpErrorResponse } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable, catchError, throwError } from 'rxjs';
import { RepositorioEjecuciones } from '../aplicacion/repositorio-ejecuciones';
import { ErrorRuteo, Ejecucion, GeometriaRuta, SolicitudEjecucion } from '../dominio/ejecucion';

const URL = '/api/ruteo/ejecuciones/';

/** Traduce un error HTTP del backend en un mensaje en español, los errores de cada campo y las listas del 409. */
function traducir(error: HttpErrorResponse): ErrorRuteo {
  const cuerpo = error.error;
  const detalle: unknown = cuerpo?.detalle;
  if (error.status === 0) return { mensaje: 'No se pudo conectar con el servidor.', campos: {} };
  if (typeof detalle === 'string' && detalle) {
    const { escuelas_sin_acceso, corredores_cerrados } = cuerpo;
    return { mensaje: detalle[0].toUpperCase() + detalle.slice(1), campos: {}, escuelas_sin_acceso, corredores_cerrados };
  }
  if (error.status === 400 && cuerpo && typeof cuerpo === 'object') {
    const campos = Object.fromEntries(
      Object.entries(cuerpo).map(([campo, mensajes]) => [campo, ([] as string[]).concat(mensajes as string).join(' ')]),
    );
    return { mensaje: 'Revise los parámetros marcados.', campos };
  }
  return { mensaje: `Error inesperado del servidor (${error.status}).`, campos: {} };
}

/** Convierte los errores HTTP de una petición en errores de ruteo. */
export function traducirErrores<T>(peticion: Observable<T>): Observable<T> {
  return peticion.pipe(catchError((error: HttpErrorResponse) => throwError(() => traducir(error))));
}

@Injectable()
export class RepositorioEjecucionesHttp extends RepositorioEjecuciones {
  private readonly http = inject(HttpClient);

  /** Ejecuta ACO con POST /api/ruteo/ejecuciones/; sin bodega el backend usa la principal. */
  ejecutar(solicitud: SolicitudEjecucion): Observable<Ejecucion> {
    return traducirErrores(this.http.post<Ejecucion>(URL, solicitud));
  }

  /** Consulta GET /api/ruteo/ejecuciones/<id>/. */
  obtener(id: number): Observable<Ejecucion> {
    return traducirErrores(this.http.get<Ejecucion>(`${URL}${id}/`));
  }

  /** Consulta GET /api/ruteo/ejecuciones/<id>/geometrias/. */
  geometrias(id: number): Observable<GeometriaRuta[]> {
    return traducirErrores(this.http.get<GeometriaRuta[]>(`${URL}${id}/geometrias/`));
  }
}
