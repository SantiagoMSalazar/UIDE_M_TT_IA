import { TestBed } from '@angular/core/testing';
import { ActivatedRouteSnapshot, CanActivateFn, Router, RouterStateSnapshot, UrlTree, provideRouter } from '@angular/router';
import { Observable, firstValueFrom, of, throwError } from 'rxjs';
import { RepositorioSesion } from '../aplicacion/repositorio-sesion';
import { Usuario } from '../dominio/sesion';
import { conSesion, sinSesion } from './guardas-sesion';

const proveedor: Usuario = { identificador: '1790012345001', nombre: 'Alimentos Andinos', rol: 'proveedor' };
const especialista: Usuario = { identificador: 'ti@educacion.gob.ec', nombre: 'Ana Pérez', rol: 'especialista_ti' };

/** Ejecuta la guarda con un backend que responde la consulta de la sesión y devuelve su resultado en texto. */
async function evaluar(guarda: CanActivateFn, consulta: Observable<Usuario | null>): Promise<string | boolean> {
  TestBed.configureTestingModule({
    providers: [provideRouter([]), { provide: RepositorioSesion, useValue: { consultar: () => consulta } }],
  });
  const resultado = TestBed.runInInjectionContext(() =>
    guarda({} as ActivatedRouteSnapshot, {} as RouterStateSnapshot),
  ) as Observable<boolean | UrlTree>;
  const valor = await firstValueFrom(resultado);
  return valor instanceof UrlTree ? TestBed.inject(Router).serializeUrl(valor) : valor;
}

describe('conSesion', () => {
  it('lleva a /ingresar sin sesión', async () => {
    expect(await evaluar(conSesion, of(null))).toBe('/ingresar');
  });

  it('lleva a /ingresar si no se puede consultar la sesión', async () => {
    expect(await evaluar(conSesion, throwError(() => ({ mensaje: 'No se pudo conectar con el servidor.', campos: {} })))).toBe('/ingresar');
  });

  it('deja pasar con sesión', async () => {
    expect(await evaluar(conSesion, of(proveedor))).toBe(true);
  });
});

describe('sinSesion', () => {
  it('deja abrir /ingresar sin sesión', async () => {
    expect(await evaluar(sinSesion, of(null))).toBe(true);
  });

  it('deja abrir /ingresar si no se puede consultar la sesión', async () => {
    expect(await evaluar(sinSesion, throwError(() => ({ mensaje: 'No se pudo conectar con el servidor.', campos: {} })))).toBe(true);
  });

  it('lleva al proveedor con sesión a su página inicial', async () => {
    expect(await evaluar(sinSesion, of(proveedor))).toBe('/rutas');
  });

  it('lleva al especialista TI con sesión a su página inicial', async () => {
    expect(await evaluar(sinSesion, of(especialista))).toBe('/rutas');
  });
});
