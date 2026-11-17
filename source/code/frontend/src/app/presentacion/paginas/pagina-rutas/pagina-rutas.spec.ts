import { Component, input } from '@angular/core';
import { ComponentFixture, TestBed } from '@angular/core/testing';
import { By } from '@angular/platform-browser';
import { Router, provideRouter } from '@angular/router';
import { Observable, Subject, of, throwError } from 'rxjs';
import { RepositorioEjecuciones } from '../../../aplicacion/repositorio-ejecuciones';
import { Ejecucion, GeometriaRuta, PARAMETROS_POR_DEFECTO, Ruta } from '../../../dominio/ejecucion';
import { MapaRutas } from '../../organismos/mapa-rutas/mapa-rutas';
import { PaginaRutas } from './pagina-rutas';

@Component({ selector: 'app-mapa-rutas', template: '' })
class MapaFalso {
  readonly rutas = input<Ruta[]>([]);
  readonly geometrias = input<GeometriaRuta[]>([]);
  readonly seleccionada = input<number | null>(null);
}

/** Crea una ruta de prueba con una parada por escuela indicada. */
function ruta(numero: number, dia: number, vehiculo: number, escuelas: string[]): Ruta {
  return {
    numero,
    dia,
    vehiculo,
    distancia_km: 10 * numero + 0.25,
    paradas: escuelas.map((amie, indice) => ({
      amie,
      nombre: `UE ${amie}`,
      latitud: 0.3 + indice / 100,
      longitud: -78.1,
      fin_servicio: `07:${10 + indice}`,
    })),
  };
}

const ejecucion: Ejecucion = {
  id: 7,
  factible: true,
  incumplimientos: [],
  distancia_total_km: 1234.567,
  duracion_s: 29.5,
  parametros: PARAMETROS_POR_DEFECTO,
  rutas: [
    ruta(1, 1, 1, ['10H00001', '10H00002']),
    ruta(2, 1, 2, ['10H00003']),
    ruta(3, 2, 1, ['10H00004', '10H00005', '10H00006']),
  ],
};

const geometrias: GeometriaRuta[] = [{ numero: 1, coordenadas: [[0.3517, -78.1222], [0.3, -78.1]] }];

interface Repositorio {
  ejecutar: (parametros: unknown) => Observable<Ejecucion>;
  obtener: (id: number) => Observable<Ejecucion>;
  geometrias: (id: number) => Observable<GeometriaRuta[]>;
}

/** Renderiza la página con el repositorio indicado y, si se da, el id de la ruta. */
async function renderizar(repositorio: Partial<Repositorio>, id?: string) {
  const completo: Repositorio = {
    ejecutar: vi.fn(() => of(ejecucion)),
    obtener: vi.fn(() => of(ejecucion)),
    geometrias: vi.fn(() => of(geometrias)),
    ...repositorio,
  };
  TestBed.configureTestingModule({
    imports: [PaginaRutas],
    providers: [provideRouter([]), { provide: RepositorioEjecuciones, useValue: completo }],
  });
  TestBed.overrideComponent(PaginaRutas, {
    remove: { imports: [MapaRutas] },
    add: { imports: [MapaFalso] },
  });
  const navegar = vi.spyOn(TestBed.inject(Router), 'navigate').mockResolvedValue(true);
  const fixture = TestBed.createComponent(PaginaRutas);
  if (id) fixture.componentRef.setInput('id', id);
  await fixture.whenStable();
  return { fixture, pagina: fixture.nativeElement as HTMLElement, repositorio: completo, navegar };
}

/** Escribe un valor en el campo numérico indicado. */
function escribir(pagina: HTMLElement, campo: string, valor: string): void {
  const entrada = pagina.querySelector<HTMLInputElement>(`input[name="parametros.${campo}"]`)!;
  entrada.value = valor;
  entrada.dispatchEvent(new Event('input'));
}

/** Envía el formulario y espera a que la vista se actualice. */
async function enviar(fixture: ComponentFixture<PaginaRutas>): Promise<void> {
  (fixture.nativeElement as HTMLElement)
    .querySelector('form')!
    .dispatchEvent(new Event('submit', { cancelable: true }));
  await fixture.whenStable();
}

/** Mapa falso que recibe las rutas de la página. */
function mapa(fixture: ComponentFixture<PaginaRutas>): MapaFalso {
  return fixture.debugElement.query(By.directive(MapaFalso)).componentInstance;
}

/** Textos de los elementos que cumplen el selector. */
function textos(pagina: HTMLElement, selector: string): string[] {
  return [...pagina.querySelectorAll(selector)].map((elemento) => elemento.textContent!.trim());
}

describe('PaginaRutas', () => {
  it('ejecuta con los parámetros por defecto y navega a la ejecución creada', async () => {
    const { fixture, repositorio, navegar } = await renderizar({});
    await enviar(fixture);
    expect(repositorio.ejecutar).toHaveBeenCalledWith(PARAMETROS_POR_DEFECTO);
    expect(navegar).toHaveBeenCalledWith(['/rutas', 7]);
  });

  it('envía los parámetros escritos', async () => {
    const { fixture, pagina, repositorio } = await renderizar({});
    escribir(pagina, 'hormigas', '30');
    escribir(pagina, 'semilla', '4');
    await enviar(fixture);
    expect(repositorio.ejecutar).toHaveBeenCalledWith({ ...PARAMETROS_POR_DEFECTO, hormigas: 30, semilla: 4 });
  });

  it('muestra que calcula y bloquea un segundo envío mientras corre', async () => {
    const respuesta = new Subject<Ejecucion>();
    const { fixture, pagina, repositorio, navegar } = await renderizar({ ejecutar: vi.fn(() => respuesta) });
    await enviar(fixture);
    await enviar(fixture);
    const boton = pagina.querySelector<HTMLButtonElement>('.boton-ejecutar')!;
    expect(repositorio.ejecutar).toHaveBeenCalledTimes(1);
    expect(boton.disabled).toBe(true);
    expect(boton.textContent).toContain('Calculando');
    expect(navegar).not.toHaveBeenCalled();
    respuesta.next(ejecucion);
    await fixture.whenStable();
    expect(navegar).toHaveBeenCalledWith(['/rutas', 7]);
    expect(boton.disabled).toBe(false);
  });

  it('valida los límites de cada parámetro sin llamar al backend', async () => {
    const { fixture, pagina, repositorio } = await renderizar({});
    escribir(pagina, 'vehiculos', '0');
    escribir(pagina, 'hormigas', '101');
    escribir(pagina, 'iteraciones', '1001');
    escribir(pagina, 'semilla', '-1');
    await enviar(fixture);
    expect(repositorio.ejecutar).not.toHaveBeenCalled();
    expect(textos(pagina, '.campo__error')).toEqual(['Mínimo 1', 'Máximo 100', 'Máximo 1000', 'Mínimo 0']);
  });

  it('muestra los errores 400 junto a cada campo', async () => {
    const { fixture, pagina } = await renderizar({
      ejecutar: vi.fn(() =>
        throwError(() => ({ mensaje: 'Revise los parámetros marcados.', campos: { hormigas: 'Valor no válido.' } })),
      ),
    });
    await enviar(fixture);
    expect(pagina.querySelector('.mensaje-error')?.textContent).toContain('Revise los parámetros marcados.');
    expect(pagina.querySelector('input[name="parametros.hormigas"]')?.closest('.campo')?.textContent).toContain(
      'Valor no válido.',
    );
    expect(pagina.querySelector<HTMLButtonElement>('.boton-ejecutar')!.disabled).toBe(false);
  });

  it('muestra el error del backend al ejecutar', async () => {
    const { fixture, pagina, navegar } = await renderizar({
      ejecutar: vi.fn(() => throwError(() => ({ mensaje: 'OSRM no responde', campos: {} }))),
    });
    await enviar(fixture);
    expect(pagina.querySelector('.mensaje-error')?.textContent).toContain('OSRM no responde');
    expect(navegar).not.toHaveBeenCalled();
  });

  it('abre una ejecución guardada con su resumen, rutas y geometrías', async () => {
    const { fixture, pagina, repositorio } = await renderizar({}, '7');
    expect(repositorio.obtener).toHaveBeenCalledWith(7);
    expect(repositorio.geometrias).toHaveBeenCalledWith(7);
    const resumen = pagina.querySelector('.resumen-ejecucion')!.textContent!;
    expect(resumen).toContain('1.234,6 km');
    expect(resumen).toContain('3 rutas');
    expect(resumen).toContain('2 días');
    expect(resumen).toContain('29,5 s');
    expect(resumen).toContain('Factible');
    expect(pagina.querySelectorAll('.fila-ruta').length).toBe(3);
    expect(mapa(fixture).rutas()).toEqual(ejecucion.rutas);
    expect(mapa(fixture).geometrias()).toEqual(geometrias);
  });

  it('lista los incumplimientos cuando la solución no es factible', async () => {
    const { pagina } = await renderizar(
      { obtener: () => of({ ...ejecucion, factible: false, incumplimientos: ['3 escuelas sin visitar'] }) },
      '7',
    );
    const resumen = pagina.querySelector('.resumen-ejecucion')!.textContent!;
    expect(resumen).toContain('No factible');
    expect(resumen).toContain('3 escuelas sin visitar');
  });

  it('filtra las rutas por día', async () => {
    const { fixture, pagina } = await renderizar({}, '7');
    expect(textos(pagina, '.chip')).toEqual(['Todos', 'Día 1', 'Día 2']);
    pagina.querySelectorAll<HTMLButtonElement>('.chip')[2].click();
    await fixture.whenStable();
    expect(pagina.querySelectorAll('.fila-ruta').length).toBe(1);
    expect(mapa(fixture).rutas().map((r) => r.numero)).toEqual([3]);
    pagina.querySelectorAll<HTMLButtonElement>('.chip')[0].click();
    await fixture.whenStable();
    expect(mapa(fixture).rutas().length).toBe(3);
  });

  it('al elegir una ruta la resalta y lista sus paradas en orden', async () => {
    const { fixture, pagina } = await renderizar({}, '7');
    pagina.querySelectorAll<HTMLButtonElement>('.fila-ruta')[2].click();
    await fixture.whenStable();
    expect(mapa(fixture).seleccionada()).toBe(3);
    expect(pagina.querySelector('.fila-ruta.seleccionada')?.textContent).toContain('Vehículo 1');
    const paradas = textos(pagina, '.fila-parada');
    expect(paradas.length).toBe(3);
    expect(paradas[0]).toContain('1');
    expect(paradas[0]).toContain('10H00004');
    expect(paradas[0]).toContain('UE 10H00004');
    expect(paradas[0]).toContain('07:10');
    expect(paradas[2]).toContain('10H00006');
  });

  it('quita la selección si el filtro de día la oculta', async () => {
    const { fixture, pagina } = await renderizar({}, '7');
    pagina.querySelectorAll<HTMLButtonElement>('.fila-ruta')[2].click();
    await fixture.whenStable();
    pagina.querySelectorAll<HTMLButtonElement>('.chip')[1].click();
    await fixture.whenStable();
    expect(mapa(fixture).seleccionada()).toBeNull();
    expect(pagina.querySelectorAll('.fila-parada').length).toBe(0);
  });

  it('muestra el 404 de una ejecución que no existe', async () => {
    const { pagina } = await renderizar(
      { obtener: () => throwError(() => ({ mensaje: 'No existe la ejecución 99', campos: {} })) },
      '99',
    );
    expect(pagina.querySelector('.mensaje-error')?.textContent).toContain('No existe la ejecución 99');
    expect(pagina.querySelector('.resumen-ejecucion')).toBeNull();
  });

  it('muestra las rutas aunque fallen las geometrías', async () => {
    const { fixture, pagina } = await renderizar(
      { geometrias: () => throwError(() => ({ mensaje: 'OSRM no responde', campos: {} })) },
      '7',
    );
    expect(pagina.querySelector('.mensaje-error')?.textContent).toContain('OSRM no responde');
    expect(pagina.querySelectorAll('.fila-ruta').length).toBe(3);
    expect(mapa(fixture).geometrias()).toEqual([]);
  });
});
