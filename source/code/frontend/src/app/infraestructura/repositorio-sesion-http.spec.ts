import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { firstValueFrom } from 'rxjs';
import { Credenciales, Usuario } from '../dominio/sesion';
import { RepositorioSesionHttp } from './repositorio-sesion-http';

const URL = '/api/cuentas/sesion/';

const usuario: Usuario = { identificador: 'logistica@alimentosandinos.ec', nombre: 'Alimentos Andinos', rol: 'proveedor' };

const credenciales: Credenciales = { identificador: usuario.identificador, contrasena: 'secreta-123', recordar: true };

describe('RepositorioSesionHttp', () => {
  let repositorio: RepositorioSesionHttp;
  let http: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({
      providers: [provideHttpClient(), provideHttpClientTesting(), RepositorioSesionHttp],
    });
    repositorio = TestBed.inject(RepositorioSesionHttp);
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => http.verify());

  /** Responde el inicio de sesión con un error HTTP y devuelve el error que propaga el adaptador. */
  async function errorAlIngresar(cuerpo: string | object | null, status: number) {
    const respuesta = firstValueFrom(repositorio.ingresar(credenciales));
    http.expectOne(URL).flush(cuerpo, { status, statusText: 'Error' });
    return respuesta.catch((error) => error);
  }

  it('consulta la sesión con GET y entrega el usuario', async () => {
    const respuesta = firstValueFrom(repositorio.consultar());
    const peticion = http.expectOne(URL);
    expect(peticion.request.method).toBe('GET');
    peticion.flush(usuario);
    expect(await respuesta).toEqual(usuario);
  });

  it('entrega null cuando la consulta de la sesión responde 401', async () => {
    const respuesta = firstValueFrom(repositorio.consultar());
    http.expectOne(URL).flush({ detalle: 'Inicia sesión para continuar.' }, { status: 401, statusText: 'Unauthorized' });
    expect(await respuesta).toBeNull();
  });

  it('informa que no hay conexión cuando la consulta de la sesión falla por red', async () => {
    const respuesta = firstValueFrom(repositorio.consultar());
    http.expectOne(URL).error(new ProgressEvent('error'));
    expect(await respuesta.catch((error) => error)).toEqual({ mensaje: 'No se pudo conectar con el servidor.', campos: {} });
  });

  it('inicia sesión con POST de identificador, contrasena y recordar', async () => {
    const respuesta = firstValueFrom(repositorio.ingresar({ ...credenciales, recordar: false }));
    const peticion = http.expectOne(URL);
    expect(peticion.request.method).toBe('POST');
    expect(peticion.request.body).toEqual({
      identificador: 'logistica@alimentosandinos.ec',
      contrasena: 'secreta-123',
      recordar: false,
    });
    peticion.flush(usuario);
    expect(await respuesta).toEqual(usuario);
  });

  it('cierra la sesión con DELETE', async () => {
    const respuesta = firstValueFrom(repositorio.salir());
    const peticion = http.expectOne(URL);
    expect(peticion.request.method).toBe('DELETE');
    peticion.flush(null, { status: 204, statusText: 'No Content' });
    expect(await respuesta).toBeUndefined();
  });

  it('muestra el detalle del 400 de credenciales inválidas', async () => {
    const error = await errorAlIngresar({ detalle: 'Correo, RUC o contraseña incorrectos.' }, 400);
    expect(error).toEqual({ mensaje: 'Correo, RUC o contraseña incorrectos.', campos: {} });
  });

  it('traduce el 400 por campo en errores de cada campo', async () => {
    const error = await errorAlIngresar(
      { identificador: ['Este campo es requerido.'], contrasena: ['Este campo es requerido.'] },
      400,
    );
    expect(error).toEqual({
      mensaje: 'Revisa los campos marcados.',
      campos: { identificador: 'Este campo es requerido.', contrasena: 'Este campo es requerido.' },
    });
  });

  it('muestra el detalle del 401', async () => {
    const error = await errorAlIngresar({ detalle: 'Inicia sesión para continuar.' }, 401);
    expect(error).toEqual({ mensaje: 'Inicia sesión para continuar.', campos: {} });
  });

  it('pide esperar cuando el backend limita los intentos con 429', async () => {
    const error = await errorAlIngresar({ detail: 'Request was throttled. Expected available in 60 seconds.' }, 429);
    expect(error).toEqual({ mensaje: 'Demasiados intentos. Espera un minuto e inténtalo de nuevo.', campos: {} });
  });

  it('informa un error inesperado cuando la respuesta no trae detalle', async () => {
    const error = await errorAlIngresar('Error', 500);
    expect(error).toEqual({ mensaje: 'Error inesperado del servidor (500).', campos: {} });
  });

  it('informa que no hay conexión cuando el inicio de sesión falla por red', async () => {
    const respuesta = firstValueFrom(repositorio.ingresar(credenciales));
    http.expectOne(URL).error(new ProgressEvent('error'));
    expect(await respuesta.catch((error) => error)).toEqual({ mensaje: 'No se pudo conectar con el servidor.', campos: {} });
  });
});
