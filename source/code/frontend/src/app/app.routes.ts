import { Routes } from '@angular/router';
import { conSesion, sinSesion, soloEspecialista, soloProveedor } from './presentacion/guardas-sesion';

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
  {
    path: 'bodegas',
    canActivate: [conSesion, soloProveedor],
    loadComponent: () => import('./presentacion/paginas/pagina-bodegas/pagina-bodegas').then((modulo) => modulo.PaginaBodegas),
  },
  {
    path: 'flota',
    canActivate: [conSesion, soloProveedor],
    loadComponent: () => import('./presentacion/paginas/pagina-flota/pagina-flota').then((modulo) => modulo.PaginaFlota),
  },
  {
    path: 'comparacion',
    canActivate: [conSesion, soloEspecialista],
    loadComponent: () =>
      import('./presentacion/paginas/pagina-comparacion/pagina-comparacion').then((modulo) => modulo.PaginaComparacion),
  },
  { path: '**', redirectTo: 'rutas' },
];
