import { HttpClient, HttpErrorResponse } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable, catchError, map, of, throwError } from 'rxjs';
import { RepositorioSesion } from '../aplicacion/repositorio-sesion';
import { Credenciales, ErrorSesion, Usuario } from '../dominio/sesion';

const URL = '/api/cuentas/sesion/';

/** Traduce un error HTTP de la sesión en un mensaje en español y los errores de cada campo. */
function traducir(error: HttpErrorResponse): ErrorSesion {
  const cuerpo = error.error;
  const detalle: unknown = cuerpo?.detalle;
  if (error.status === 0) return { mensaje: 'No se pudo conectar con el servidor.', campos: {} };
  if (typeof detalle === 'string' && detalle) return { mensaje: detalle, campos: {} };
  if (error.status === 429) return { mensaje: 'Demasiados intentos. Espera un minuto e inténtalo de nuevo.', campos: {} };
  if (error.status === 400 && cuerpo && typeof cuerpo === 'object') {
    const campos = Object.fromEntries(
      Object.entries(cuerpo).map(([campo, mensajes]) => [campo, ([] as string[]).concat(mensajes as string).join(' ')]),
    );
    return { mensaje: 'Revisa los campos marcados.', campos };
  }
  return { mensaje: `Error inesperado del servidor (${error.status}).`, campos: {} };
}

@Injectable()
export class RepositorioSesionHttp extends RepositorioSesion {
  private readonly http = inject(HttpClient);

  /** Consulta GET /api/cuentas/sesion/; el 401 significa que no hay sesión. */
  consultar(): Observable<Usuario | null> {
    return this.http.get<Usuario>(URL).pipe(
      catchError((error: HttpErrorResponse) => (error.status === 401 ? of(null) : throwError(() => traducir(error)))),
    );
  }

  /** Inicia sesión con POST /api/cuentas/sesion/. */
  ingresar(credenciales: Credenciales): Observable<Usuario> {
    return this.http
      .post<Usuario>(URL, credenciales)
      .pipe(catchError((error: HttpErrorResponse) => throwError(() => traducir(error))));
  }

  /** Cierra la sesión con DELETE /api/cuentas/sesion/. */
  salir(): Observable<void> {
    return this.http.delete<void>(URL).pipe(
      map(() => undefined),
      catchError((error: HttpErrorResponse) => throwError(() => traducir(error))),
    );
  }
}
