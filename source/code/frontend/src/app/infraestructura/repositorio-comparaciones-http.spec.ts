import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { firstValueFrom } from 'rxjs';
import { comparacionEjemplo, resumenComparacion } from '../../pruebas/comparacion-ejemplo';
import { Configuracion } from '../dominio/configuracion';
import { GeometriaRuta } from '../dominio/ejecucion';
import { RepositorioComparacionesHttp } from './repositorio-comparaciones-http';

const URL = '/api/ruteo/comparaciones/';

const configuracion: Configuracion = {
  dias_habiles: 10,
  hora_inicio_visita: '07:30',
  hora_fin_visita: '16:00',
  velocidad_segura_kmh: 60,
  margen_contratiempos_pct: 15,
  aco: { hormigas: 30, iteraciones: 200, alfa: 1, beta: 3, rho: 0.1, p_mejor: 0.05, semilla: 0 },
  comparacion: 3,
};

describe('RepositorioComparacionesHttp', () => {
  let repositorio: RepositorioComparacionesHttp;
  let http: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({
      providers: [provideHttpClient(), provideHttpClientTesting(), RepositorioComparacionesHttp],
    });
    repositorio = TestBed.inject(RepositorioComparacionesHttp);
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => http.verify());

  it('lista las comparaciones con GET', async () => {
    const respuesta = firstValueFrom(repositorio.listar());
    const peticion = http.expectOne(URL);
    expect(peticion.request.method).toBe('GET');
    peticion.flush([resumenComparacion]);
    expect(await respuesta).toEqual([resumenComparacion]);
  });

  it('obtiene el detalle de una comparación con GET', async () => {
    const respuesta = firstValueFrom(repositorio.obtener(3));
    const peticion = http.expectOne(`${URL}3/`);
    expect(peticion.request.method).toBe('GET');
    peticion.flush(comparacionEjemplo);
    expect(await respuesta).toEqual(comparacionEjemplo);
  });

  it('obtiene las geometrías de un algoritmo con GET y su clave', async () => {
    const geometrias: GeometriaRuta[] = [{ numero: 1, coordenadas: [[0.35, -78.12], [0.3, -78.1]] }];
    const respuesta = firstValueFrom(repositorio.geometrias(3, 'clarke_wright'));
    const peticion = http.expectOne(`${URL}3/geometrias/?algoritmo=clarke_wright`);
    expect(peticion.request.method).toBe('GET');
    peticion.flush(geometrias);
    expect(await respuesta).toEqual(geometrias);
  });

  it('publica con POST y entrega la configuración vigente', async () => {
    const respuesta = firstValueFrom(repositorio.publicar(3));
    const peticion = http.expectOne(`${URL}3/publicar/`);
    expect(peticion.request.method).toBe('POST');
    peticion.flush(configuracion);
    expect(await respuesta).toEqual(configuracion);
  });

  it('da la dirección del CSV de la comparación', () => {
    expect(repositorio.urlCsv(3)).toBe(`${URL}3/csv/`);
  });

  it('muestra el detalle del 404', async () => {
    const respuesta = firstValueFrom(repositorio.obtener(99)).catch((error) => error);
    http.expectOne(`${URL}99/`).flush({ detalle: 'No existe la comparación 99.' }, { status: 404, statusText: 'Not Found' });
    expect(await respuesta).toEqual({ mensaje: 'No existe la comparación 99.', campos: {} });
  });
});
