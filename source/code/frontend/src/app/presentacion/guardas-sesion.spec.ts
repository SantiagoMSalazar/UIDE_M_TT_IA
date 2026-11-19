import { TestBed } from '@angular/core/testing';
import { ActivatedRouteSnapshot, CanActivateFn, Router, RouterStateSnapshot, UrlTree, provideRouter } from '@angular/router';
import { Observable, firstValueFrom, of, throwError } from 'rxjs';
import { RepositorioBodegas } from '../aplicacion/repositorio-bodegas';
import { RepositorioSesion } from '../aplicacion/repositorio-sesion';
import { Bodega } from '../dominio/bodega';
import { Usuario } from '../dominio/sesion';
import { conSesion, sinSesion, soloEspecialista, soloProveedor } from './guardas-sesion';

const proveedor: Usuario = { identificador: '1790012345001', nombre: 'Alimentos Andinos', rol: 'proveedor' };
const especialista: Usuario = { identificador: 'ti@educacion.gob.ec', nombre: 'Ana Pérez', rol: 'especialista_ti' };

const bodega: Bodega = { id: 1, nombre: 'Bodega Central', latitud: 0.35, longitud: -78.12, hora_salida: '07:00', principal: true };

/** Ejecuta la guarda con un backend que responde la sesión y las bodegas indicadas, y devuelve su resultado en texto. */
async function evaluar(
  guarda: CanActivateFn,
  consulta: Observable<Usuario | null>,
  bodegas: Bodega[] = [bodega],
): Promise<string | boolean> {
  TestBed.configureTestingModule({
    providers: [
      provideRouter([]),
      { provide: RepositorioSesion, useValue: { consultar: () => consulta } },
      { provide: RepositorioBodegas, useValue: { listar: () => of(bodegas) } },
    ],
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

  it('lleva al proveedor sin bodegas a /bodegas', async () => {
    expect(await evaluar(sinSesion, of(proveedor), [])).toBe('/bodegas');
  });
});

describe('soloProveedor', () => {
  it('deja pasar al proveedor', async () => {
    expect(await evaluar(soloProveedor, of(proveedor))).toBe(true);
  });

  it('lleva al especialista TI a su página inicial', async () => {
    expect(await evaluar(soloProveedor, of(especialista))).toBe('/rutas');
  });

  it('lleva a /ingresar sin sesión', async () => {
    expect(await evaluar(soloProveedor, of(null))).toBe('/ingresar');
  });
});

describe('soloEspecialista', () => {
  it('deja pasar al especialista TI', async () => {
    expect(await evaluar(soloEspecialista, of(especialista))).toBe(true);
  });

  it('lleva al proveedor a /rutas aunque no tenga bodegas', async () => {
    expect(await evaluar(soloEspecialista, of(proveedor))).toBe('/rutas');
    TestBed.resetTestingModule();
    expect(await evaluar(soloEspecialista, of(proveedor), [])).toBe('/rutas');
  });

  it('lleva a /ingresar sin sesión o si no se puede consultar', async () => {
    expect(await evaluar(soloEspecialista, of(null))).toBe('/ingresar');
    TestBed.resetTestingModule();
    expect(await evaluar(soloEspecialista, throwError(() => ({ mensaje: 'x', campos: {} })))).toBe('/ingresar');
  });
});
