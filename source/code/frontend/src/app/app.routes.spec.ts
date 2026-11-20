import { routes } from './app.routes';
import { conSesion, sinSesion, soloEspecialista, soloProveedor } from './presentacion/guardas-sesion';

/** Ruta declarada con el camino indicado. */
function ruta(camino: string) {
  return routes.find((candidata) => candidata.path === camino);
}

describe('routes', () => {
  it('carga cada página bajo demanda', () => {
    const paginas = routes.filter((candidata) => !candidata.redirectTo);
    expect(paginas.map((pagina) => pagina.path)).toEqual(['ingresar', 'salud', 'rutas', 'rutas/:id', 'bodegas', 'flota', 'comparacion']);
    paginas.forEach((pagina) => expect(pagina.loadComponent).toBeTypeOf('function'));
  });

  it('exige sesión en todas las páginas salvo /ingresar y /salud', () => {
    expect(ruta('rutas')?.canActivate).toEqual([conSesion]);
    expect(ruta('rutas/:id')?.canActivate).toEqual([conSesion]);
    expect(ruta('bodegas')?.canActivate).toEqual([conSesion, soloProveedor]);
    expect(ruta('flota')?.canActivate).toEqual([conSesion, soloProveedor]);
    expect(ruta('comparacion')?.canActivate).toEqual([conSesion, soloEspecialista]);
    expect(ruta('salud')?.canActivate).toBeUndefined();
    expect(ruta('ingresar')?.canActivate).toEqual([sinSesion]);
  });

  it('lleva la raíz y las direcciones desconocidas a /rutas', () => {
    expect(ruta('')?.redirectTo).toBe('rutas');
    expect(ruta('**')?.redirectTo).toBe('rutas');
  });
});
