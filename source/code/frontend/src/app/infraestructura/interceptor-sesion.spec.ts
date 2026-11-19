import { TestBed } from '@angular/core/testing';
import { HttpClient, provideHttpClient, withInterceptors } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { Router, provideRouter } from '@angular/router';
import { firstValueFrom, of } from 'rxjs';
import { RepositorioSesion } from '../aplicacion/repositorio-sesion';
import { ServicioSesion } from '../aplicacion/servicio-sesion';
import { Usuario } from '../dominio/sesion';
import { interceptorSesion } from './interceptor-sesion';

const usuario: Usuario = { identificador: 'ti@educacion.gob.ec', nombre: 'Ana Pérez', rol: 'especialista_ti' };

/** Prepara HttpClient con el interceptor, una sesión iniciada y el router espiado. */
async function preparar() {
  TestBed.configureTestingModule({
    providers: [
      provideHttpClient(withInterceptors([interceptorSesion])),
      provideHttpClientTesting(),
      provideRouter([]),
      { provide: RepositorioSesion, useValue: { consultar: () => of(usuario) } },
    ],
  });
  const sesion = TestBed.inject(ServicioSesion);
  await firstValueFrom(sesion.comprobar());
  const navegar = vi.spyOn(TestBed.inject(Router), 'navigateByUrl').mockResolvedValue(true);
  return { cliente: TestBed.inject(HttpClient), http: TestBed.inject(HttpTestingController), sesion, navegar };
}

describe('interceptorSesion', () => {
  it('lleva a /ingresar, olvida al usuario y propaga el error cuando la API responde 401', async () => {
    const { cliente, http, sesion, navegar } = await preparar();
    const respuesta = firstValueFrom(cliente.get('/api/ruteo/vias/'));
    http.expectOne('/api/ruteo/vias/').flush({ detalle: 'Inicia sesión para continuar.' }, { status: 401, statusText: 'Unauthorized' });
    await expect(respuesta).rejects.toMatchObject({ status: 401 });
    expect(navegar).toHaveBeenCalledWith('/ingresar');
    expect(sesion.usuario()).toBeNull();
  });

  it('no redirige cuando el 401 es la consulta de la propia sesión', async () => {
    const { cliente, http, navegar } = await preparar();
    const respuesta = firstValueFrom(cliente.get('/api/cuentas/sesion/'));
    http.expectOne('/api/cuentas/sesion/').flush({ detalle: 'Inicia sesión para continuar.' }, { status: 401, statusText: 'Unauthorized' });
    await expect(respuesta).rejects.toMatchObject({ status: 401 });
    expect(navegar).not.toHaveBeenCalled();
  });

  it('no redirige ni olvida al usuario con otros errores', async () => {
    const { cliente, http, sesion, navegar } = await preparar();
    const respuesta = firstValueFrom(cliente.get('/api/ruteo/vias/'));
    http.expectOne('/api/ruteo/vias/').flush({ detalle: 'Tu perfil no tiene acceso a esta sección.' }, { status: 403, statusText: 'Forbidden' });
    await expect(respuesta).rejects.toMatchObject({ status: 403 });
    expect(navegar).not.toHaveBeenCalled();
    expect(sesion.usuario()).toEqual(usuario);
  });
});
