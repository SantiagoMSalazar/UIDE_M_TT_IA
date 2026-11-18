import { routes } from './app.routes';
import { conSesion, sinSesion } from './presentacion/guardas-sesion';

/** Ruta declarada con el camino indicado. */
function ruta(camino: string) {
  return routes.find((candidata) => candidata.path === camino);
}

describe('routes', () => {
  it('carga cada página bajo demanda', () => {
    const paginas = routes.filter((candidata) => !candidata.redirectTo);
    expect(paginas.map((pagina) => pagina.path)).toEqual(['ingresar', 'salud', 'rutas', 'rutas/:id']);
    paginas.forEach((pagina) => expect(pagina.loadComponent).toBeTypeOf('function'));
  });

  it('exige sesión en todas las páginas salvo /ingresar y /salud', () => {
    expect(ruta('rutas')?.canActivate).toEqual([conSesion]);
    expect(ruta('rutas/:id')?.canActivate).toEqual([conSesion]);
    expect(ruta('salud')?.canActivate).toBeUndefined();
    expect(ruta('ingresar')?.canActivate).toEqual([sinSesion]);
  });

  it('lleva la raíz y las direcciones desconocidas a /rutas', () => {
    expect(ruta('')?.redirectTo).toBe('rutas');
    expect(ruta('**')?.redirectTo).toBe('rutas');
  });
});
