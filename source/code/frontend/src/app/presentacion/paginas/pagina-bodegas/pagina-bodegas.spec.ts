import { Component, input, output } from '@angular/core';
import { ComponentFixture, TestBed } from '@angular/core/testing';
import { By } from '@angular/platform-browser';
import { Router, provideRouter } from '@angular/router';
import { Observable, firstValueFrom, of, throwError } from 'rxjs';
import { RepositorioBodegas } from '../../../aplicacion/repositorio-bodegas';
import { RepositorioSesion } from '../../../aplicacion/repositorio-sesion';
import { ServicioSesion } from '../../../aplicacion/servicio-sesion';
import { Bodega, Coordenadas, VerificacionBodega } from '../../../dominio/bodega';
import { Usuario } from '../../../dominio/sesion';
import { MapaBodega } from '../../organismos/mapa-bodega/mapa-bodega';
import { PaginaBodegas } from './pagina-bodegas';

@Component({ selector: 'app-mapa-bodega', template: '' })
class MapaFalso {
  readonly bodegas = input<Bodega[]>([]);
  readonly ubicacion = input<Coordenadas | null>(null);
  readonly mover = output<Coordenadas>();
}

const usuario: Usuario = { identificador: 'logistica@alimentosandinos.ec', nombre: 'Alimentos Andinos', rol: 'proveedor' };

const conectada: VerificacionBodega = { dentro_imbabura: true, distancia_red_m: 12, conectada: true };

const central: Bodega = {
  id: 3,
  nombre: 'Bodega Central Ibarra',
  latitud: 0.3517,
  longitud: -78.1222,
  hora_salida: '07:00',
  principal: true,
};

const norte: Bodega = { id: 4, nombre: 'Bodega Norte', latitud: 0.4, longitud: -78.15, hora_salida: '06:30', principal: false };

interface Repositorio {
  listar: () => Observable<Bodega[]>;
  crear: (datos: unknown) => Observable<Bodega>;
  actualizar: (id: number, datos: unknown) => Observable<Bodega>;
  eliminar: (id: number) => Observable<void>;
  marcarPrincipal: (id: number) => Observable<Bodega>;
  verificar: (coordenadas: Coordenadas) => Observable<VerificacionBodega>;
}

/** Renderiza la página con las bodegas iniciales y el repositorio indicado. */
async function renderizar(bodegas: Bodega[], repositorio: Partial<Repositorio> = {}) {
  const completo: Repositorio = {
    listar: vi.fn(() => of(bodegas)),
    crear: vi.fn(() => of(central)),
    actualizar: vi.fn(() => of(central)),
    eliminar: vi.fn(() => of(undefined)),
    marcarPrincipal: vi.fn(() => of(norte)),
    verificar: vi.fn(() => of(conectada)),
    ...repositorio,
  };
  TestBed.configureTestingModule({
    imports: [PaginaBodegas],
    providers: [
      provideRouter([]),
      { provide: RepositorioBodegas, useValue: completo },
      { provide: RepositorioSesion, useValue: { consultar: () => of(usuario), salir: () => of(undefined) } },
    ],
  });
  TestBed.overrideComponent(PaginaBodegas, { remove: { imports: [MapaBodega] }, add: { imports: [MapaFalso] } });
  await firstValueFrom(TestBed.inject(ServicioSesion).comprobar());
  const navegar = vi.spyOn(TestBed.inject(Router), 'navigateByUrl').mockResolvedValue(true);
  const fixture = TestBed.createComponent(PaginaBodegas);
  await fixture.whenStable();
  return { fixture, pagina: fixture.nativeElement as HTMLElement, repositorio: completo, navegar };
}

/** Espera a que pase la pausa de la verificación en vivo y se actualice la vista. */
async function esperarVerificacion(fixture: ComponentFixture<PaginaBodegas>): Promise<void> {
  await new Promise((listo) => setTimeout(listo, 350));
  await fixture.whenStable();
}

/** Mapa falso que recibe el pin de la página. */
function mapa(fixture: ComponentFixture<PaginaBodegas>): MapaFalso {
  return fixture.debugElement.query(By.directive(MapaFalso)).componentInstance;
}

/** Botón de la página cuyo texto es el indicado. */
function boton(pagina: HTMLElement, texto: string): HTMLButtonElement {
  return [...pagina.querySelectorAll<HTMLButtonElement>('button')].find((b) => b.textContent!.trim() === texto)!;
}

/** Escribe un valor en el campo del formulario de la bodega. */
function escribir(pagina: HTMLElement, campo: 'nombre' | 'hora_salida', valor: string): void {
  const entrada = pagina.querySelector<HTMLInputElement>(`input[name="bodega.${campo}"]`)!;
  entrada.value = valor;
  entrada.dispatchEvent(new Event('input'));
}

/** Pulsa un botón por su texto y espera a que la vista se actualice. */
async function pulsar(fixture: ComponentFixture<PaginaBodegas>, texto: string): Promise<void> {
  boton(fixture.nativeElement, texto).click();
  await fixture.whenStable();
}

describe('PaginaBodegas', () => {
  afterEach(() => Reflect.deleteProperty(navigator, 'geolocation'));

  it('sin bodegas muestra la tarjeta de configuración inicial con el pin en Ibarra', async () => {
    const { fixture, pagina } = await renderizar([]);
    const texto = pagina.textContent!;
    expect(texto).toContain('Paso 1 de 2 · Configuración inicial');
    expect(texto).toContain('¿Dónde está tu bodega?');
    expect(texto).toContain('Hora de salida de los vehículos');
    expect(texto).toContain('0.35170, -78.12220');
    expect(boton(pagina, 'Usar mi ubicación')).toBeDefined();
    expect(pagina.querySelector('.indicador-pasos')?.textContent).toContain('Ubicar bodega');
    expect(pagina.querySelector('.indicador-pasos__paso[aria-disabled="true"]')?.textContent).toContain('Registrar flota');
    expect(mapa(fixture).ubicacion()).toEqual({ latitud: 0.3517, longitud: -78.1222 });
  });

  it('verifica el pin en vivo una sola vez tras dejar de moverlo y muestra el aviso verde', async () => {
    const { fixture, pagina, repositorio } = await renderizar([]);
    mapa(fixture).mover.emit({ latitud: 0.36, longitud: -78.13 });
    mapa(fixture).mover.emit({ latitud: 0.37, longitud: -78.14 });
    await esperarVerificacion(fixture);
    expect(repositorio.verificar).toHaveBeenCalledTimes(1);
    expect(repositorio.verificar).toHaveBeenCalledWith({ latitud: 0.37, longitud: -78.14 });
    expect(pagina.textContent).toContain('0.37000, -78.14000');
    const aviso = pagina.querySelector('.aviso-verificacion')!;
    expect(aviso.classList).toContain('valida');
    expect(aviso.textContent!.trim()).toBe('Punto conectado a la red vial (OSRM) a 12 m. Dentro de Imbabura.');
  });

  it('muestra el motivo en rojo y deshabilita "Confirmar bodega" si la verificación falla', async () => {
    const { fixture, pagina, repositorio } = await renderizar([], {
      verificar: vi.fn(() => of({ dentro_imbabura: false, distancia_red_m: 15, conectada: true })),
    });
    await esperarVerificacion(fixture);
    const aviso = pagina.querySelector('.aviso-verificacion')!;
    expect(aviso.classList).toContain('invalida');
    expect(aviso.textContent!.trim()).toBe('La bodega debe estar dentro de Imbabura.');
    expect(boton(pagina, 'Confirmar bodega').disabled).toBe(true);
    escribir(pagina, 'nombre', 'Bodega Central Ibarra');
    pagina.querySelector('form')!.dispatchEvent(new Event('submit', { cancelable: true }));
    await fixture.whenStable();
    expect(repositorio.crear).not.toHaveBeenCalled();
  });

  it('muestra el error de la verificación y no deja confirmar', async () => {
    const { fixture, pagina } = await renderizar([], {
      verificar: vi.fn(() => throwError(() => ({ mensaje: 'OSRM no responde', campos: {} }))),
    });
    await esperarVerificacion(fixture);
    expect(pagina.querySelector('.aviso-verificacion.invalida')?.textContent).toContain('OSRM no responde');
    expect(boton(pagina, 'Confirmar bodega').disabled).toBe(true);
  });

  it('confirma la primera bodega con nombre, hora y coordenadas, y lleva a /rutas', async () => {
    const { fixture, pagina, repositorio, navegar } = await renderizar([]);
    mapa(fixture).mover.emit({ latitud: 0.351712345, longitud: -78.122298765 });
    escribir(pagina, 'nombre', 'Bodega Central Ibarra');
    escribir(pagina, 'hora_salida', '06:30');
    await esperarVerificacion(fixture);
    await pulsar(fixture, 'Confirmar bodega');
    expect(repositorio.crear).toHaveBeenCalledWith({
      nombre: 'Bodega Central Ibarra',
      hora_salida: '06:30',
      latitud: 0.351712,
      longitud: -78.122299,
    });
    expect(navegar).toHaveBeenCalledWith('/rutas');
  });

  it('valida nombre y hora de salida sin llamar al backend', async () => {
    const { fixture, pagina, repositorio } = await renderizar([]);
    escribir(pagina, 'hora_salida', '16:00');
    await esperarVerificacion(fixture);
    await pulsar(fixture, 'Confirmar bodega');
    expect(repositorio.crear).not.toHaveBeenCalled();
    expect([...pagina.querySelectorAll('.campo__error')].map((error) => error.textContent!.trim())).toEqual([
      'Escribe el nombre de la bodega.',
      'La hora de salida debe ser anterior a las 16:00.',
    ]);
  });

  it('muestra el error del backend al confirmar sin navegar', async () => {
    const { fixture, pagina, navegar } = await renderizar([], {
      crear: vi.fn(() =>
        throwError(() => ({ mensaje: 'El punto está a más de 500 m de una vía. Acércalo a una calle.', campos: {} })),
      ),
    });
    escribir(pagina, 'nombre', 'Bodega Central Ibarra');
    await esperarVerificacion(fixture);
    await pulsar(fixture, 'Confirmar bodega');
    expect(pagina.querySelector('form .mensaje-error')?.textContent).toContain(
      'El punto está a más de 500 m de una vía. Acércalo a una calle.',
    );
    expect(navegar).not.toHaveBeenCalled();
  });

  it('"Usar mi ubicación" mueve el pin a la posición del navegador y la verifica', async () => {
    const getCurrentPosition = vi.fn((exito: PositionCallback) =>
      exito({ coords: { latitude: 0.2345, longitude: -78.2611 } } as GeolocationPosition),
    );
    Object.defineProperty(navigator, 'geolocation', { value: { getCurrentPosition }, configurable: true });
    const { fixture, repositorio } = await renderizar([]);
    await pulsar(fixture, 'Usar mi ubicación');
    await esperarVerificacion(fixture);
    expect(mapa(fixture).ubicacion()).toEqual({ latitud: 0.2345, longitud: -78.2611 });
    expect(repositorio.verificar).toHaveBeenLastCalledWith({ latitud: 0.2345, longitud: -78.2611 });
  });

  it('con bodegas las lista con la principal marcada y sin la configuración inicial', async () => {
    const { fixture, pagina } = await renderizar([central, norte]);
    const filas = [...pagina.querySelectorAll('.fila-bodega')].map((fila) => fila.textContent!);
    expect(filas.length).toBe(2);
    expect(filas[0]).toContain('Bodega Central Ibarra');
    expect(filas[0]).toContain('Principal');
    expect(filas[0]).toContain('Sale a las 07:00');
    expect(filas[1]).toContain('Bodega Norte');
    expect(filas[1]).not.toContain('Principal');
    expect(pagina.textContent).not.toContain('Paso 1 de 2');
    expect(mapa(fixture).bodegas()).toEqual([central, norte]);
    expect(mapa(fixture).ubicacion()).toBeNull();
  });

  it('marca otra bodega como principal y recarga la lista', async () => {
    const { fixture, repositorio } = await renderizar([central, norte]);
    await pulsar(fixture, 'Marcar como principal');
    expect(repositorio.marcarPrincipal).toHaveBeenCalledWith(4);
    expect(repositorio.listar).toHaveBeenCalledTimes(2);
  });

  it('pide confirmación antes de eliminar', async () => {
    const { fixture, pagina, repositorio } = await renderizar([central, norte]);
    boton(pagina.querySelectorAll<HTMLElement>('.fila-bodega')[1], 'Eliminar').click();
    await fixture.whenStable();
    expect(repositorio.eliminar).not.toHaveBeenCalled();
    expect(pagina.querySelector('.fila-bodega__confirmacion')?.textContent).toContain('¿Eliminar Bodega Norte?');
    await pulsar(fixture, 'Cancelar');
    expect(pagina.querySelector('.fila-bodega__confirmacion')).toBeNull();
    boton(pagina.querySelectorAll<HTMLElement>('.fila-bodega')[1], 'Eliminar').click();
    await fixture.whenStable();
    await pulsar(fixture, 'Sí, eliminar');
    expect(repositorio.eliminar).toHaveBeenCalledWith(4);
    expect(repositorio.listar).toHaveBeenCalledTimes(2);
  });

  it('edita una bodega moviendo el pin, el nombre y la hora, y vuelve a la lista', async () => {
    const { fixture, pagina, repositorio, navegar } = await renderizar([central, norte]);
    boton(pagina.querySelectorAll<HTMLElement>('.fila-bodega')[1], 'Editar').click();
    await fixture.whenStable();
    expect(pagina.querySelector<HTMLInputElement>('input[name="bodega.nombre"]')!.value).toBe('Bodega Norte');
    expect(pagina.querySelector<HTMLInputElement>('input[name="bodega.hora_salida"]')!.value).toBe('06:30');
    expect(mapa(fixture).ubicacion()).toEqual({ latitud: 0.4, longitud: -78.15 });
    mapa(fixture).mover.emit({ latitud: 0.41, longitud: -78.16 });
    escribir(pagina, 'nombre', 'Bodega Norte Otavalo');
    escribir(pagina, 'hora_salida', '06:00');
    await esperarVerificacion(fixture);
    await pulsar(fixture, 'Guardar cambios');
    expect(repositorio.actualizar).toHaveBeenCalledWith(4, {
      nombre: 'Bodega Norte Otavalo',
      hora_salida: '06:00',
      latitud: 0.41,
      longitud: -78.16,
    });
    expect(repositorio.listar).toHaveBeenCalledTimes(2);
    expect(pagina.querySelector('form')).toBeNull();
    expect(navegar).not.toHaveBeenCalled();
  });

  it('agrega otra bodega y vuelve a la lista sin ir a /rutas', async () => {
    const { fixture, pagina, repositorio, navegar } = await renderizar([central]);
    await pulsar(fixture, 'Agregar bodega');
    escribir(pagina, 'nombre', 'Bodega Sur');
    await esperarVerificacion(fixture);
    await pulsar(fixture, 'Confirmar bodega');
    expect(repositorio.crear).toHaveBeenCalledWith(expect.objectContaining({ nombre: 'Bodega Sur', hora_salida: '07:00' }));
    expect(repositorio.listar).toHaveBeenCalledTimes(2);
    expect(navegar).not.toHaveBeenCalled();
  });
});
