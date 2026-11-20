import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { firstValueFrom } from 'rxjs';
import { Corredor, EstadoVias } from '../dominio/via';
import { RepositorioViasHttp } from './repositorio-vias-http';

const corredor: Corredor = {
  id: 'abc',
  descripcion: 'QUIROGA -OTAVALO',
  provincia: 'IMBABURA',
  estado_oficial: 'HABILITADA',
  estado_forzado: 'CERRADA',
  estado_efectivo: 'CERRADA',
  observaciones: 'SN',
  consultado_en: '2026-11-18T14:03:47+00:00',
  geometria: [[0.3, -78.2], [0.31, -78.25]],
};

const estado: EstadoVias = { actualizado: true, aviso: null, antiguedad_s: 0, corredores: [corredor] };

describe('RepositorioViasHttp', () => {
  let repositorio: RepositorioViasHttp;
  let http: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({
      providers: [provideHttpClient(), provideHttpClientTesting(), RepositorioViasHttp],
    });
    repositorio = TestBed.inject(RepositorioViasHttp);
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => http.verify());

  it('consulta el estado de las vías con GET', async () => {
    const respuesta = firstValueFrom(repositorio.consultar());
    const peticion = http.expectOne('/api/ruteo/vias/');
    expect(peticion.request.method).toBe('GET');
    peticion.flush(estado);
    expect(await respuesta).toEqual(estado);
  });

  it('fuerza el estado de un corredor con PUT', async () => {
    const respuesta = firstValueFrom(repositorio.forzar('abc', 'CERRADA'));
    const peticion = http.expectOne('/api/ruteo/vias/abc/forzado/');
    expect(peticion.request.method).toBe('PUT');
    expect(peticion.request.body).toEqual({ estado: 'CERRADA' });
    peticion.flush(corredor);
    expect(await respuesta).toEqual(corredor);
  });

  it('quita el estado forzado con DELETE', async () => {
    const respuesta = firstValueFrom(repositorio.quitarForzado('abc'));
    const peticion = http.expectOne('/api/ruteo/vias/abc/forzado/');
    expect(peticion.request.method).toBe('DELETE');
    peticion.flush({ ...corredor, estado_forzado: null, estado_efectivo: 'HABILITADA' });
    expect((await respuesta).estado_forzado).toBeNull();
  });

  it('muestra el detalle del 400 sin tratarlo como errores de campo', async () => {
    const respuesta = firstValueFrom(repositorio.forzar('abc', 'CERRADA')).catch((error) => error);
    http
      .expectOne('/api/ruteo/vias/abc/forzado/')
      .flush({ detalle: 'estado inválido: ABIERTA' }, { status: 400, statusText: 'Bad Request' });
    expect(await respuesta).toEqual({ mensaje: 'Estado inválido: ABIERTA', campos: {} });
  });

  it('muestra el detalle del 404', async () => {
    const respuesta = firstValueFrom(repositorio.quitarForzado('nada')).catch((error) => error);
    http
      .expectOne('/api/ruteo/vias/nada/forzado/')
      .flush({ detalle: 'no existe el corredor nada' }, { status: 404, statusText: 'Not Found' });
    expect(await respuesta).toEqual({ mensaje: 'No existe el corredor nada', campos: {} });
  });
});
