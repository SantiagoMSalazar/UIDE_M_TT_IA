import { HttpErrorResponse, HttpInterceptorFn } from '@angular/common/http';
import { inject } from '@angular/core';
import { Router } from '@angular/router';
import { catchError, throwError } from 'rxjs';
import { ServicioSesion } from '../aplicacion/servicio-sesion';

const URL_SESION = '/api/cuentas/sesion/';

/** Ante un 401 de la API (salvo de la propia sesión) olvida al usuario y lo lleva a /ingresar; el error sigue su curso. */
export const interceptorSesion: HttpInterceptorFn = (peticion, siguiente) => {
  const sesion = inject(ServicioSesion);
  const router = inject(Router);
  return siguiente(peticion).pipe(
    catchError((error: HttpErrorResponse) => {
      if (error.status === 401 && !peticion.url.startsWith(URL_SESION)) {
        sesion.olvidar();
        router.navigateByUrl('/ingresar');
      }
      return throwError(() => error);
    }),
  );
};
