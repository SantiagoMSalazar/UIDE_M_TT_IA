import { TestBed } from '@angular/core/testing';
import { Observable, firstValueFrom, of, throwError } from 'rxjs';
import { Bodega } from '../dominio/bodega';
import { Usuario } from '../dominio/sesion';
import { RepositorioBodegas } from './repositorio-bodegas';
import { ServicioInicio } from './servicio-inicio';

const proveedor: Usuario = { identificador: '1790012345001', nombre: 'Alimentos Andinos', rol: 'proveedor' };
const especialista: Usuario = { identificador: 'ti@educacion.gob.ec', nombre: 'Ana Pérez', rol: 'especialista_ti' };
const bodega: Bodega = { id: 1, nombre: 'Bodega Central', latitud: 0.35, longitud: -78.12, hora_salida: '07:00', principal: true };

/** Página inicial del usuario con un backend que responde la lista de bodegas indicada. */
async function paginaInicial(usuario: Usuario, bodegas: Observable<Bodega[]>) {
  const listar = vi.fn(() => bodegas);
  TestBed.configureTestingModule({ providers: [{ provide: RepositorioBodegas, useValue: { listar } }] });
  return { pagina: await firstValueFrom(TestBed.inject(ServicioInicio).paginaInicial(usuario)), listar };
}

describe('ServicioInicio', () => {
  it('lleva al proveedor sin bodegas a /bodegas', async () => {
    expect((await paginaInicial(proveedor, of([]))).pagina).toBe('/bodegas');
  });

  it('lleva al proveedor con bodegas a /rutas', async () => {
    expect((await paginaInicial(proveedor, of([bodega]))).pagina).toBe('/rutas');
  });

  it('lleva al especialista TI a /rutas sin consultar bodegas', async () => {
    const { pagina, listar } = await paginaInicial(especialista, of([]));
    expect(pagina).toBe('/rutas');
    expect(listar).not.toHaveBeenCalled();
  });

  it('lleva al proveedor a /rutas si no se pueden consultar sus bodegas', async () => {
    const error = throwError(() => ({ mensaje: 'No se pudo conectar con el servidor.', campos: {} }));
    expect((await paginaInicial(proveedor, error)).pagina).toBe('/rutas');
  });
});
