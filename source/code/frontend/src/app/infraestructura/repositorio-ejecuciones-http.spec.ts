import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { Observable, firstValueFrom } from 'rxjs';
import { Ejecucion, GeometriaRuta, PARAMETROS_POR_DEFECTO } from '../dominio/ejecucion';
import { RepositorioEjecucionesHttp } from './repositorio-ejecuciones-http';

const ejecucion: Ejecucion = {
  id: 7,
  factible: true,
  incumplimientos: [],
  distancia_total_km: 812.345,
  duracion_s: 29.5,
  parametros: { ...PARAMETROS_POR_DEFECTO, vehiculos: 1, capacidad_camion: null },
  rutas: [
    {
      numero: 1,
      dia: 1,
      vehiculo: 1,
      distancia_km: 40.2,
      carga: 640,
      paradas: [
        { amie: '10H00001', nombre: 'UE Uno', latitud: 0.35, longitud: -78.12, fin_servicio: '07:40', kits: 640 },
      ],
    },
  ],
  version_velocidades: '',
  vias: [],
  bodega: { id: 3, nombre: 'Bodega Central Ibarra', latitud: 0.3517, longitud: -78.1222, hora_salida: '07:00' },
  pendientes: [{ amie: '10H00002', nombre: 'UE Dos', kits_pendientes: 120 }],
  flota: [{ numero: 1, nombre: 'NHR blanco', tipo: 'Camión', placa: 'IBA-1234', conductor: 'Luis Andrade', capacidad_kits: 15000 }],
};

const geometrias: GeometriaRuta[] = [
  { numero: 1, coordenadas: [[0.3517, -78.1222], [0.35, -78.12], [0.3517, -78.1222]] },
];

describe('RepositorioEjecucionesHttp', () => {
  let repositorio: RepositorioEjecucionesHttp;
  let http: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({
      providers: [provideHttpClient(), provideHttpClientTesting(), RepositorioEjecucionesHttp],
    });
    repositorio = TestBed.inject(RepositorioEjecucionesHttp);
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => http.verify());

  /** Responde la petición pendiente con un error HTTP y devuelve el error que propaga el adaptador. */
  async function errorDe<T>(peticion: Observable<T>, url: string, cuerpo: string | object, status: number) {
    const respuesta = firstValueFrom(peticion);
    http.expectOne(url).flush(cuerpo, { status, statusText: 'Error' });
    return respuesta.catch((error) => error);
  }

  it('ejecuta con POST sin vehículos ni capacidad y entrega la ejecución creada con su flota', async () => {
    const respuesta = firstValueFrom(repositorio.ejecutar(PARAMETROS_POR_DEFECTO));
    const peticion = http.expectOne('/api/ruteo/ejecuciones/');
    expect(peticion.request.method).toBe('POST');
    expect(peticion.request.body).toEqual({ dias_habiles: 10, hormigas: 20, iteraciones: 150, semilla: 0 });
    expect(peticion.request.body).not.toHaveProperty('vehiculos');
    expect(peticion.request.body).not.toHaveProperty('capacidad_camion');
    expect(peticion.request.body).not.toHaveProperty('max_escuelas_por_ruta');
    peticion.flush(ejecucion, { status: 201, statusText: 'Created' });
    expect(await respuesta).toEqual(ejecucion);
  });

  it('ejecuta desde la bodega elegida enviando bodega', async () => {
    const respuesta = firstValueFrom(repositorio.ejecutar({ ...PARAMETROS_POR_DEFECTO, bodega: 3 }));
    const peticion = http.expectOne('/api/ruteo/ejecuciones/');
    expect(peticion.request.body).toEqual({ ...PARAMETROS_POR_DEFECTO, bodega: 3 });
    peticion.flush(ejecucion, { status: 201, statusText: 'Created' });
    expect((await respuesta).bodega?.nombre).toBe('Bodega Central Ibarra');
  });

  it('muestra el 409 del proveedor sin bodegas', async () => {
    const error = await errorDe(
      repositorio.ejecutar(PARAMETROS_POR_DEFECTO),
      '/api/ruteo/ejecuciones/',
      { detalle: 'Registra tu bodega antes de ejecutar.' },
      409,
    );
    expect(error).toEqual({ mensaje: 'Registra tu bodega antes de ejecutar.', campos: {} });
  });

  it('muestra el 409 del proveedor sin vehículos disponibles', async () => {
    const error = await errorDe(
      repositorio.ejecutar(PARAMETROS_POR_DEFECTO),
      '/api/ruteo/ejecuciones/',
      { detalle: 'Registra al menos un vehículo disponible antes de ejecutar.' },
      409,
    );
    expect(error).toEqual({ mensaje: 'Registra al menos un vehículo disponible antes de ejecutar.', campos: {} });
  });

  it('obtiene una ejecución guardada con GET', async () => {
    const respuesta = firstValueFrom(repositorio.obtener(7));
    const peticion = http.expectOne('/api/ruteo/ejecuciones/7/');
    expect(peticion.request.method).toBe('GET');
    peticion.flush(ejecucion);
    expect(await respuesta).toEqual(ejecucion);
  });

  it('obtiene las geometrías de las rutas con GET', async () => {
    const respuesta = firstValueFrom(repositorio.geometrias(7));
    const peticion = http.expectOne('/api/ruteo/ejecuciones/7/geometrias/');
    expect(peticion.request.method).toBe('GET');
    peticion.flush(geometrias);
    expect(await respuesta).toEqual(geometrias);
  });

  it('traduce el 400 en errores por campo', async () => {
    const error = await errorDe(
      repositorio.ejecutar({ ...PARAMETROS_POR_DEFECTO, hormigas: 101 }),
      '/api/ruteo/ejecuciones/',
      { hormigas: ['Asegúrese de que este valor es menor o igual a 100.'] },
      400,
    );
    expect(error).toEqual({
      mensaje: 'Revise los parámetros marcados.',
      campos: { hormigas: 'Asegúrese de que este valor es menor o igual a 100.' },
    });
  });

  it('muestra el detalle del 409', async () => {
    const error = await errorDe(
      repositorio.ejecutar(PARAMETROS_POR_DEFECTO),
      '/api/ruteo/ejecuciones/',
      { detalle: 'no hay escuelas PAE registradas; impórtelas con manage.py importar_instituciones' },
      409,
    );
    expect(error).toEqual({
      mensaje: 'No hay escuelas PAE registradas; impórtelas con manage.py importar_instituciones',
      campos: {},
    });
  });

  it('entrega las escuelas sin acceso y los corredores cerrados del 409', async () => {
    const escuelas_sin_acceso = [{ amie: '10H00046', nombre: 'UE Intag' }];
    const corredores_cerrados = [{ id: 'abc', descripcion: 'COTACACHI- APUELA-GARCIA MORENO' }];
    const error = await errorDe(
      repositorio.ejecutar(PARAMETROS_POR_DEFECTO),
      '/api/ruteo/ejecuciones/',
      { detalle: 'las vías cerradas dejan sin acceso por carretera a 1 escuela(s)', escuelas_sin_acceso, corredores_cerrados },
      409,
    );
    expect(error).toEqual({
      mensaje: 'Las vías cerradas dejan sin acceso por carretera a 1 escuela(s)',
      campos: {},
      escuelas_sin_acceso,
      corredores_cerrados,
    });
  });

  it('muestra el detalle del 503', async () => {
    const error = await errorDe(
      repositorio.geometrias(7),
      '/api/ruteo/ejecuciones/7/geometrias/',
      { detalle: 'OSRM no responde' },
      503,
    );
    expect(error).toEqual({ mensaje: 'OSRM no responde', campos: {} });
  });

  it('muestra el detalle del 404', async () => {
    const error = await errorDe(
      repositorio.obtener(99),
      '/api/ruteo/ejecuciones/99/',
      { detalle: 'no existe la ejecución 99' },
      404,
    );
    expect(error).toEqual({ mensaje: 'No existe la ejecución 99', campos: {} });
  });

  it('informa un error inesperado cuando la respuesta no trae detalle', async () => {
    const error = await errorDe(repositorio.obtener(7), '/api/ruteo/ejecuciones/7/', 'Error', 500);
    expect(error).toEqual({ mensaje: 'Error inesperado del servidor (500).', campos: {} });
  });

  it('informa que no hay conexión cuando falla la red', async () => {
    const respuesta = firstValueFrom(repositorio.obtener(7));
    http.expectOne('/api/ruteo/ejecuciones/7/').error(new ProgressEvent('error'));
    expect(await respuesta.catch((error) => error)).toEqual({
      mensaje: 'No se pudo conectar con el servidor.',
      campos: {},
    });
  });
});
