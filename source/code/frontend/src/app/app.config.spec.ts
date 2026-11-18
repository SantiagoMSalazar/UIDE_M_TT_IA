import { TestBed } from '@angular/core/testing';
import { HttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { firstValueFrom } from 'rxjs';
import { appConfig } from './app.config';

describe('appConfig', () => {
  afterEach(() => {
    document.cookie = 'csrftoken=; expires=Thu, 01 Jan 1970 00:00:00 GMT';
  });

  it('envía la cookie csrftoken en la cabecera X-CSRFToken de las peticiones que modifican', async () => {
    document.cookie = 'csrftoken=token-de-prueba';
    TestBed.configureTestingModule({ providers: [...appConfig.providers, provideHttpClientTesting()] });
    const respuesta = firstValueFrom(TestBed.inject(HttpClient).post('/api/cuentas/sesion/', {}));
    const peticion = TestBed.inject(HttpTestingController).expectOne('/api/cuentas/sesion/');
    expect(peticion.request.headers.get('X-CSRFToken')).toBe('token-de-prueba');
    peticion.flush({});
    await respuesta;
  });
});
