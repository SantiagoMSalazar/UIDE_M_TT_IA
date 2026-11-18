import { inject } from '@angular/core';
import { CanActivateFn, Router } from '@angular/router';
import { catchError, map, of } from 'rxjs';
import { ServicioSesion } from '../aplicacion/servicio-sesion';
import { paginaInicial } from '../dominio/sesion';

/** Deja pasar solo con sesión; sin ella, o si no se puede consultar, lleva a /ingresar. */
export const conSesion: CanActivateFn = () => {
  const router = inject(Router);
  const ingresar = router.parseUrl('/ingresar');
  return inject(ServicioSesion)
    .comprobar()
    .pipe(
      map((usuario) => (usuario ? true : ingresar)),
      catchError(() => of(ingresar)),
    );
};

/** Deja abrir /ingresar sin sesión; con sesión lleva a la página inicial del usuario. */
export const sinSesion: CanActivateFn = () => {
  const router = inject(Router);
  return inject(ServicioSesion)
    .comprobar()
    .pipe(
      map((usuario) => (usuario ? router.parseUrl(paginaInicial(usuario)) : true)),
      catchError(() => of(true)),
    );
};
