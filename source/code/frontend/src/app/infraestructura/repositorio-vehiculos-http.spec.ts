import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { Observable, firstValueFrom } from 'rxjs';
import { DatosVehiculo, Vehiculo } from '../dominio/vehiculo';
import { RepositorioVehiculosHttp } from './repositorio-vehiculos-http';

const URL = '/api/ruteo/vehiculos/';

const datos: DatosVehiculo = {
  nombre: 'NHR blanco',
  tipo: 'Camión',
  placa: 'IBA-1234',
  conductor: 'Luis Andrade',
  capacidad_kits: 15000,
  disponible: true,
};

const vehiculo: Vehiculo = { id: 5, ...datos };

describe('RepositorioVehiculosHttp', () => {
  let repositorio: RepositorioVehiculosHttp;
  let http: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({
      providers: [provideHttpClient(), provideHttpClientTesting(), RepositorioVehiculosHttp],
    });
    repositorio = TestBed.inject(RepositorioVehiculosHttp);
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => http.verify());

  /** Responde la petición pendiente con un error HTTP y devuelve el error que propaga el adaptador. */
  async function errorDe<T>(peticion: Observable<T>, url: string, cuerpo: string | object, status: number) {
    const respuesta = firstValueFrom(peticion);
    http.expectOne(url).flush(cuerpo, { status, statusText: 'Error' });
    return respuesta.catch((error) => error);
  }

  it('lista los vehículos con GET', async () => {
    const respuesta = firstValueFrom(repositorio.listar());
    const peticion = http.expectOne(URL);
    expect(peticion.request.method).toBe('GET');
    peticion.flush([vehiculo]);
    expect(await respuesta).toEqual([vehiculo]);
  });

  it('crea un vehículo con POST de todos sus campos', async () => {
    const respuesta = firstValueFrom(repositorio.crear(datos));
    const peticion = http.expectOne(URL);
    expect(peticion.request.method).toBe('POST');
    expect(peticion.request.body).toEqual(datos);
    peticion.flush(vehiculo, { status: 201, statusText: 'Created' });
    expect(await respuesta).toEqual(vehiculo);
  });

  it('actualiza un vehículo con PUT', async () => {
    const cambio = { ...datos, disponible: false };
    const respuesta = firstValueFrom(repositorio.actualizar(5, cambio));
    const peticion = http.expectOne('/api/ruteo/vehiculos/5/');
    expect(peticion.request.method).toBe('PUT');
    expect(peticion.request.body).toEqual(cambio);
    peticion.flush({ ...vehiculo, disponible: false });
    expect(await respuesta).toEqual({ ...vehiculo, disponible: false });
  });

  it('elimina un vehículo con DELETE', async () => {
    const respuesta = firstValueFrom(repositorio.eliminar(5));
    const peticion = http.expectOne('/api/ruteo/vehiculos/5/');
    expect(peticion.request.method).toBe('DELETE');
    peticion.flush(null, { status: 204, statusText: 'No Content' });
    expect(await respuesta).toBeUndefined();
  });

  it('traduce el 400 por campo en errores de cada campo', async () => {
    const error = await errorDe(
      repositorio.crear(datos),
      URL,
      { placa: ['Ya tienes un vehículo con esa placa.'], capacidad_kits: ['La capacidad debe estar entre 500 y 50000 kits.'] },
      400,
    );
    expect(error).toEqual({
      mensaje: 'Revisa los campos marcados.',
      campos: { placa: 'Ya tienes un vehículo con esa placa.', capacidad_kits: 'La capacidad debe estar entre 500 y 50000 kits.' },
    });
  });

  it('muestra el detalle del 404 de un vehículo ajeno', async () => {
    const error = await errorDe(repositorio.eliminar(9), '/api/ruteo/vehiculos/9/', { detalle: 'No existe el vehículo 9.' }, 404);
    expect(error).toEqual({ mensaje: 'No existe el vehículo 9.', campos: {} });
  });

  it('consulta la demanda total del ciclo con GET /api/ruteo/demanda/', async () => {
    const respuesta = firstValueFrom(repositorio.demanda());
    const peticion = http.expectOne('/api/ruteo/demanda/');
    expect(peticion.request.method).toBe('GET');
    peticion.flush({ instituciones: 229, kits: 99933 });
    expect(await respuesta).toEqual({ instituciones: 229, kits: 99933 });
  });

  it('informa que no hay conexión cuando falla la red', async () => {
    const respuesta = firstValueFrom(repositorio.listar());
    http.expectOne(URL).error(new ProgressEvent('error'));
    expect(await respuesta.catch((error) => error)).toEqual({ mensaje: 'No se pudo conectar con el servidor.', campos: {} });
  });
});
