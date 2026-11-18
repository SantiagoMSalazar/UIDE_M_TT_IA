import { Routes } from '@angular/router';
import { conSesion, sinSesion } from './presentacion/guardas-sesion';

/** Carga la página de rutas bajo demanda. */
const paginaRutas = () => import('./presentacion/paginas/pagina-rutas/pagina-rutas').then((modulo) => modulo.PaginaRutas);

export const routes: Routes = [
  { path: '', pathMatch: 'full', redirectTo: 'rutas' },
  {
    path: 'ingresar',
    canActivate: [sinSesion],
    loadComponent: () => import('./presentacion/paginas/pagina-ingreso/pagina-ingreso').then((modulo) => modulo.PaginaIngreso),
  },
  {
    path: 'salud',
    loadComponent: () => import('./presentacion/paginas/pagina-salud/pagina-salud').then((modulo) => modulo.PaginaSalud),
  },
  { path: 'rutas', canActivate: [conSesion], loadComponent: paginaRutas },
  { path: 'rutas/:id', canActivate: [conSesion], loadComponent: paginaRutas },
  { path: '**', redirectTo: 'rutas' },
];
