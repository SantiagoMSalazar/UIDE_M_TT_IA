import { TestBed } from '@angular/core/testing';
import { NEVER, Observable, of, throwError } from 'rxjs';
import { RepositorioSalud } from '../../../aplicacion/repositorio-salud';
import { ReporteSalud } from '../../../dominio/salud';
import { PaginaSalud } from './pagina-salud';

/** Renderiza la página con un repositorio que responde con la respuesta indicada. */
async function renderizar(respuesta: Observable<ReporteSalud>): Promise<HTMLElement> {
  TestBed.configureTestingModule({
    imports: [PaginaSalud],
    providers: [{ provide: RepositorioSalud, useValue: { consultar: () => respuesta } }],
  });
  const fixture = TestBed.createComponent(PaginaSalud);
  await fixture.whenStable();
  return fixture.nativeElement as HTMLElement;
}

describe('PaginaSalud', () => {
  it('muestra que consulta mientras espera la respuesta', async () => {
    const pagina = await renderizar(NEVER);
    expect(pagina.textContent).toContain('Consultando');
  });

  it('muestra cada componente disponible', async () => {
    const pagina = await renderizar(
      of({
        estado: 'disponible',
        componentes: [
          { nombre: 'base_datos', estado: 'disponible', detalle: 'PostgreSQL 17.12' },
          { nombre: 'osrm', estado: 'disponible', detalle: 'Red vial de Ecuador cargada' },
        ],
      }),
    );
    const tarjetas = pagina.querySelectorAll('.tarjeta-componente');
    expect(tarjetas.length).toBe(2);
    expect(tarjetas[0].textContent).toContain('PostgreSQL 17.12');
    expect(pagina.querySelector('.indicador-estado.disponible')).not.toBeNull();
    expect(pagina.querySelector('.mensaje-error')).toBeNull();
  });

  it('muestra el reporte no disponible como reporte y no como error', async () => {
    const pagina = await renderizar(
      of({
        estado: 'no_disponible',
        componentes: [
          { nombre: 'osrm', estado: 'no_disponible', detalle: 'Connection refused' },
        ],
      }),
    );
    expect(pagina.querySelector('.tarjeta-componente')?.textContent).toContain(
      'Connection refused',
    );
    expect(pagina.querySelectorAll('.indicador-estado.no_disponible').length).toBe(2);
    expect(pagina.textContent).toContain('No disponible');
    expect(pagina.querySelector('.mensaje-error')).toBeNull();
  });

  it('muestra un error cuando no se puede consultar', async () => {
    const pagina = await renderizar(throwError(() => new Error('sin red')));
    expect(pagina.querySelector('.mensaje-error')?.textContent).toContain(
      'No se pudo consultar',
    );
    expect(pagina.querySelector('.tarjeta-componente')).toBeNull();
  });
});
