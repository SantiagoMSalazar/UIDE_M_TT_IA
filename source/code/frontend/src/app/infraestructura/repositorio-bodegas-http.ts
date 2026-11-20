import { HttpClient, HttpErrorResponse } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable, catchError, map, throwError } from 'rxjs';
import { RepositorioBodegas } from '../aplicacion/repositorio-bodegas';
import { Bodega, Coordenadas, DatosBodega, ErrorBodega, VerificacionBodega } from '../dominio/bodega';

const URL = '/api/ruteo/bodegas/';

/** Traduce un error HTTP de las bodegas en un mensaje en español y los errores de cada campo. */
function traducir(error: HttpErrorResponse): ErrorBodega {
  const cuerpo = error.error;
  const detalle: unknown = cuerpo?.detalle;
  if (error.status === 0) return { mensaje: 'No se pudo conectar con el servidor.', campos: {} };
  if (typeof detalle === 'string' && detalle) return { mensaje: detalle, campos: {} };
  if (error.status === 400 && cuerpo && typeof cuerpo === 'object') {
    const campos = Object.fromEntries(
      Object.entries(cuerpo).map(([campo, mensajes]) => [campo, ([] as string[]).concat(mensajes as string).join(' ')]),
    );
    return { mensaje: 'Revisa los campos marcados.', campos };
  }
  return { mensaje: `Error inesperado del servidor (${error.status}).`, campos: {} };
}

/** Convierte los errores HTTP de una petición en un mensaje y los errores de cada campo; lo usan también los vehículos y la configuración. */
export function traducirErrores<T>(peticion: Observable<T>): Observable<T> {
  return peticion.pipe(catchError((error: HttpErrorResponse) => throwError(() => traducir(error))));
}

@Injectable()
export class RepositorioBodegasHttp extends RepositorioBodegas {
  private readonly http = inject(HttpClient);

  /** Consulta GET /api/ruteo/bodegas/. */
  listar(): Observable<Bodega[]> {
    return traducirErrores(this.http.get<Bodega[]>(URL));
  }

  /** Registra la bodega con POST /api/ruteo/bodegas/. */
  crear(datos: DatosBodega): Observable<Bodega> {
    return traducirErrores(this.http.post<Bodega>(URL, datos));
  }

  /** Actualiza la bodega con PUT /api/ruteo/bodegas/<id>/. */
  actualizar(id: number, datos: DatosBodega): Observable<Bodega> {
    return traducirErrores(this.http.put<Bodega>(`${URL}${id}/`, datos));
  }

  /** Elimina la bodega con DELETE /api/ruteo/bodegas/<id>/. */
  eliminar(id: number): Observable<void> {
    return traducirErrores(this.http.delete<void>(`${URL}${id}/`).pipe(map(() => undefined)));
  }

  /** Marca la bodega como principal con POST /api/ruteo/bodegas/<id>/principal/. */
  marcarPrincipal(id: number): Observable<Bodega> {
    return traducirErrores(this.http.post<Bodega>(`${URL}${id}/principal/`, null));
  }

  /** Consulta GET /api/ruteo/bodegas/verificacion/ con la latitud y la longitud del punto. */
  verificar({ latitud, longitud }: Coordenadas): Observable<VerificacionBodega> {
    return traducirErrores(this.http.get<VerificacionBodega>(`${URL}verificacion/`, { params: { latitud, longitud } }));
  }
}
