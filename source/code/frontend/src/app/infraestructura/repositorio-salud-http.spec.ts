import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { firstValueFrom } from 'rxjs';
import { ReporteSalud } from '../dominio/salud';
import { RepositorioSaludHttp } from './repositorio-salud-http';

const disponible: ReporteSalud = {
  estado: 'disponible',
  componentes: [
    { nombre: 'base_datos', estado: 'disponible', detalle: 'PostgreSQL 17.12' },
    { nombre: 'osrm', estado: 'disponible', detalle: 'Red vial de Ecuador cargada' },
  ],
};

const noDisponible: ReporteSalud = {
  estado: 'no_disponible',
  componentes: [
    { nombre: 'base_datos', estado: 'disponible', detalle: 'PostgreSQL 17.12' },
    { nombre: 'osrm', estado: 'no_disponible', detalle: 'Connection refused' },
  ],
};

describe('RepositorioSaludHttp', () => {
  let repositorio: RepositorioSaludHttp;
  let http: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({
      providers: [provideHttpClient(), provideHttpClientTesting(), RepositorioSaludHttp],
    });
    repositorio = TestBed.inject(RepositorioSaludHttp);
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => http.verify());

  it('entrega el reporte cuando el backend responde 200', async () => {
    const respuesta = firstValueFrom(repositorio.consultar());
    http.expectOne('/api/salud/').flush(disponible);
    expect(await respuesta).toEqual(disponible);
  });

  it('entrega el reporte no disponible cuando el backend responde 503', async () => {
    const respuesta = firstValueFrom(repositorio.consultar());
    http
      .expectOne('/api/salud/')
      .flush(noDisponible, { status: 503, statusText: 'Service Unavailable' });
    expect(await respuesta).toEqual(noDisponible);
  });

  it('propaga el error cuando falla la red', async () => {
    const respuesta = firstValueFrom(repositorio.consultar());
    http.expectOne('/api/salud/').error(new ProgressEvent('error'));
    await expect(respuesta).rejects.toMatchObject({ status: 0 });
  });

  it('propaga el error cuando el 503 no trae un reporte', async () => {
    const respuesta = firstValueFrom(repositorio.consultar());
    http
      .expectOne('/api/salud/')
      .flush('Service Unavailable', { status: 503, statusText: 'Service Unavailable' });
    await expect(respuesta).rejects.toMatchObject({ status: 503 });
  });
});
