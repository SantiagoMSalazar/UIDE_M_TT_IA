import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { Observable, firstValueFrom } from 'rxjs';
import { Configuracion } from '../dominio/configuracion';
import { RepositorioConfiguracionHttp } from './repositorio-configuracion-http';

const URL = '/api/ruteo/configuracion/';

const configuracion: Configuracion = {
  dias_habiles: 15,
  hora_inicio_visita: '07:30',
  hora_fin_visita: '16:00',
  velocidad_segura_kmh: 60,
  margen_contratiempos_pct: 15,
  aco: { hormigas: 20, iteraciones: 150, alfa: 1, beta: 4, rho: 0.05, p_mejor: 0.05, semilla: 0 },
  comparacion: null,
};

describe('RepositorioConfiguracionHttp', () => {
  let repositorio: RepositorioConfiguracionHttp;
  let http: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({
      providers: [provideHttpClient(), provideHttpClientTesting(), RepositorioConfiguracionHttp],
    });
    repositorio = TestBed.inject(RepositorioConfiguracionHttp);
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => http.verify());

  /** Responde la petición pendiente con un error HTTP y devuelve el error que propaga el adaptador. */
  async function errorDe<T>(peticion: Observable<T>, cuerpo: string | object, status: number) {
    const respuesta = firstValueFrom(peticion);
    http.expectOne(URL).flush(cuerpo, { status, statusText: 'Error' });
    return respuesta.catch((error) => error);
  }

  it('consulta la configuración vigente con GET', async () => {
    const respuesta = firstValueFrom(repositorio.obtener());
    const peticion = http.expectOne(URL);
    expect(peticion.request.method).toBe('GET');
    peticion.flush(configuracion);
    expect(await respuesta).toEqual(configuracion);
  });

  it('fija los días hábiles con PUT de solo dias_habiles', async () => {
    const respuesta = firstValueFrom(repositorio.actualizar({ dias_habiles: 20 }));
    const peticion = http.expectOne(URL);
    expect(peticion.request.method).toBe('PUT');
    expect(peticion.request.body).toEqual({ dias_habiles: 20 });
    peticion.flush({ ...configuracion, dias_habiles: 20 });
    expect(await respuesta).toEqual({ ...configuracion, dias_habiles: 20 });
  });

  it('fija el horario de visita junto a los días hábiles con PUT', async () => {
    const datos = { dias_habiles: 15, hora_inicio_visita: '08:00', hora_fin_visita: '15:30' };
    const respuesta = firstValueFrom(repositorio.actualizar(datos));
    const peticion = http.expectOne(URL);
    expect(peticion.request.method).toBe('PUT');
    expect(peticion.request.body).toEqual(datos);
    peticion.flush({ ...configuracion, ...datos });
    expect(await respuesta).toEqual({ ...configuracion, ...datos });
  });

  it('traduce los 400 del horario en el error de cada campo, tal como llegan', async () => {
    const formato = await errorDe(
      repositorio.actualizar({ hora_inicio_visita: '7:30' }),
      { hora_inicio_visita: ['Usa el formato HH:MM.'] },
      400,
    );
    expect(formato).toEqual({ mensaje: 'Revisa los campos marcados.', campos: { hora_inicio_visita: 'Usa el formato HH:MM.' } });
    const orden = await errorDe(
      repositorio.actualizar({ hora_inicio_visita: '16:00', hora_fin_visita: '07:30' }),
      { hora_fin_visita: ['El fin del horario debe ser posterior al inicio.'] },
      400,
    );
    expect(orden).toEqual({
      mensaje: 'Revisa los campos marcados.',
      campos: { hora_fin_visita: 'El fin del horario debe ser posterior al inicio.' },
    });
  });

  it('fija la velocidad segura y el margen con PUT', async () => {
    const datos = { velocidad_segura_kmh: 45, margen_contratiempos_pct: 20 };
    const respuesta = firstValueFrom(repositorio.actualizar(datos));
    const peticion = http.expectOne(URL);
    expect(peticion.request.method).toBe('PUT');
    expect(peticion.request.body).toEqual(datos);
    peticion.flush({ ...configuracion, ...datos });
    expect(await respuesta).toEqual({ ...configuracion, ...datos });
  });

  it('traduce los 400 de la velocidad segura y el margen en el error de cada campo, tal como llegan', async () => {
    const velocidad = 'La velocidad segura debe ser un entero entre 10 y 120 km/h.';
    const margen = 'El margen de contratiempos debe ser un entero entre 0 y 100 %.';
    const error = await errorDe(
      repositorio.actualizar({ velocidad_segura_kmh: 121, margen_contratiempos_pct: 101 }),
      { velocidad_segura_kmh: [velocidad], margen_contratiempos_pct: [margen] },
      400,
    );
    expect(error).toEqual({
      mensaje: 'Revisa los campos marcados.',
      campos: { velocidad_segura_kmh: velocidad, margen_contratiempos_pct: margen },
    });
  });

  it('traduce el 400 de días fuera de rango en el error del campo', async () => {
    const error = await errorDe(
      repositorio.actualizar({ dias_habiles: 61 }),
      { dias_habiles: ['Los días hábiles deben estar entre 1 y 60.'] },
      400,
    );
    expect(error).toEqual({
      mensaje: 'Revisa los campos marcados.',
      campos: { dias_habiles: 'Los días hábiles deben estar entre 1 y 60.' },
    });
  });

  it('muestra el detalle del 403 del proveedor', async () => {
    const error = await errorDe(
      repositorio.actualizar({ dias_habiles: 20 }),
      { detalle: 'Tu perfil no tiene acceso a esta sección.' },
      403,
    );
    expect(error).toEqual({ mensaje: 'Tu perfil no tiene acceso a esta sección.', campos: {} });
  });
});
