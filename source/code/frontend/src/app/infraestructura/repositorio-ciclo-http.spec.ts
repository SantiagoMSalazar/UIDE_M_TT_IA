import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { firstValueFrom } from 'rxjs';
import { Ciclo } from '../dominio/ciclo';
import { RepositorioCicloHttp } from './repositorio-ciclo-http';

const ciclo: Ciclo = {
  id: 4,
  numero: 2,
  iniciado_en: '2026-11-20T08:00:00+00:00',
  kits_total: 900,
  kits_entregados: 300,
  escuelas_total: 2,
  escuelas_completas: 1,
  escuelas: [
    { amie: '10H00001', nombre: 'UE Uno', demanda: 300, entregados: 300, faltan: 0, completa: true },
    { amie: '10H00002', nombre: 'UE Dos', demanda: 600, entregados: 0, faltan: 600, completa: false },
  ],
};

describe('RepositorioCicloHttp', () => {
  let repositorio: RepositorioCicloHttp;
  let http: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({ providers: [provideHttpClient(), provideHttpClientTesting(), RepositorioCicloHttp] });
    repositorio = TestBed.inject(RepositorioCicloHttp);
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => http.verify());

  it('consulta el ciclo vigente con GET /api/ruteo/ciclo/', async () => {
    const respuesta = firstValueFrom(repositorio.obtener());
    const peticion = http.expectOne('/api/ruteo/ciclo/');
    expect(peticion.request.method).toBe('GET');
    peticion.flush(ciclo);
    expect(await respuesta).toEqual(ciclo);
  });

  it('inicia un nuevo ciclo con POST /api/ruteo/ciclo/', async () => {
    const respuesta = firstValueFrom(repositorio.iniciar());
    const peticion = http.expectOne('/api/ruteo/ciclo/');
    expect(peticion.request.method).toBe('POST');
    expect(peticion.request.body).toEqual({});
    peticion.flush(ciclo, { status: 201, statusText: 'Created' });
    expect(await respuesta).toEqual(ciclo);
  });

  it('registra los kits de la parada con PUT y entrega los kits y el ciclo', async () => {
    const respuesta = firstValueFrom(repositorio.registrarEntrega(7, 2, 3, 300));
    const peticion = http.expectOne('/api/ruteo/ejecuciones/7/rutas/2/paradas/3/entrega/');
    expect(peticion.request.method).toBe('PUT');
    expect(peticion.request.body).toEqual({ kits: 300 });
    peticion.flush({ entregados: 300, ciclo });
    expect(await respuesta).toEqual({ entregados: 300, ciclo });
  });

  it('traduce el 400 de kits al campo y el 409 al mensaje', async () => {
    const invalida = firstValueFrom(repositorio.registrarEntrega(7, 1, 1, null)).catch((error) => error);
    http
      .expectOne('/api/ruteo/ejecuciones/7/rutas/1/paradas/1/entrega/')
      .flush({ kits: ['Los kits entregados deben ser un entero de 0 en adelante.'] }, { status: 400, statusText: 'Bad Request' });
    expect(await invalida).toEqual({
      mensaje: 'Revisa los campos marcados.',
      campos: { kits: 'Los kits entregados deben ser un entero de 0 en adelante.' },
    });
    const cerrada = firstValueFrom(repositorio.registrarEntrega(7, 1, 1, 0)).catch((error) => error);
    const detalle = 'La ejecución es de un ciclo anterior; sus entregas ya no se pueden cambiar.';
    http.expectOne('/api/ruteo/ejecuciones/7/rutas/1/paradas/1/entrega/').flush({ detalle }, { status: 409, statusText: 'Conflict' });
    expect(await cerrada).toEqual({ mensaje: detalle, campos: {} });
  });
});
