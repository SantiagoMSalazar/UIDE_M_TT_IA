import { inject } from '@angular/core';
import { CanActivateFn, Router } from '@angular/router';
import { catchError, map, of, switchMap } from 'rxjs';
import { ServicioInicio } from '../aplicacion/servicio-inicio';
import { ServicioSesion } from '../aplicacion/servicio-sesion';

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

/** Deja pasar solo al proveedor; otro perfil va a su página inicial y quien no tiene sesión a /ingresar. */
export const soloProveedor: CanActivateFn = () => {
  const router = inject(Router);
  const inicio = inject(ServicioInicio);
  const ingresar = router.parseUrl('/ingresar');
  return inject(ServicioSesion)
    .comprobar()
    .pipe(
      switchMap((usuario) => {
        if (!usuario) return of(ingresar);
        if (usuario.rol === 'proveedor') return of(true);
        return inicio.paginaInicial(usuario).pipe(map((pagina) => router.parseUrl(pagina)));
      }),
      catchError(() => of(ingresar)),
    );
};

/** Deja pasar solo al especialista TI; el proveedor va a /rutas y quien no tiene sesión a /ingresar. */
export const soloEspecialista: CanActivateFn = () => {
  const router = inject(Router);
  const ingresar = router.parseUrl('/ingresar');
  return inject(ServicioSesion)
    .comprobar()
    .pipe(
      map((usuario) => {
        if (!usuario) return ingresar;
        return usuario.rol === 'especialista_ti' ? true : router.parseUrl('/rutas');
      }),
      catchError(() => of(ingresar)),
    );
};

/** Deja abrir /ingresar sin sesión; con sesión lleva a la página inicial del usuario. */
export const sinSesion: CanActivateFn = () => {
  const router = inject(Router);
  const inicio = inject(ServicioInicio);
  return inject(ServicioSesion)
    .comprobar()
    .pipe(
      switchMap((usuario) =>
        usuario ? inicio.paginaInicial(usuario).pipe(map((pagina) => router.parseUrl(pagina))) : of(true),
      ),
      catchError(() => of(true)),
    );
};
