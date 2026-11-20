import { Component, input } from '@angular/core';
import { ComponentFixture, TestBed } from '@angular/core/testing';
import { By } from '@angular/platform-browser';
import { Router, provideRouter } from '@angular/router';
import { Observable, Subject, firstValueFrom, of, throwError } from 'rxjs';
import { RepositorioBodegas } from '../../../aplicacion/repositorio-bodegas';
import { RepositorioCiclo } from '../../../aplicacion/repositorio-ciclo';
import { Ciclo, RespuestaEntrega } from '../../../dominio/ciclo';
import { RepositorioConfiguracion } from '../../../aplicacion/repositorio-configuracion';
import { Configuracion } from '../../../dominio/configuracion';
import { RepositorioEjecuciones } from '../../../aplicacion/repositorio-ejecuciones';
import { Bodega, BodegaEjecucion } from '../../../dominio/bodega';
import { RepositorioSesion } from '../../../aplicacion/repositorio-sesion';
import { ServicioSesion } from '../../../aplicacion/servicio-sesion';
import { Usuario } from '../../../dominio/sesion';
import { RepositorioVias } from '../../../aplicacion/repositorio-vias';
import { Corredor, EstadoVias } from '../../../dominio/via';
import { Ejecucion, GeometriaRuta, Ruta } from '../../../dominio/ejecucion';
import { RepositorioVehiculos } from '../../../aplicacion/repositorio-vehiculos';
import { Vehiculo, VehiculoEjecucion } from '../../../dominio/vehiculo';
import { MapaRutas } from '../../organismos/mapa-rutas/mapa-rutas';
import { PaginaRutas } from './pagina-rutas';

@Component({ selector: 'app-mapa-rutas', template: '' })
class MapaFalso {
  readonly rutas = input<Ruta[]>([]);
  readonly geometrias = input<GeometriaRuta[]>([]);
  readonly seleccionada = input<number | null>(null);
  readonly corredores = input<Corredor[]>([]);
  readonly bodega = input<BodegaEjecucion | null>(null);
}

/** Crea una ruta de prueba con una parada por escuela indicada, cada una con los kits dados. */
function ruta(numero: number, dia: number, vehiculo: number, escuelas: string[], kits = 500): Ruta {
  return {
    numero,
    dia,
    vehiculo,
    salida: `07:0${numero}`,
    distancia_km: 10 * numero + 0.25,
    carga: kits * escuelas.length,
    paradas: escuelas.map((amie, indice) => ({
      amie,
      nombre: `UE ${amie}`,
      latitud: 0.3 + indice / 100,
      longitud: -78.1,
      fin_servicio: `07:${10 + indice}`,
      kits,
      entregados: null,
    })),
  };
}

const ejecucion: Ejecucion = {
  id: 7,
  factible: true,
  incumplimientos: [],
  distancia_total_km: 1234.567,
  duracion_s: 29.5,
  parametros: { dias_habiles: 10, hormigas: 20, iteraciones: 150, semilla: 0, vehiculos: 3, capacidad_camion: 15000 },
  rutas: [
    ruta(1, 1, 1, ['10H00001', '10H00002']),
    ruta(2, 1, 2, ['10H00003']),
    ruta(3, 2, 1, ['10H00004', '10H00005', '10H00006']),
  ],
  version_velocidades: '93a37a7e',
  vias: [
    { id: 'a', descripcion: 'IBARRA - IMBAYA - URCUQUI', estado: 'HABILITADA' },
    { id: 'b', descripcion: 'QUIROGA -OTAVALO', estado: 'CERRADA' },
  ],
  bodega: null,
  pendientes: [],
  pospuestas: [],
  flota: [],
  ciclo: 1,
};

/** Ciclo de prueba de las seis escuelas de la ejecución, de 500 kits cada una, con los kits entregados a las primeras. */
function cicloCon(entregados: number[] = [], numero = 1): Ciclo {
  const escuelas = [1, 2, 3, 4, 5, 6].map((i, indice) => {
    const entregado = entregados[indice];
    const faltan = Math.max(500 - (entregado ?? 0), 0);
    return { amie: `10H0000${i}`, nombre: `UE 10H0000${i}`, demanda: 500, entregados: entregado ?? 0, faltan, completa: entregado !== undefined && faltan === 0 };
  });
  return {
    id: numero,
    numero,
    iniciado_en: '2026-11-20T08:00:00+00:00',
    kits_total: 3000,
    kits_entregados: escuelas.reduce((total, escuela) => total + escuela.entregados, 0),
    escuelas_total: 6,
    escuelas_completas: escuelas.filter((escuela) => escuela.completa).length,
    escuelas,
  };
}

interface RepositorioCicloFalso {
  obtener: () => Observable<Ciclo>;
  iniciar: () => Observable<Ciclo>;
  registrarEntrega: (ejecucion: number, numero: number, orden: number, kits: number | null) => Observable<RespuestaEntrega>;
}

const configuracion: Configuracion = {
  dias_habiles: 15,
  hora_inicio_visita: '07:30',
  hora_fin_visita: '16:00',
  velocidad_segura_kmh: 60,
  margen_contratiempos_pct: 15,
  aco: { hormigas: 20, iteraciones: 150, alfa: 1, beta: 4, rho: 0.05, p_mejor: 0.05, semilla: 0 },
  comparacion: null,
};

/** Vehículo de prueba con la capacidad y la disponibilidad indicadas. */
function vehiculo(id: number, capacidad_kits: number, disponible = true): Vehiculo {
  return { id, nombre: `Vehículo ${id}`, tipo: 'Camión', placa: `IBA-12${id}0`, conductor: 'Luis Andrade', capacidad_kits, disponible };
}

const flotaEjecucion: VehiculoEjecucion[] = [
  { numero: 1, nombre: 'NHR', tipo: 'Camión', placa: 'IBA-1234', conductor: 'Luis Andrade', capacidad_kits: 15000 },
  { numero: 2, nombre: 'Furgón', tipo: 'Furgón', placa: 'IBA-5521', conductor: 'María Cuasquer', capacidad_kits: 9000 },
];

/** Crea un corredor de prueba con su estado oficial, si se da el forzado, y su provincia (Imbabura si no se da). */
function corredor(
  id: string,
  descripcion: string,
  forzado: Corredor['estado_forzado'] = null,
  provincia = 'IMBABURA',
): Corredor {
  return {
    id,
    descripcion,
    provincia,
    estado_oficial: 'HABILITADA',
    estado_forzado: forzado,
    estado_efectivo: forzado ?? 'HABILITADA',
    observaciones: 'SN',
    consultado_en: '2026-11-18T14:03:47+00:00',
    geometria: [[0.3, -78.2], [0.31, -78.25]],
  };
}

const vias: EstadoVias = {
  actualizado: true,
  aviso: null,
  antiguedad_s: 0,
  corredores: [corredor('a', 'IBARRA - IMBAYA - URCUQUI'), corredor('b', 'QUIROGA -OTAVALO', 'CERRADA')],
};

const usuario: Usuario = { identificador: 'logistica@alimentosandinos.ec', nombre: 'Alimentos Andinos', rol: 'proveedor' };

const especialista: Usuario = { identificador: 'ti@educacion.gob.ec', nombre: 'Ana Pérez', rol: 'especialista_ti' };

const bodegas: Bodega[] = [
  { id: 4, nombre: 'Bodega Norte', latitud: 0.4, longitud: -78.15, hora_salida: '06:30', principal: false },
  { id: 3, nombre: 'Bodega Central Ibarra', latitud: 0.3517, longitud: -78.1222, hora_salida: '07:00', principal: true },
];

const geometrias: GeometriaRuta[] = [{ numero: 1, coordenadas: [[0.3517, -78.1222], [0.3, -78.1]] }];

interface Repositorio {
  ejecutar: (parametros: unknown) => Observable<Ejecucion>;
  obtener: (id: number) => Observable<Ejecucion>;
  geometrias: (id: number) => Observable<GeometriaRuta[]>;
  consultar: () => Observable<EstadoVias>;
  forzar: (id: string, estado: string) => Observable<Corredor>;
  quitarForzado: (id: string) => Observable<Corredor>;
}

/** Renderiza la página con el repositorio indicado, el id de la ruta, el usuario y sus bodegas. */
async function renderizar(
  repositorio: Partial<Repositorio>,
  id?: string,
  sesionActual: {
    usuario?: Usuario;
    bodegas?: Bodega[];
    vehiculos?: Vehiculo[];
    configuracion?: () => Observable<Configuracion>;
    ciclos?: Partial<RepositorioCicloFalso>;
  } = {},
) {
  const ciclos: RepositorioCicloFalso = {
    obtener: vi.fn(() => of(cicloCon())),
    iniciar: vi.fn(() => of(cicloCon([], 2))),
    registrarEntrega: vi.fn((_e: number, _n: number, _o: number, kits: number | null) =>
      of({ entregados: kits ?? 0, ciclo: cicloCon([kits ?? 0]) }),
    ),
    ...sesionActual.ciclos,
  };
  const completo: Repositorio = {
    ejecutar: vi.fn(() => of(ejecucion)),
    obtener: vi.fn(() => of(ejecucion)),
    geometrias: vi.fn(() => of(geometrias)),
    consultar: vi.fn(() => of(vias)),
    forzar: vi.fn(() => of(vias.corredores[0])),
    quitarForzado: vi.fn(() => of(vias.corredores[1])),
    ...repositorio,
  };
  const sesion = { consultar: vi.fn(() => of(sesionActual.usuario ?? usuario)), salir: vi.fn(() => of(undefined)) };
  const listarBodegas = vi.fn(() => of(sesionActual.bodegas ?? []));
  const listarVehiculos = vi.fn(() => of(sesionActual.vehiculos ?? [vehiculo(1, 15000)]));
  const obtenerConfiguracion = vi.fn(sesionActual.configuracion ?? (() => of(configuracion)));
  TestBed.configureTestingModule({
    imports: [PaginaRutas],
    providers: [
      provideRouter([]),
      { provide: RepositorioEjecuciones, useValue: completo },
      { provide: RepositorioVias, useValue: completo },
      { provide: RepositorioSesion, useValue: sesion },
      { provide: RepositorioBodegas, useValue: { listar: listarBodegas } },
      { provide: RepositorioVehiculos, useValue: { listar: listarVehiculos } },
      { provide: RepositorioConfiguracion, useValue: { obtener: obtenerConfiguracion } },
      { provide: RepositorioCiclo, useValue: ciclos },
    ],
  });
  TestBed.overrideComponent(PaginaRutas, {
    remove: { imports: [MapaRutas] },
    add: { imports: [MapaFalso] },
  });
  await firstValueFrom(TestBed.inject(ServicioSesion).comprobar());
  const navegar = vi.spyOn(TestBed.inject(Router), 'navigate').mockResolvedValue(true);
  const navegarA = vi.spyOn(TestBed.inject(Router), 'navigateByUrl').mockResolvedValue(true);
  const fixture = TestBed.createComponent(PaginaRutas);
  if (id) fixture.componentRef.setInput('id', id);
  await fixture.whenStable();
  return {
    fixture,
    pagina: fixture.nativeElement as HTMLElement,
    repositorio: completo,
    navegar,
    navegarA,
    sesion,
    listarBodegas,
    listarVehiculos,
    obtenerConfiguracion,
    ciclos,
  };
}

/** Pulsa el botón cuyo texto es el indicado y espera a que la vista se actualice. */
async function pulsar(fixture: ComponentFixture<PaginaRutas>, texto: string): Promise<void> {
  [...(fixture.nativeElement as HTMLElement).querySelectorAll<HTMLButtonElement>('button')]
    .find((boton) => boton.textContent!.trim() === texto)!
    .click();
  await fixture.whenStable();
}

/** Escribe los kits en la entrada de la parada indicada (desde 0) de la ruta abierta y pulsa su "Guardar". */
async function registrar(fixture: ComponentFixture<PaginaRutas>, parada: number, kits: string): Promise<void> {
  const fila = (fixture.nativeElement as HTMLElement).querySelectorAll<HTMLElement>('.fila-parada')[parada];
  fila.querySelector<HTMLInputElement>('input[name="entregados"]')!.value = kits;
  fila.querySelector<HTMLButtonElement>('.fila-parada__guardar')!.click();
  await fixture.whenStable();
}

/** Abre el menú del avatar y entrega los textos de sus opciones. */
async function opcionesMenu(fixture: ComponentFixture<PaginaRutas>): Promise<HTMLButtonElement[]> {
  const pagina = fixture.nativeElement as HTMLElement;
  pagina.querySelector<HTMLButtonElement>('.menu-usuario__avatar')!.click();
  await fixture.whenStable();
  return [...pagina.querySelectorAll<HTMLButtonElement>('.menu-usuario__lista button')];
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
  it('ejecuta sin parámetros y navega a la ejecución creada', async () => {
    const { fixture, repositorio, navegar } = await renderizar({});
    await enviar(fixture);
    expect(repositorio.ejecutar).toHaveBeenCalledWith({});
    expect(navegar).toHaveBeenCalledWith(['/rutas', 7]);
  });

  it('no pide ni envía días hábiles, parámetros de ACO, vehículos ni capacidad del camión', async () => {
    const { fixture, pagina, repositorio } = await renderizar({}, undefined, { bodegas });
    expect(pagina.querySelectorAll('form.formulario-ejecucion input')).toHaveLength(0);
    expect(textos(pagina, '.campo__etiqueta')).toEqual(['Bodega de salida']);
    for (const ausente of ['Días hábiles', 'Hormigas', 'Iteraciones', 'Semilla', 'Capacidad del camión']) {
      expect(pagina.textContent).not.toContain(ausente);
    }
    await enviar(fixture);
    expect(repositorio.ejecutar).toHaveBeenCalledWith({ bodega: 3 });
  });

  it('muestra el ciclo con los días hábiles de la configuración vigente', async () => {
    const { pagina, obtenerConfiguracion } = await renderizar({});
    expect(obtenerConfiguracion).toHaveBeenCalledTimes(1);
    expect(pagina.querySelector('.formulario-ejecucion__ciclo')?.textContent?.trim()).toBe('Ciclo de 15 días hábiles');
  });

  it('muestra los días hábiles que fijó el especialista', async () => {
    const { pagina } = await renderizar({}, undefined, { configuracion: () => of({ ...configuracion, dias_habiles: 20 }) });
    expect(pagina.querySelector('.formulario-ejecucion__ciclo')?.textContent?.trim()).toBe('Ciclo de 20 días hábiles');
  });

  it('si no se puede consultar la configuración no muestra el ciclo y deja ejecutar', async () => {
    const { fixture, pagina, repositorio } = await renderizar({}, undefined, {
      configuracion: () => throwError(() => ({ mensaje: 'No se pudo conectar con el servidor.', campos: {} })),
    });
    expect(pagina.querySelector('.formulario-ejecucion__ciclo')).toBeNull();
    expect(pagina.querySelector('.mensaje-error')).toBeNull();
    await enviar(fixture);
    expect(repositorio.ejecutar).toHaveBeenCalledWith({});
  });

  it('muestra la flota disponible con un enlace a /flota', async () => {
    const { pagina, listarVehiculos } = await renderizar({}, undefined, {
      vehiculos: [vehiculo(1, 15000), vehiculo(2, 9000), vehiculo(3, 6500), vehiculo(4, 800, false)],
    });
    expect(listarVehiculos).toHaveBeenCalledTimes(1);
    const flota = pagina.querySelector('.formulario-ejecucion__flota')!;
    expect(flota.textContent).toContain('3 vehículos · 15.000 + 9.000 + 6.500 kits');
    expect(flota.querySelector('a')?.getAttribute('href')).toBe('/flota');
  });

  it('sin vehículos disponibles avisa con el mensaje del 409 y enlaza a /flota', async () => {
    const { pagina } = await renderizar({}, undefined, { vehiculos: [vehiculo(1, 15000, false)] });
    const flota = pagina.querySelector('.formulario-ejecucion__flota')!;
    expect(flota.textContent).toContain('Registra al menos un vehículo disponible antes de ejecutar.');
    expect(flota.textContent).not.toContain('kits');
    expect(flota.querySelector('a')?.getAttribute('href')).toBe('/flota');
  });

  it('muestra el 409 sin vehículos disponibles con un enlace a /flota', async () => {
    const { fixture, pagina } = await renderizar({
      ejecutar: vi.fn(() =>
        throwError(() => ({ mensaje: 'Registra al menos un vehículo disponible antes de ejecutar.', campos: {} })),
      ),
    });
    await enviar(fixture);
    const error = pagina.querySelector('.mensaje-error')!;
    expect(error.textContent).toContain('Registra al menos un vehículo disponible antes de ejecutar.');
    expect(error.querySelector('a')?.getAttribute('href')).toBe('/flota');
  });

  it('sin vehículos disponibles, el 409 al ejecutar no repite el aviso que ya muestra el formulario', async () => {
    const { fixture, pagina } = await renderizar(
      {
        ejecutar: vi.fn(() =>
          throwError(() => ({ mensaje: 'Registra al menos un vehículo disponible antes de ejecutar.', campos: {} })),
        ),
      },
      undefined,
      { vehiculos: [vehiculo(1, 15000, false)] },
    );
    await enviar(fixture);
    const texto = pagina.textContent ?? '';
    expect(texto.split('Registra al menos un vehículo disponible antes de ejecutar.')).toHaveLength(2);
    expect(pagina.querySelector('.mensaje-error')).toBeNull();
    expect(pagina.querySelectorAll('a[href="/flota"]')).toHaveLength(1);
  });

  it('el detalle de la ruta nombra el vehículo de la flota con su placa y conductor', async () => {
    const { fixture, pagina } = await renderizar({ obtener: () => of({ ...ejecucion, flota: flotaEjecucion }) }, '7');
    pagina.querySelectorAll<HTMLButtonElement>('.fila-ruta')[1].click();
    await fixture.whenStable();
    expect(pagina.querySelector('.panel-rutas__vehiculo')?.textContent?.trim()).toBe(
      'Vehículo 2 · IBA-5521 · Conductor: María Cuasquer',
    );
  });

  it('el detalle de una ruta sin flota guardada no nombra vehículo', async () => {
    const { fixture, pagina } = await renderizar({}, '7');
    pagina.querySelectorAll<HTMLButtonElement>('.fila-ruta')[1].click();
    await fixture.whenStable();
    expect(pagina.querySelector('.panel-rutas__vehiculo')).toBeNull();
    expect(pagina.querySelector('.panel-rutas')!.textContent).not.toContain('Conductor');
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

  it('muestra el error 400 de la bodega junto a su selector', async () => {
    const { fixture, pagina } = await renderizar(
      {
        ejecutar: vi.fn(() =>
          throwError(() => ({ mensaje: 'Revise los parámetros marcados.', campos: { bodega: 'No existe la bodega 3.' } })),
        ),
      },
      undefined,
      { bodegas },
    );
    await enviar(fixture);
    expect(pagina.querySelector('.mensaje-error')?.textContent).toContain('Revise los parámetros marcados.');
    expect(pagina.querySelector('select[name="bodega"]')?.closest('.campo')?.textContent).toContain('No existe la bodega 3.');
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

  it('el detalle de la ruta muestra su hora de salida de la bodega', async () => {
    const { fixture, pagina } = await renderizar({}, '7');
    pagina.querySelectorAll<HTMLButtonElement>('.fila-ruta')[2].click();
    await fixture.whenStable();
    expect(pagina.querySelector('.panel-rutas__salida')?.textContent?.trim()).toBe('Sale 07:03');
    pagina.querySelectorAll<HTMLButtonElement>('.fila-ruta')[0].click();
    await fixture.whenStable();
    expect(pagina.querySelector('.panel-rutas__salida')?.textContent?.trim()).toBe('Sale 07:01');
  });

  it('el detalle de una ruta anterior al horario no menciona la salida', async () => {
    const anterior: Ejecucion = { ...ejecucion, rutas: ejecucion.rutas.map((r) => ({ ...r, salida: null })) };
    const { fixture, pagina } = await renderizar({ obtener: () => of(anterior) }, '7');
    pagina.querySelectorAll<HTMLButtonElement>('.fila-ruta')[2].click();
    await fixture.whenStable();
    expect(pagina.querySelector('.panel-rutas__salida')).toBeNull();
    expect(pagina.querySelector('.panel-rutas')!.textContent).not.toContain('Sale');
    expect(pagina.textContent).not.toContain('null');
    expect(pagina.querySelector('.panel-rutas__carga')?.textContent?.trim()).toBe('Carga: 1.500 kits');
    expect(textos(pagina, '.fila-parada').length).toBe(3);
  });

  it('el detalle de la ruta muestra su carga y los kits de cada parada', async () => {
    const { fixture, pagina } = await renderizar({}, '7');
    pagina.querySelectorAll<HTMLButtonElement>('.fila-ruta')[2].click();
    await fixture.whenStable();
    expect(pagina.querySelector('.panel-rutas__carga')?.textContent?.trim()).toBe('Carga: 1.500 kits');
    expect(textos(pagina, '.fila-parada__kits')).toEqual(['500 kits', '500 kits', '500 kits']);
  });

  it('una escuela dividida aparece como parada en varias rutas con sus propios kits', async () => {
    const dividida = {
      ...ejecucion,
      rutas: [ruta(1, 1, 1, ['10H00009'], 15000), ruta(2, 1, 2, ['10H00009', '10H00001'], 2500)],
    };
    const { fixture, pagina } = await renderizar({ obtener: () => of(dividida) }, '7');
    pagina.querySelectorAll<HTMLButtonElement>('.fila-ruta')[0].click();
    await fixture.whenStable();
    expect(pagina.querySelector('.panel-rutas__carga')?.textContent?.trim()).toBe('Carga: 15.000 kits');
    expect(textos(pagina, '.fila-parada')[0]).toContain('10H00009');
    expect(textos(pagina, '.fila-parada__kits')).toEqual(['15.000 kits']);
    pagina.querySelectorAll<HTMLButtonElement>('.fila-ruta')[1].click();
    await fixture.whenStable();
    expect(pagina.querySelector('.panel-rutas__carga')?.textContent?.trim()).toBe('Carga: 5.000 kits');
    expect(textos(pagina, '.fila-parada')[0]).toContain('10H00009');
    expect(textos(pagina, '.fila-parada__kits')).toEqual(['2.500 kits', '2.500 kits']);
  });

  it('el resumen lista las escuelas pendientes con sus kits bajo el aviso', async () => {
    const pendientes = [
      { amie: '10H00009', nombre: 'UE Grande', kits_pendientes: 2500 },
      { amie: '10H00010', nombre: 'UE Lejana', kits_pendientes: 300 },
    ];
    const { pagina } = await renderizar({ obtener: () => of({ ...ejecucion, pendientes }) }, '7');
    const bloque = pagina.querySelector('.resumen-ejecucion__pendientes')!;
    expect(bloque.querySelector('.resumen-ejecucion__pendientes-titulo')?.textContent?.trim()).toBe(
      'Pendientes: 2 escuelas (2.800 kits)',
    );
    expect(bloque.querySelector('.resumen-ejecucion__pendientes-aviso')?.textContent?.trim()).toBe(
      'Considérala en los próximos días hasta completar la entrega',
    );
    const filas = textos(pagina, '.resumen-ejecucion__pendientes li');
    expect(filas.length).toBe(2);
    expect(filas[0]).toContain('UE Grande');
    expect(filas[0]).toContain('AMIE 10H00009');
    expect(filas[0]).toContain('2.500 kits pendientes');
    expect(filas[1]).toContain('UE Lejana');
    expect(filas[1]).toContain('AMIE 10H00010');
    expect(filas[1]).toContain('300 kits pendientes');
  });

  it('el resumen lista las escuelas pospuestas por vías cerradas con sus kits y los corredores que las aíslan', async () => {
    const cerrados = [
      { id: 'b', descripcion: 'COTACACHI- APUELA-GARCIA MORENO' },
      { id: 'c', descripcion: 'QUIROGA -OTAVALO' },
    ];
    const pospuestas = [
      { amie: '10H00046', nombre: 'UE Intag', kits: 1200, corredores: cerrados },
      { amie: '10H00047', nombre: 'UE Apuela', kits: 300, corredores: cerrados },
    ];
    const { pagina } = await renderizar({ obtener: () => of({ ...ejecucion, pospuestas }) }, '7');
    const bloque = pagina.querySelector('.resumen-ejecucion__pospuestas')!;
    expect(bloque.querySelector('.resumen-ejecucion__pospuestas-titulo')?.textContent?.trim()).toBe(
      'Pospuestas por vías cerradas: 2 escuelas (1.500 kits)',
    );
    expect(bloque.querySelector('.resumen-ejecucion__pospuestas-aviso')?.textContent?.trim()).toBe(
      'No tienen ruta posible hoy; entran en la próxima replanificación',
    );
    const filas = textos(pagina, '.resumen-ejecucion__pospuestas li');
    expect(filas.length).toBe(2);
    expect(filas[0]).toContain('UE Intag');
    expect(filas[0]).toContain('AMIE 10H00046 · 1.200 kits');
    expect(filas[0]).toContain('Cerradas: COTACACHI- APUELA-GARCIA MORENO, QUIROGA -OTAVALO');
    expect(filas[1]).toContain('UE Apuela');
    expect(filas[1]).toContain('AMIE 10H00047 · 300 kits');
    expect(pagina.querySelector('.resumen-ejecucion__pendientes')).toBeNull();
  });

  it('el resumen no muestra pospuestas cuando todas las escuelas tuvieron ruta', async () => {
    const { pagina } = await renderizar({}, '7');
    expect(pagina.querySelector('.resumen-ejecucion__pospuestas')).toBeNull();
    expect(pagina.querySelector('.resumen-ejecucion')!.textContent).not.toContain('Pospuestas');
  });

  it('el resumen no muestra pendientes cuando se entregó todo', async () => {
    const { pagina } = await renderizar({}, '7');
    expect(pagina.querySelector('.resumen-ejecucion')).not.toBeNull();
    expect(pagina.querySelector('.resumen-ejecucion__pendientes')).toBeNull();
    expect(pagina.querySelector('.resumen-ejecucion')!.textContent).not.toContain('Pendientes');
  });

  it('abre una ejecución anterior a la capacidad sin carga ni kits', async () => {
    const anterior: Ejecucion = {
      ...ejecucion,
      parametros: { ...ejecucion.parametros, capacidad_camion: null },
      rutas: ejecucion.rutas.map((r) => ({ ...r, carga: null, paradas: r.paradas.map((p) => ({ ...p, kits: null })) })),
      pendientes: [],
    };
    const { fixture, pagina } = await renderizar({ obtener: () => of(anterior) }, '7');
    pagina.querySelectorAll<HTMLButtonElement>('.fila-ruta')[2].click();
    await fixture.whenStable();
    expect(textos(pagina, '.fila-parada').length).toBe(3);
    expect(pagina.querySelector('.panel-rutas__carga')).toBeNull();
    expect(pagina.querySelector('.fila-parada__kits')).toBeNull();
    expect(pagina.querySelector('.resumen-ejecucion__pendientes')).toBeNull();
    expect(pagina.textContent).not.toContain('null');
    expect(pagina.querySelector('.panel-rutas')!.textContent).not.toContain('kits');
    expect(pagina.querySelector('.resumen-ejecucion')!.textContent).not.toContain('kits');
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

  it('lista los corredores con su estado efectivo, marca los forzados y los dibuja en el mapa', async () => {
    const { fixture, pagina } = await renderizar({});
    const filas = textos(pagina, '.fila-via');
    expect(filas.length).toBe(2);
    expect(filas[0]).toContain('IBARRA - IMBAYA - URCUQUI');
    expect(filas[0]).toContain('HABILITADA');
    expect(filas[0]).not.toContain('Forzado');
    expect(filas[1]).toContain('CERRADA');
    expect(filas[1]).toContain('Forzado');
    expect(pagina.querySelector('.panel-vias')?.textContent).toContain('Consulta del ECU 911');
    expect(pagina.querySelector('.panel-vias')?.textContent).toContain('se aplica en la próxima ejecución');
    expect(pagina.querySelector('.panel-vias__aviso')).toBeNull();
    expect(mapa(fixture).corredores()).toEqual(vias.corredores);
  });

  it('agrupa los corredores por provincia con cuántos están habilitados, parciales y cerrados, y sigue forzando', async () => {
    const porProvincia: EstadoVias = {
      ...vias,
      corredores: [
        corredor('c1', 'TULCAN - JULIO ANDRADE', 'CERRADA', 'CARCHI'),
        corredor('a', 'IBARRA - IMBAYA - URCUQUI'),
        corredor('c2', 'TULCAN - MALDONADO', 'PARCIALMENTE HABILITADA', 'CARCHI'),
        corredor('c3', 'SAN GABRIEL - EL ANGEL', null, 'CARCHI'),
      ],
    };
    const { fixture, pagina, repositorio } = await renderizar({ consultar: vi.fn(() => of(porProvincia)) });
    expect(textos(pagina, '.panel-vias__provincia')).toEqual([
      'IMBABURA · habilitadas 1 · parciales 0 · cerradas 0',
      'CARCHI · habilitadas 1 · parciales 1 · cerradas 1',
    ]);
    const listas = pagina.querySelectorAll('.panel-vias__lista');
    expect(listas).toHaveLength(2);
    expect(textos(listas[1] as HTMLElement, '.fila-via strong')).toEqual([
      'TULCAN - JULIO ANDRADE',
      'TULCAN - MALDONADO',
      'SAN GABRIEL - EL ANGEL',
    ]);
    const selector = listas[1].querySelector<HTMLSelectElement>('.fila-via select')!;
    selector.value = 'HABILITADA';
    selector.dispatchEvent(new Event('change'));
    await fixture.whenStable();
    expect(repositorio.forzar).toHaveBeenCalledWith('c1', 'HABILITADA');
  });

  it('avisa cuando el ECU 911 no respondió y se usa la última consulta guardada', async () => {
    const { pagina } = await renderizar({
      consultar: () => of({ ...vias, actualizado: false, aviso: 'ECU 911 no responde', antiguedad_s: 7200 }),
    });
    const aviso = pagina.querySelector('.panel-vias__aviso')!.textContent!;
    expect(aviso).toContain('ECU 911 no responde');
    expect(aviso).toContain('120 min');
  });

  it('fuerza un estado y quita el forzado, y después recarga las vías', async () => {
    const { fixture, pagina, repositorio } = await renderizar({});
    const selectores = pagina.querySelectorAll<HTMLSelectElement>('.fila-via select');
    selectores[0].value = 'CERRADA';
    selectores[0].dispatchEvent(new Event('change'));
    await fixture.whenStable();
    expect(repositorio.forzar).toHaveBeenCalledWith('a', 'CERRADA');
    expect(repositorio.consultar).toHaveBeenCalledTimes(2);
    selectores[1].value = '';
    selectores[1].dispatchEvent(new Event('change'));
    await fixture.whenStable();
    expect(repositorio.quitarForzado).toHaveBeenCalledWith('b');
    expect(repositorio.consultar).toHaveBeenCalledTimes(3);
  });

  it('muestra el error al forzar sin perder la lista', async () => {
    const { fixture, pagina } = await renderizar({
      forzar: () => throwError(() => ({ mensaje: 'Estado inválido: ABIERTA', campos: {} })),
    });
    const selector = pagina.querySelector<HTMLSelectElement>('.fila-via select')!;
    selector.value = 'CERRADA';
    selector.dispatchEvent(new Event('change'));
    await fixture.whenStable();
    expect(pagina.querySelector('.panel-vias')?.textContent).toContain('Estado inválido: ABIERTA');
    expect(pagina.querySelectorAll('.fila-via').length).toBe(2);
  });

  it('muestra las escuelas sin acceso y los corredores cerrados del 409', async () => {
    const { fixture, pagina } = await renderizar({
      ejecutar: vi.fn(() =>
        throwError(() => ({
          mensaje: 'Las vías cerradas dejan sin acceso por carretera a 1 escuela(s)',
          campos: {},
          escuelas_sin_acceso: [{ amie: '10H00046', nombre: 'UE Intag' }],
          corredores_cerrados: [{ id: 'b', descripcion: 'COTACACHI- APUELA-GARCIA MORENO' }],
        })),
      ),
    });
    await enviar(fixture);
    const error = pagina.querySelector('.mensaje-error')!.textContent!;
    expect(error).toContain('Las vías cerradas dejan sin acceso por carretera a 1 escuela(s)');
    expect(error).toContain('Escuelas sin acceso por carretera');
    expect(error).toContain('10H00046 · UE Intag');
    expect(error).toContain('Corredores cerrados');
    expect(error).toContain('COTACACHI- APUELA-GARCIA MORENO');
  });

  it('resume las vías que no estaban habilitadas cuando corrió la ejecución', async () => {
    const { pagina } = await renderizar({}, '7');
    const vias = textos(pagina, '.resumen-ejecucion__vias li');
    expect(vias).toEqual([expect.stringContaining('QUIROGA -OTAVALO')]);
    expect(vias[0]).toContain('CERRADA');
  });

  it('no lista vías en el resumen cuando todas estaban habilitadas', async () => {
    const { pagina } = await renderizar({ obtener: () => of({ ...ejecucion, vias: [ejecucion.vias[0]] }) }, '7');
    expect(pagina.querySelector('.resumen-ejecucion__vias')).toBeNull();
  });

  it('muestra el avatar con las iniciales y su menú con el usuario y "Cerrar sesión"', async () => {
    const { fixture, pagina } = await renderizar({});
    const avatar = pagina.querySelector<HTMLButtonElement>('.menu-usuario__avatar')!;
    expect(avatar.textContent!.trim()).toBe('AA');
    expect(pagina.querySelector('.menu-usuario__lista')).toBeNull();
    avatar.click();
    await fixture.whenStable();
    const menu = pagina.querySelector('.menu-usuario__lista')!.textContent!;
    expect(menu).toContain('Alimentos Andinos');
    expect(menu).toContain('logistica@alimentosandinos.ec');
    expect(menu).toContain('Proveedor');
    expect(menu).toContain('Cerrar sesión');
  });

  it('el proveedor elige la bodega de salida con la principal preseleccionada', async () => {
    const { fixture, pagina, repositorio } = await renderizar({}, undefined, { bodegas });
    const selector = pagina.querySelector<HTMLSelectElement>('select[name="bodega"]')!;
    expect(textos(pagina, 'select[name="bodega"] option')).toEqual([
      'Bodega Norte · sale 06:30',
      'Bodega Central Ibarra · sale 07:00 (principal)',
    ]);
    expect(selector.value).toBe('3');
    await enviar(fixture);
    expect(repositorio.ejecutar).toHaveBeenCalledWith({ bodega: 3 });
    selector.value = '4';
    selector.dispatchEvent(new Event('change'));
    await enviar(fixture);
    expect(repositorio.ejecutar).toHaveBeenLastCalledWith({ bodega: 4 });
  });

  it('muestra el 409 sin bodegas con un enlace a /bodegas', async () => {
    const { fixture, pagina } = await renderizar({
      ejecutar: vi.fn(() => throwError(() => ({ mensaje: 'Registra tu bodega antes de ejecutar.', campos: {} }))),
    });
    await enviar(fixture);
    const error = pagina.querySelector('.mensaje-error')!;
    expect(error.textContent).toContain('Registra tu bodega antes de ejecutar.');
    expect(error.querySelector('a')?.getAttribute('href')).toBe('/bodegas');
  });

  it('no deja ejecutar al especialista TI y explica por qué', async () => {
    const { pagina, listarBodegas, listarVehiculos, obtenerConfiguracion } = await renderizar({}, undefined, {
      usuario: especialista,
    });
    expect(listarVehiculos).not.toHaveBeenCalled();
    expect(obtenerConfiguracion).not.toHaveBeenCalled();
    expect(pagina.querySelector('form.formulario-ejecucion')).toBeNull();
    expect(pagina.querySelector('.aviso-rol')?.textContent).toContain('Solo el proveedor ejecuta rutas.');
    expect(listarBodegas).not.toHaveBeenCalled();
  });

  it('muestra en el mapa la bodega guardada en la ejecución', async () => {
    const guardada = { id: 3, nombre: 'Bodega Central Ibarra', latitud: 0.3517, longitud: -78.1222, hora_salida: '07:00' };
    const { fixture } = await renderizar({ obtener: () => of({ ...ejecucion, bodega: guardada }) }, '7');
    expect(mapa(fixture).bodega()).toEqual(guardada);
  });

  it('el resumen nombra la bodega usada y su hora de salida', async () => {
    const guardada = { id: 3, nombre: 'Bodega Otavalo Norte', latitud: 0.23, longitud: -78.26, hora_salida: '06:30' };
    const { pagina } = await renderizar({ obtener: () => of({ ...ejecucion, bodega: guardada }) }, '7');
    expect(pagina.querySelector('.resumen-ejecucion__salida')?.textContent?.trim()).toBe(
      'Salida 06:30 desde Bodega Otavalo Norte',
    );
  });

  it('el resumen no menciona la salida cuando la ejecución no tiene bodega', async () => {
    const { pagina } = await renderizar({}, '7');
    expect(pagina.querySelector('.resumen-ejecucion')).not.toBeNull();
    expect(pagina.querySelector('.resumen-ejecucion__salida')).toBeNull();
    expect(pagina.querySelector('.resumen-ejecucion')!.textContent).not.toContain('Salida');
  });

  it('ofrece "Mis bodegas" al proveedor y lleva a /bodegas', async () => {
    const { fixture, navegarA } = await renderizar({});
    const opcion = (await opcionesMenu(fixture)).find((boton) => boton.textContent!.trim() === 'Mis bodegas')!;
    opcion.click();
    expect(navegarA).toHaveBeenCalledWith('/bodegas');
  });

  it('ofrece "Flota" al proveedor junto a "Mis bodegas" y lleva a /flota', async () => {
    const { fixture, navegarA } = await renderizar({});
    const opciones = await opcionesMenu(fixture);
    expect(opciones.map((boton) => boton.textContent!.trim())).toEqual(['Mis bodegas', 'Flota', 'Cerrar sesión']);
    opciones[1].click();
    expect(navegarA).toHaveBeenCalledWith('/flota');
  });

  it('ofrece "Comparar algoritmos" al especialista TI en lugar de "Mis bodegas" y lleva a /comparacion', async () => {
    const { fixture, navegarA } = await renderizar({}, undefined, { usuario: especialista });
    const opciones = await opcionesMenu(fixture);
    expect(opciones.map((boton) => boton.textContent!.trim())).toEqual(['Comparar algoritmos', 'Cerrar sesión']);
    opciones[0].click();
    expect(navegarA).toHaveBeenCalledWith('/comparacion');
  });

  it('muestra el avance del ciclo y que la próxima ejecución planifica solo lo que falta', async () => {
    const { pagina, ciclos } = await renderizar({}, undefined, {
      ciclos: { obtener: vi.fn(() => of(cicloCon([500, 200]))) },
    });
    expect(ciclos.obtener).toHaveBeenCalledTimes(1);
    expect(pagina.querySelector('.panel-ciclo__avance')?.textContent?.trim()).toBe(
      'Ciclo 1 · 700 de 3.000 kits entregados · 1 de 6 escuelas completas',
    );
    expect(pagina.querySelector('.formulario-ejecucion__por-planificar')?.textContent?.trim()).toBe(
      'La próxima ejecución planifica solo lo que falta: 2.300 kits de 5 escuelas.',
    );
  });

  it('con todas las escuelas completas avisa que hay que iniciar un nuevo ciclo', async () => {
    const { pagina } = await renderizar({}, undefined, {
      ciclos: { obtener: vi.fn(() => of(cicloCon([500, 500, 500, 500, 500, 500]))) },
    });
    expect(pagina.querySelector('.formulario-ejecucion__por-planificar')?.textContent?.trim()).toBe(
      'Todas las escuelas tienen sus kits entregados; inicia un nuevo ciclo para volver a planificar.',
    );
  });

  it('pide confirmación antes de iniciar un nuevo ciclo y muestra el ciclo nuevo', async () => {
    const { fixture, pagina, ciclos } = await renderizar({}, undefined, {
      ciclos: { obtener: vi.fn(() => of(cicloCon([500]))) },
    });
    await pulsar(fixture, 'Iniciar nuevo ciclo');
    expect(ciclos.iniciar).not.toHaveBeenCalled();
    expect(pagina.querySelector('.panel-ciclo__confirmacion')?.textContent).toContain(
      '¿Iniciar un nuevo ciclo? La demanda vuelve a ser completa y las entregas registradas quedan como historial.',
    );
    await pulsar(fixture, 'Cancelar');
    expect(pagina.querySelector('.panel-ciclo__confirmacion')).toBeNull();
    await pulsar(fixture, 'Iniciar nuevo ciclo');
    await pulsar(fixture, 'Sí, iniciar');
    expect(ciclos.iniciar).toHaveBeenCalledTimes(1);
    expect(pagina.querySelector('.panel-ciclo__avance')?.textContent?.trim()).toBe(
      'Ciclo 2 · 0 de 3.000 kits entregados · 0 de 6 escuelas completas',
    );
  });

  it('muestra el error al iniciar un nuevo ciclo', async () => {
    const { fixture, pagina } = await renderizar({}, undefined, {
      ciclos: { iniciar: vi.fn(() => throwError(() => ({ mensaje: 'No se pudo conectar con el servidor.', campos: {} }))) },
    });
    await pulsar(fixture, 'Iniciar nuevo ciclo');
    await pulsar(fixture, 'Sí, iniciar');
    expect(pagina.querySelector('.panel-ciclo .campo__error')?.textContent?.trim()).toBe('No se pudo conectar con el servidor.');
  });

  it('registra los kits entregados de una parada y muestra lo entregado y lo que falta de la escuela', async () => {
    const { fixture, pagina, ciclos } = await renderizar({}, '7');
    pagina.querySelectorAll<HTMLButtonElement>('.fila-ruta')[0].click();
    await fixture.whenStable();
    expect(textos(pagina, '.fila-parada__avance')).toEqual(['Entregados 0 de 500 · faltan 500', 'Entregados 0 de 500 · faltan 500']);
    await registrar(fixture, 0, '300');
    expect(ciclos.registrarEntrega).toHaveBeenCalledWith(7, 1, 1, 300);
    expect(pagina.querySelectorAll<HTMLInputElement>('input[name="entregados"]')[0].value).toBe('300');
    expect(textos(pagina, '.fila-parada__avance')[0]).toBe('Entregados 300 de 500 · faltan 200');
    expect(pagina.querySelector('.panel-ciclo__avance')?.textContent).toContain('300 de 3.000 kits entregados');
    expect(textos(pagina, '.fila-parada__kits')).toEqual(['500 kits', '500 kits']);
  });

  it('envía null si la entrada de kits queda vacía y muestra el error del backend en esa parada', async () => {
    const mensaje = 'Los kits entregados deben ser un entero de 0 en adelante.';
    const { fixture, pagina, ciclos } = await renderizar({}, '7', {
      ciclos: { registrarEntrega: vi.fn(() => throwError(() => ({ mensaje: 'Revisa los campos marcados.', campos: { kits: mensaje } }))) },
    });
    pagina.querySelectorAll<HTMLButtonElement>('.fila-ruta')[0].click();
    await fixture.whenStable();
    await registrar(fixture, 1, '');
    expect(ciclos.registrarEntrega).toHaveBeenCalledWith(7, 1, 2, null);
    expect(textos(pagina, '.fila-parada__error')).toEqual([mensaje]);
    expect(pagina.querySelectorAll('.fila-parada')[1].querySelector('.fila-parada__error')).not.toBeNull();
    expect(textos(pagina, '.fila-parada__avance')[1]).toBe('Entregados 0 de 500 · faltan 500');
  });

  it('una ejecución de un ciclo anterior muestra lo entregado sin dejar editar', async () => {
    const anterior: Ejecucion = {
      ...ejecucion,
      rutas: [{ ...ejecucion.rutas[0], paradas: ejecucion.rutas[0].paradas.map((p, i) => ({ ...p, entregados: i ? null : 120 })) }],
    };
    const { fixture, pagina } = await renderizar({ obtener: () => of(anterior) }, '7', {
      ciclos: { obtener: vi.fn(() => of(cicloCon([], 2))) },
    });
    pagina.querySelectorAll<HTMLButtonElement>('.fila-ruta')[0].click();
    await fixture.whenStable();
    expect(pagina.querySelector('input[name="entregados"]')).toBeNull();
    expect(pagina.querySelector('.fila-parada__avance')).toBeNull();
    expect(textos(pagina, '.fila-parada__entregados')).toEqual(['Entregó 120 kits']);
    expect(pagina.querySelector('.panel-rutas__ciclo-anterior')?.textContent?.trim()).toBe(
      'Ejecución de un ciclo anterior: sus entregas quedan como historial.',
    );
  });

  it('el especialista TI no consulta el ciclo ni registra entregas', async () => {
    const { fixture, pagina, ciclos } = await renderizar({}, '7', { usuario: especialista });
    pagina.querySelectorAll<HTMLButtonElement>('.fila-ruta')[0].click();
    await fixture.whenStable();
    expect(ciclos.obtener).not.toHaveBeenCalled();
    expect(pagina.querySelector('.panel-ciclo')).toBeNull();
    expect(pagina.querySelector('input[name="entregados"]')).toBeNull();
    expect(textos(pagina, '.fila-parada').length).toBe(2);
  });

  it('cierra la sesión y lleva a /ingresar', async () => {
    const { fixture, pagina, sesion, navegarA } = await renderizar({});
    pagina.querySelector<HTMLButtonElement>('.menu-usuario__avatar')!.click();
    await fixture.whenStable();
    [...pagina.querySelectorAll<HTMLButtonElement>('.menu-usuario__lista button')]
      .find((boton) => boton.textContent!.trim() === 'Cerrar sesión')!
      .click();
    await fixture.whenStable();
    expect(sesion.salir).toHaveBeenCalledTimes(1);
    expect(navegarA).toHaveBeenCalledWith('/ingresar');
    expect(TestBed.inject(ServicioSesion).usuario()).toBeNull();
  });
});
