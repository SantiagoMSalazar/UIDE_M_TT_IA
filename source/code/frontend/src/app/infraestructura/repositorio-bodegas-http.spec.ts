import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { Observable, firstValueFrom } from 'rxjs';
import { Bodega, DatosBodega, VerificacionBodega } from '../dominio/bodega';
import { RepositorioBodegasHttp } from './repositorio-bodegas-http';

const URL = '/api/ruteo/bodegas/';

const bodega: Bodega = {
  id: 3,
  nombre: 'Bodega Central Ibarra',
  latitud: 0.3517,
  longitud: -78.1222,
  hora_salida: '07:00',
  principal: true,
};

const datos: DatosBodega = { nombre: 'Bodega Central Ibarra', latitud: 0.3517, longitud: -78.1222, hora_salida: '07:00' };

describe('RepositorioBodegasHttp', () => {
  let repositorio: RepositorioBodegasHttp;
  let http: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({
      providers: [provideHttpClient(), provideHttpClientTesting(), RepositorioBodegasHttp],
    });
    repositorio = TestBed.inject(RepositorioBodegasHttp);
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => http.verify());

  /** Responde la petición pendiente con un error HTTP y devuelve el error que propaga el adaptador. */
  async function errorDe<T>(peticion: Observable<T>, url: string, cuerpo: string | object, status: number) {
    const respuesta = firstValueFrom(peticion);
    http.expectOne(url).flush(cuerpo, { status, statusText: 'Error' });
    return respuesta.catch((error) => error);
  }

  it('lista las bodegas con GET', async () => {
    const respuesta = firstValueFrom(repositorio.listar());
    const peticion = http.expectOne(URL);
    expect(peticion.request.method).toBe('GET');
    peticion.flush([bodega]);
    expect(await respuesta).toEqual([bodega]);
  });

  it('crea una bodega con POST de nombre, latitud, longitud y hora_salida', async () => {
    const respuesta = firstValueFrom(repositorio.crear(datos));
    const peticion = http.expectOne(URL);
    expect(peticion.request.method).toBe('POST');
    expect(peticion.request.body).toEqual(datos);
    peticion.flush(bodega, { status: 201, statusText: 'Created' });
    expect(await respuesta).toEqual(bodega);
  });

  it('actualiza una bodega con PUT', async () => {
    const cambio = { ...datos, nombre: 'Bodega Norte', hora_salida: '06:30' };
    const respuesta = firstValueFrom(repositorio.actualizar(3, cambio));
    const peticion = http.expectOne('/api/ruteo/bodegas/3/');
    expect(peticion.request.method).toBe('PUT');
    expect(peticion.request.body).toEqual(cambio);
    peticion.flush({ ...bodega, ...cambio });
    expect(await respuesta).toEqual({ ...bodega, ...cambio });
  });

  it('elimina una bodega con DELETE', async () => {
    const respuesta = firstValueFrom(repositorio.eliminar(3));
    const peticion = http.expectOne('/api/ruteo/bodegas/3/');
    expect(peticion.request.method).toBe('DELETE');
    peticion.flush(null, { status: 204, statusText: 'No Content' });
    expect(await respuesta).toBeUndefined();
  });

  it('marca la bodega principal con POST', async () => {
    const respuesta = firstValueFrom(repositorio.marcarPrincipal(3));
    const peticion = http.expectOne('/api/ruteo/bodegas/3/principal/');
    expect(peticion.request.method).toBe('POST');
    peticion.flush(bodega);
    expect(await respuesta).toEqual(bodega);
  });

  it('verifica un punto con GET de latitud y longitud', async () => {
    const verificacion: VerificacionBodega = { dentro_imbabura: true, distancia_red_m: 12, conectada: true };
    const respuesta = firstValueFrom(repositorio.verificar({ latitud: 0.3517, longitud: -78.1222 }));
    const peticion = http.expectOne('/api/ruteo/bodegas/verificacion/?latitud=0.3517&longitud=-78.1222');
    expect(peticion.request.method).toBe('GET');
    peticion.flush(verificacion);
    expect(await respuesta).toEqual(verificacion);
  });

  it('muestra el detalle del 400 de ubicación', async () => {
    const error = await errorDe(repositorio.crear(datos), URL, { detalle: 'La bodega debe estar dentro de Imbabura.' }, 400);
    expect(error).toEqual({ mensaje: 'La bodega debe estar dentro de Imbabura.', campos: {} });
  });

  it('traduce el 400 por campo en errores de cada campo', async () => {
    const error = await errorDe(
      repositorio.crear(datos),
      URL,
      { nombre: ['Ya tienes una bodega con ese nombre.'], hora_salida: ['La hora debe ser anterior a las 16:00.'] },
      400,
    );
    expect(error).toEqual({
      mensaje: 'Revisa los campos marcados.',
      campos: { nombre: 'Ya tienes una bodega con ese nombre.', hora_salida: 'La hora debe ser anterior a las 16:00.' },
    });
  });

  it('muestra el detalle del 404 de una bodega ajena', async () => {
    const error = await errorDe(repositorio.eliminar(9), '/api/ruteo/bodegas/9/', { detalle: 'No existe la bodega 9.' }, 404);
    expect(error).toEqual({ mensaje: 'No existe la bodega 9.', campos: {} });
  });

  it('muestra el detalle del 403 de un perfil sin acceso', async () => {
    const error = await errorDe(repositorio.listar(), URL, { detalle: 'Tu perfil no tiene acceso a esta sección.' }, 403);
    expect(error).toEqual({ mensaje: 'Tu perfil no tiene acceso a esta sección.', campos: {} });
  });

  it('informa un error inesperado cuando la respuesta no trae detalle', async () => {
    const error = await errorDe(repositorio.marcarPrincipal(3), '/api/ruteo/bodegas/3/principal/', 'Error', 500);
    expect(error).toEqual({ mensaje: 'Error inesperado del servidor (500).', campos: {} });
  });

  it('informa que no hay conexión cuando falla la red', async () => {
    const respuesta = firstValueFrom(repositorio.listar());
    http.expectOne(URL).error(new ProgressEvent('error'));
    expect(await respuesta.catch((error) => error)).toEqual({ mensaje: 'No se pudo conectar con el servidor.', campos: {} });
  });
});
