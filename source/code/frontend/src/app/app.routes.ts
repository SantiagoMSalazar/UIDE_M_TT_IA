import { Routes } from '@angular/router';
import { PaginaRutas } from './presentacion/paginas/pagina-rutas/pagina-rutas';
import { PaginaSalud } from './presentacion/paginas/pagina-salud/pagina-salud';

export const routes: Routes = [
  { path: '', pathMatch: 'full', redirectTo: 'rutas' },
  { path: 'rutas', component: PaginaRutas },
  { path: 'rutas/:id', component: PaginaRutas },
  { path: 'salud', component: PaginaSalud },
];
