import { Component, input } from '@angular/core';
import { ComponentFixture, TestBed } from '@angular/core/testing';
import { By } from '@angular/platform-browser';
import { provideRouter } from '@angular/router';
import { Observable, firstValueFrom, of, throwError } from 'rxjs';
import { comparacionEjemplo, resumenComparacion } from '../../../../pruebas/comparacion-ejemplo';
import { RepositorioComparaciones } from '../../../aplicacion/repositorio-comparaciones';
import { RepositorioConfiguracion } from '../../../aplicacion/repositorio-configuracion';
import { RepositorioSesion } from '../../../aplicacion/repositorio-sesion';
import { ServicioSesion } from '../../../aplicacion/servicio-sesion';
import { CapaMapa, ClaveAlgoritmo, Comparacion, ResumenComparacion } from '../../../dominio/comparacion';
import { Configuracion, DatosConfiguracion } from '../../../dominio/configuracion';
import { GeometriaRuta } from '../../../dominio/ejecucion';
import { Usuario } from '../../../dominio/sesion';
import { MapaComparacion } from '../../organismos/mapa-comparacion/mapa-comparacion';
import { PaginaComparacion } from './pagina-comparacion';

@Component({ selector: 'app-mapa-comparacion', template: '' })
class MapaFalso {
  readonly capas = input<CapaMapa[]>([]);
  readonly deposito = input<{ latitud: number; longitud: number } | null>(null);
}

const especialista: Usuario = { identificador: 'ti@educacion.gob.ec', nombre: 'Ana Pérez', rol: 'especialista_ti' };

const configuracion: Configuracion = {
  dias_habiles: 15,
  hora_inicio_visita: '07:30',
  hora_fin_visita: '16:00',
  velocidad_segura_kmh: 60,
  margen_contratiempos_pct: 15,
  aco: { hormigas: 20, iteraciones: 150, alfa: 1, beta: 4, rho: 0.05, p_mejor: 0.05, semilla: 0 },
  comparacion: null,
};

const vigentes: DatosConfiguracion = {
  dias_habiles: 15,
  hora_inicio_visita: '07:30',
  hora_fin_visita: '16:00',
  velocidad_segura_kmh: 60,
  margen_contratiempos_pct: 15,
};

const publicada: Configuracion = { ...configuracion, aco: comparacionEjemplo.aco, comparacion: 3 };

const vieja: ResumenComparacion = { ...resumenComparacion, id: 1, creada: '2026-11-01T15:30:00+00:00', corridas: 30 };

interface Repositorios {
  listar: () => Observable<ResumenComparacion[]>;
  obtener: (id: number) => Observable<Comparacion>;
  geometrias: (id: number, algoritmo: ClaveAlgoritmo) => Observable<GeometriaRuta[]>;
  publicar: (id: number) => Observable<Configuracion>;
  urlCsv: (id: number) => string;
  obtenerConfiguracion: () => Observable<Configuracion>;
  actualizarConfiguracion: (datos: Partial<DatosConfiguracion>) => Observable<Configuracion>;
}

/** Renderiza la página del especialista con los repositorios indicados. */
async function renderizar(repositorios: Partial<Repositorios> = {}) {
  const completo: Repositorios = {
    listar: vi.fn(() => of([vieja, resumenComparacion])),
    obtener: vi.fn((id: number) => of({ ...comparacionEjemplo, id })),
    geometrias: vi.fn((_id: number, algoritmo: ClaveAlgoritmo) =>
      of([{ numero: 1, coordenadas: [[0.35, -78.12], [0.3, algoritmo === 'aco' ? -78.1 : -78.2]] }] as GeometriaRuta[]),
    ),
    publicar: vi.fn(() => of(publicada)),
    urlCsv: vi.fn((id: number) => `/api/ruteo/comparaciones/${id}/csv/`),
    obtenerConfiguracion: vi.fn(() => of(configuracion)),
    actualizarConfiguracion: vi.fn((datos: Partial<DatosConfiguracion>) => of({ ...configuracion, ...datos } as Configuracion)),
    ...repositorios,
  };
  TestBed.configureTestingModule({
    imports: [PaginaComparacion],
    providers: [
      provideRouter([]),
      { provide: RepositorioComparaciones, useValue: completo },
      {
        provide: RepositorioConfiguracion,
        useValue: { obtener: completo.obtenerConfiguracion, actualizar: completo.actualizarConfiguracion },
      },
      { provide: RepositorioSesion, useValue: { consultar: () => of(especialista), salir: () => of(undefined) } },
    ],
  });
  TestBed.overrideComponent(PaginaComparacion, { remove: { imports: [MapaComparacion] }, add: { imports: [MapaFalso] } });
  await firstValueFrom(TestBed.inject(ServicioSesion).comprobar());
  const fixture = TestBed.createComponent(PaginaComparacion);
  await fixture.whenStable();
  return { fixture, pagina: fixture.nativeElement as HTMLElement, repositorio: completo };
}

/** Texto visible de cada elemento que cumple el selector: sus nodos de texto separados por un espacio. */
function textos(pagina: HTMLElement, selector: string): string[] {
  return [...pagina.querySelectorAll(selector)].map((elemento) => {
    const recorrido = document.createTreeWalker(elemento, NodeFilter.SHOW_TEXT);
    const partes: string[] = [];
    while (recorrido.nextNode()) partes.push(recorrido.currentNode.textContent!);
    return partes.map((parte) => parte.replace(/\s+/g, ' ').trim()).filter(Boolean).join(' ');
  });
}

/** Botón de la página cuyo texto es el indicado. */
function boton(pagina: HTMLElement, texto: string): HTMLButtonElement {
  return [...pagina.querySelectorAll<HTMLButtonElement>('button')].find((b) => b.textContent!.trim() === texto)!;
}

/** Escribe el valor en el campo de nombre indicado, como lo haría el usuario. */
function escribir(pagina: HTMLElement, nombre: string, valor: string): HTMLInputElement {
  const campo = pagina.querySelector<HTMLInputElement>(`input[name="${nombre}"]`)!;
  campo.value = valor;
  campo.dispatchEvent(new Event('input'));
  return campo;
}

/** Error que se muestra junto al campo de nombre indicado, o null si no tiene. */
function errorDeCampo(pagina: HTMLElement, nombre: string): string | null {
  return pagina.querySelector(`input[name="${nombre}"]`)!.closest('.campo')!.querySelector('.campo__error')?.textContent?.trim() ?? null;
}

/** Elige una opción de un selector y espera a que la vista se actualice. */
async function elegir(fixture: ComponentFixture<PaginaComparacion>, nombre: string, valor: string): Promise<void> {
  const selector = (fixture.nativeElement as HTMLElement).querySelector<HTMLSelectElement>(`select[name="${nombre}"]`)!;
  selector.value = valor;
  selector.dispatchEvent(new Event('change'));
  await fixture.whenStable();
}

/** Mapa falso que recibe las capas de la página. */
function mapa(fixture: ComponentFixture<PaginaComparacion>): MapaFalso {
  return fixture.debugElement.query(By.directive(MapaFalso)).componentInstance;
}

describe('PaginaComparacion', () => {
  it('muestra el encabezado, elige la comparación más nueva y describe su escenario', async () => {
    const { pagina, repositorio } = await renderizar();
    expect(textos(pagina, '.sobretitulo')[0]).toBe('COMPARACIÓN DE ALGORITMOS');
    expect(textos(pagina, 'select[name="comparacion"] option')).toEqual([
      '18/11/2026, 09:03 · 5 corridas',
      '01/11/2026, 10:30 · 30 corridas',
    ]);
    expect(pagina.querySelector<HTMLSelectElement>('select[name="comparacion"]')!.value).toBe('3');
    expect(repositorio.obtener).toHaveBeenCalledWith(3);
    expect(textos(pagina, '.comparacion__escenario')).toEqual([
      '229 instituciones · 3 vehículos · 10 días · matriz OSRM 230 × 230 · 5 corridas por algoritmo',
    ]);
  });

  it('cambia de comparación desde el selector', async () => {
    const { fixture, repositorio } = await renderizar();
    await elegir(fixture, 'comparacion', '1');
    expect(repositorio.obtener).toHaveBeenLastCalledWith(1);
    expect(repositorio.geometrias).toHaveBeenLastCalledWith(1, expect.any(String));
  });

  it('muestra la tabla con distancia, σ, ventana y cómputo y la etiqueta "Mejor"', async () => {
    const { pagina } = await renderizar();
    expect(textos(pagina, '.tabla-comparacion th')).toEqual(['Algoritmo', 'Distancia', 'σ', 'Ventana', 'Cómputo']);
    expect(textos(pagina, '.tabla-comparacion tbody tr')).toEqual([
      'ACO Mejor 3.525 km ± 14 100 % 142 s',
      'Clarke-Wright 3.673 km — 97,2 % 0,4 s',
      'OR-Tools 3.701 km — 100 % 60 s',
      'GWO 4.138 km ± 31 96 % 188 s',
    ]);
    expect(pagina.querySelector('.etiqueta--publicado')).toBeNull();
  });

  it('dibuja las barras de brecha y los rangos de las corridas', async () => {
    const { pagina } = await renderizar();
    expect(textos(pagina, '.grafico-brecha__titulo')).toEqual(['Brecha frente a la mejor solución % de distancia extra']);
    expect(textos(pagina, '.grafico-brecha__fila')).toEqual(['ACO 0 %', 'Clarke-Wright +4,2 %', 'OR-Tools +5,0 %', 'GWO +17,4 %']);
    expect(pagina.querySelectorAll<HTMLElement>('.grafico-brecha__valor')[3].style.width).toBe('100%');
    expect(textos(pagina, '.grafico-corridas__titulo')).toEqual(['Distribución de las 5 corridas distancia total, km']);
    expect(textos(pagina, '.grafico-corridas__fila')).toEqual([
      'ACO 3.501–3.552',
      'Clarke-Wright determinista',
      'OR-Tools determinista',
      'GWO 4.090–4.202',
    ]);
  });

  it('muestra el texto de la estadística', async () => {
    const { pagina } = await renderizar();
    expect(textos(pagina, '.comparacion__estadistica')).toEqual([
      'Friedman χ² = 81,3 · p < 0,001. Wilcoxon ACO vs GWO: p = 0,002 (ACO mejor). ACO vs OR-Tools: p = 0,018 (ACO mejor). Mann-Whitney ACO vs GWO: U = 0 · p = 0,008 · A12 = 1.',
    ]);
  });

  it('publica la solución seleccionada y marca la fila de ACO como "Publicado"', async () => {
    const { fixture, pagina, repositorio } = await renderizar();
    await (boton(pagina, 'Publicar solución seleccionada').click(), fixture.whenStable());
    expect(repositorio.publicar).toHaveBeenCalledWith(3);
    expect(textos(pagina, '.tabla-comparacion tbody tr')[0]).toBe('ACO Mejor Publicado 3.525 km ± 14 100 % 142 s');
    expect(textos(pagina, 'select[name="comparacion"] option')[0]).toBe('18/11/2026, 09:03 · 5 corridas · publicada');
    expect(textos(pagina, '.configuracion-vigente__aco')).toEqual(['Hormigas 30 Iteraciones 200 α 1 β 3 ρ 0,1 p_mejor 0,05']);
    expect(boton(pagina, 'Publicar solución seleccionada').disabled).toBe(true);
  });

  it('muestra el motivo si no se puede publicar', async () => {
    const { fixture, pagina } = await renderizar({
      publicar: vi.fn(() => throwError(() => ({ mensaje: 'Tu perfil no tiene acceso a esta sección.', campos: {} }))),
    });
    await (boton(pagina, 'Publicar solución seleccionada').click(), fixture.whenStable());
    expect(textos(pagina, '.mensaje-error')).toEqual(['Tu perfil no tiene acceso a esta sección.']);
    expect(pagina.querySelector('.etiqueta--publicado')).toBeNull();
  });

  it('marca "Publicado" en la comparación de origen de la configuración vigente', async () => {
    const { pagina } = await renderizar({ obtenerConfiguracion: () => of(publicada) });
    expect(textos(pagina, '.etiqueta--publicado')).toEqual(['Publicado']);
  });

  it('enlaza los resultados en CSV de la comparación elegida', async () => {
    const { pagina } = await renderizar();
    const enlace = [...pagina.querySelectorAll('a')].find((a) => a.textContent!.trim() === 'Resultados (CSV)')!;
    expect(enlace.getAttribute('href')).toBe('/api/ruteo/comparaciones/3/csv/');
  });

  it('pide la geometría de cada algoritmo y dibuja en el mapa el día y vehículo elegidos', async () => {
    const { fixture, pagina, repositorio } = await renderizar();
    expect(repositorio.geometrias).toHaveBeenCalledTimes(4);
    expect(textos(pagina, 'select[name="vista"] option')).toEqual([
      'Día 1 · Vehículo 1',
      'Día 1 · Vehículo 3',
      'Día 2 · Vehículo 1',
      'Día 2 · Vehículo 2',
    ]);
    const capas = mapa(fixture).capas();
    expect(capas.map((capa) => capa.algoritmo)).toEqual(['aco', 'gwo', 'ortools', 'clarke_wright']);
    expect(capas.every((capa) => capa.rutas.every((ruta) => ruta.dia === 1 && ruta.vehiculo === 1))).toBe(true);
    expect(capas[0].color).toBe('#1A73E8');
    expect(capas[0].geometrias[0].coordenadas[1]).toEqual([0.3, -78.1]);
    expect(mapa(fixture).deposito()).toEqual(comparacionEjemplo.deposito);
    expect(textos(pagina, '.leyenda-comparacion')).toEqual([
      'Día 1 · Vehículo 1 ACO 72,4 km · OR-Tools 70,9 km · CW 76,8 km · GWO 81,2 km',
    ]);
    await elegir(fixture, 'vista', '1');
    expect(mapa(fixture).capas()[0].rutas.map((ruta) => ruta.numero)).toEqual([2]);
    expect(textos(pagina, '.leyenda-comparacion')).toEqual([
      'Día 1 · Vehículo 3 ACO 40 km · OR-Tools 41 km · CW 44 km · GWO 45 km',
    ]);
  });

  it('enciende y apaga la capa de cada algoritmo con su chip', async () => {
    const { fixture, pagina } = await renderizar();
    expect(textos(pagina, '.capas-comparacion .chip')).toEqual(['ACO', 'GWO', 'OR-Tools', 'Clarke-Wright']);
    expect(pagina.querySelectorAll('.capas-comparacion .chip.activo').length).toBe(4);
    await (boton(pagina, 'GWO').click(), fixture.whenStable());
    expect(mapa(fixture).capas().map((capa) => capa.algoritmo)).toEqual(['aco', 'ortools', 'clarke_wright']);
    expect(boton(pagina, 'GWO').classList.contains('activo')).toBe(false);
    await (boton(pagina, 'GWO').click(), fixture.whenStable());
    expect(mapa(fixture).capas().map((capa) => capa.algoritmo)).toEqual(['aco', 'gwo', 'ortools', 'clarke_wright']);
  });

  it('sin comparaciones explica cómo crearlas y no pide detalle', async () => {
    const { pagina, repositorio } = await renderizar({ listar: () => of([]) });
    expect(textos(pagina, '.comparacion__vacia')).toEqual([
      'Aún no hay comparaciones guardadas. Créalas en el backend con python manage.py comparar_algoritmos --guardar',
    ]);
    expect(pagina.querySelector('.comparacion__vacia code')?.textContent).toBe('python manage.py comparar_algoritmos --guardar');
    expect(repositorio.obtener).not.toHaveBeenCalled();
    expect(pagina.querySelector('.tabla-comparacion')).toBeNull();
    expect(pagina.querySelector('.configuracion-vigente')).not.toBeNull();
  });

  it('muestra la configuración vigente con los parámetros de ACO de solo lectura', async () => {
    const { pagina } = await renderizar();
    expect(textos(pagina, '.configuracion-vigente h2')).toEqual(['Configuración vigente']);
    expect(pagina.querySelector<HTMLInputElement>('input[name="dias_habiles"]')!.value).toBe('15');
    expect(pagina.querySelector<HTMLInputElement>('input[name="hora_inicio_visita"]')!.value).toBe('07:30');
    expect(pagina.querySelector<HTMLInputElement>('input[name="hora_fin_visita"]')!.value).toBe('16:00');
    expect(pagina.querySelector<HTMLInputElement>('input[name="velocidad_segura_kmh"]')!.value).toBe('60');
    expect(pagina.querySelector<HTMLInputElement>('input[name="margen_contratiempos_pct"]')!.value).toBe('15');
    expect(textos(pagina, '.configuracion-vigente .campo__etiqueta')).toEqual([
      'Días hábiles del ciclo',
      'Inicio del horario de visita',
      'Fin del horario de visita',
      'Velocidad segura (km/h)',
      'Margen para contratiempos (%)',
    ]);
    expect(textos(pagina, '.configuracion-vigente__aco')).toEqual(['Hormigas 20 Iteraciones 150 α 1 β 4 ρ 0,05 p_mejor 0,05']);
    expect(pagina.querySelectorAll('.configuracion-vigente__aco input').length).toBe(0);
  });

  it('fija los días hábiles y muestra el error del 400 bajo el campo', async () => {
    const mensaje = 'Los días hábiles deben estar entre 1 y 60.';
    const fijar = vi
      .fn()
      .mockReturnValueOnce(throwError(() => ({ mensaje: 'Revisa los campos marcados.', campos: { dias_habiles: mensaje } })))
      .mockReturnValueOnce(of({ ...configuracion, dias_habiles: 20 }));
    const { fixture, pagina } = await renderizar({ actualizarConfiguracion: fijar });
    const campo = escribir(pagina, 'dias_habiles', '61');
    await (boton(pagina, 'Guardar').click(), fixture.whenStable());
    expect(fijar).toHaveBeenCalledWith({ ...vigentes, dias_habiles: 61 });
    expect(textos(pagina, '.configuracion-vigente .campo__error')).toEqual([mensaje]);
    expect(errorDeCampo(pagina, 'dias_habiles')).toBe(mensaje);
    escribir(pagina, 'dias_habiles', '20');
    await (boton(pagina, 'Guardar').click(), fixture.whenStable());
    expect(fijar).toHaveBeenLastCalledWith({ ...vigentes, dias_habiles: 20 });
    expect(pagina.querySelector('.configuracion-vigente .campo__error')).toBeNull();
    expect(campo.value).toBe('20');
  });

  it('fija el horario de visita junto a los días hábiles y muestra la configuración que queda', async () => {
    const { fixture, pagina, repositorio } = await renderizar();
    escribir(pagina, 'hora_inicio_visita', '08:00');
    escribir(pagina, 'hora_fin_visita', '15:30');
    await (boton(pagina, 'Guardar').click(), fixture.whenStable());
    expect(repositorio.actualizarConfiguracion).toHaveBeenCalledWith({
      ...vigentes,
      hora_inicio_visita: '08:00',
      hora_fin_visita: '15:30',
    });
    expect(pagina.querySelector<HTMLInputElement>('input[name="hora_inicio_visita"]')!.value).toBe('08:00');
    expect(pagina.querySelector<HTMLInputElement>('input[name="hora_fin_visita"]')!.value).toBe('15:30');
    expect(pagina.querySelector('.configuracion-vigente .campo__error')).toBeNull();
  });

  it('muestra cada error 400 del horario junto a su campo, tal como lo devuelve el backend', async () => {
    const fijar = vi
      .fn()
      .mockReturnValueOnce(
        throwError(() => ({
          mensaje: 'Revisa los campos marcados.',
          campos: { hora_fin_visita: 'El fin del horario debe ser posterior al inicio.' },
        })),
      )
      .mockReturnValueOnce(
        throwError(() => ({ mensaje: 'Revisa los campos marcados.', campos: { hora_inicio_visita: 'Usa el formato HH:MM.' } })),
      );
    const { fixture, pagina } = await renderizar({ actualizarConfiguracion: fijar });
    escribir(pagina, 'hora_inicio_visita', '16:00');
    escribir(pagina, 'hora_fin_visita', '07:30');
    await (boton(pagina, 'Guardar').click(), fixture.whenStable());
    expect(fijar).toHaveBeenCalledWith({ ...vigentes, hora_inicio_visita: '16:00', hora_fin_visita: '07:30' });
    expect(errorDeCampo(pagina, 'hora_fin_visita')).toBe('El fin del horario debe ser posterior al inicio.');
    expect(errorDeCampo(pagina, 'hora_inicio_visita')).toBeNull();
    expect(errorDeCampo(pagina, 'dias_habiles')).toBeNull();
    await (boton(pagina, 'Guardar').click(), fixture.whenStable());
    expect(errorDeCampo(pagina, 'hora_inicio_visita')).toBe('Usa el formato HH:MM.');
    expect(errorDeCampo(pagina, 'hora_fin_visita')).toBeNull();
    expect(textos(pagina, '.configuracion-vigente .campo__error')).toEqual(['Usa el formato HH:MM.']);
  });

  it('fija la velocidad segura y el margen junto a los demás campos y muestra la configuración que queda', async () => {
    const { fixture, pagina, repositorio } = await renderizar();
    escribir(pagina, 'velocidad_segura_kmh', '45');
    escribir(pagina, 'margen_contratiempos_pct', '20');
    await (boton(pagina, 'Guardar').click(), fixture.whenStable());
    expect(repositorio.actualizarConfiguracion).toHaveBeenCalledWith({ ...vigentes, velocidad_segura_kmh: 45, margen_contratiempos_pct: 20 });
    expect(pagina.querySelector<HTMLInputElement>('input[name="velocidad_segura_kmh"]')!.value).toBe('45');
    expect(pagina.querySelector<HTMLInputElement>('input[name="margen_contratiempos_pct"]')!.value).toBe('20');
    expect(pagina.querySelector('.configuracion-vigente .campo__error')).toBeNull();
  });

  it('con la velocidad o el margen vacíos manda null para que el backend los rechace, sin guardar 0', async () => {
    const margen = 'El margen de contratiempos debe ser un entero entre 0 y 100 %.';
    const fijar = vi.fn().mockReturnValue(throwError(() => ({ mensaje: 'Revisa los campos marcados.', campos: { margen_contratiempos_pct: margen } })));
    const { fixture, pagina } = await renderizar({ actualizarConfiguracion: fijar });
    escribir(pagina, 'margen_contratiempos_pct', '');
    await (boton(pagina, 'Guardar').click(), fixture.whenStable());
    expect(fijar).toHaveBeenCalledWith({ ...vigentes, margen_contratiempos_pct: null });
    expect(errorDeCampo(pagina, 'margen_contratiempos_pct')).toBe(margen);
    escribir(pagina, 'margen_contratiempos_pct', '15');
    escribir(pagina, 'velocidad_segura_kmh', '');
    await (boton(pagina, 'Guardar').click(), fixture.whenStable());
    expect(fijar).toHaveBeenLastCalledWith({ ...vigentes, velocidad_segura_kmh: null });
  });

  it('muestra cada error 400 de la velocidad segura y el margen junto a su campo, tal como lo devuelve el backend', async () => {
    const velocidad = 'La velocidad segura debe ser un entero entre 10 y 120 km/h.';
    const margen = 'El margen de contratiempos debe ser un entero entre 0 y 100 %.';
    const fijar = vi
      .fn()
      .mockReturnValueOnce(throwError(() => ({ mensaje: 'Revisa los campos marcados.', campos: { velocidad_segura_kmh: velocidad } })))
      .mockReturnValueOnce(throwError(() => ({ mensaje: 'Revisa los campos marcados.', campos: { margen_contratiempos_pct: margen } })));
    const { fixture, pagina } = await renderizar({ actualizarConfiguracion: fijar });
    escribir(pagina, 'velocidad_segura_kmh', '121');
    await (boton(pagina, 'Guardar').click(), fixture.whenStable());
    expect(fijar).toHaveBeenCalledWith({ ...vigentes, velocidad_segura_kmh: 121 });
    expect(errorDeCampo(pagina, 'velocidad_segura_kmh')).toBe(velocidad);
    expect(errorDeCampo(pagina, 'margen_contratiempos_pct')).toBeNull();
    expect(errorDeCampo(pagina, 'dias_habiles')).toBeNull();
    escribir(pagina, 'velocidad_segura_kmh', '60');
    escribir(pagina, 'margen_contratiempos_pct', '101');
    await (boton(pagina, 'Guardar').click(), fixture.whenStable());
    expect(fijar).toHaveBeenLastCalledWith({ ...vigentes, margen_contratiempos_pct: 101 });
    expect(errorDeCampo(pagina, 'margen_contratiempos_pct')).toBe(margen);
    expect(textos(pagina, '.configuracion-vigente .campo__error')).toEqual([margen]);
  });

  it('muestra bajo los días hábiles el motivo de un rechazo sin campos', async () => {
    const { fixture, pagina } = await renderizar({
      actualizarConfiguracion: vi.fn(() =>
        throwError(() => ({ mensaje: 'Tu perfil no tiene acceso a esta sección.', campos: {} })),
      ),
    });
    await (boton(pagina, 'Guardar').click(), fixture.whenStable());
    expect(errorDeCampo(pagina, 'dias_habiles')).toBe('Tu perfil no tiene acceso a esta sección.');
    expect(textos(pagina, '.configuracion-vigente .campo__error')).toEqual(['Tu perfil no tiene acceso a esta sección.']);
  });
});
