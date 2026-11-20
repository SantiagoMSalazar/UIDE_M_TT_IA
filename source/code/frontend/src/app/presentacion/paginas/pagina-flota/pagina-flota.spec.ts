import { ComponentFixture, TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { Observable, firstValueFrom, of, throwError } from 'rxjs';
import { RepositorioConfiguracion } from '../../../aplicacion/repositorio-configuracion';
import { RepositorioSesion } from '../../../aplicacion/repositorio-sesion';
import { RepositorioVehiculos } from '../../../aplicacion/repositorio-vehiculos';
import { ServicioSesion } from '../../../aplicacion/servicio-sesion';
import { Configuracion } from '../../../dominio/configuracion';
import { DatosVehiculo, Demanda, Vehiculo } from '../../../dominio/vehiculo';
import { Usuario } from '../../../dominio/sesion';
import { PaginaFlota } from './pagina-flota';

const usuario: Usuario = { identificador: 'logistica@alimentosandinos.ec', nombre: 'Alimentos Andinos', rol: 'proveedor' };

const nhr: Vehiculo = {
  id: 1,
  nombre: 'Vehículo 1',
  tipo: 'Camión',
  placa: 'IBA-1234',
  conductor: 'Luis Andrade',
  capacidad_kits: 15000,
  disponible: true,
};

const furgon: Vehiculo = {
  id: 2,
  nombre: 'Vehículo 2',
  tipo: 'Furgón',
  placa: 'IBA-5521',
  conductor: 'María Cuasquer',
  capacidad_kits: 9000,
  disponible: true,
};

const camioneta: Vehiculo = {
  id: 3,
  nombre: 'Vehículo 3',
  tipo: 'Camioneta',
  placa: 'IBC-0917',
  conductor: 'Rosa Pupiales',
  capacidad_kits: 6500,
  disponible: false,
};

const configuracion: Configuracion = {
  dias_habiles: 15,
  hora_inicio_visita: '07:30',
  hora_fin_visita: '16:00',
  velocidad_segura_kmh: 60,
  margen_contratiempos_pct: 15,
  aco: { hormigas: 20, iteraciones: 150, alfa: 1, beta: 4, rho: 0.05, p_mejor: 0.05, semilla: 0 },
  comparacion: null,
};

interface Repositorio {
  listar: () => Observable<Vehiculo[]>;
  crear: (datos: DatosVehiculo) => Observable<Vehiculo>;
  actualizar: (id: number, datos: DatosVehiculo) => Observable<Vehiculo>;
  eliminar: (id: number) => Observable<void>;
  demanda: () => Observable<Demanda>;
}

/** Renderiza la página con los vehículos iniciales, el repositorio indicado y la consulta de la configuración vigente. */
async function renderizar(
  vehiculos: Vehiculo[],
  repositorio: Partial<Repositorio> = {},
  obtenerConfiguracion: () => Observable<Configuracion> = () => of(configuracion),
) {
  const completo: Repositorio = {
    listar: vi.fn(() => of(vehiculos)),
    crear: vi.fn(() => of(nhr)),
    actualizar: vi.fn(() => of(nhr)),
    eliminar: vi.fn(() => of(undefined)),
    demanda: vi.fn(() => of({ instituciones: 229, kits: 99933 })),
    ...repositorio,
  };
  TestBed.configureTestingModule({
    imports: [PaginaFlota],
    providers: [
      provideRouter([]),
      { provide: RepositorioVehiculos, useValue: completo },
      { provide: RepositorioConfiguracion, useValue: { obtener: obtenerConfiguracion } },
      { provide: RepositorioSesion, useValue: { consultar: () => of(usuario), salir: () => of(undefined) } },
    ],
  });
  await firstValueFrom(TestBed.inject(ServicioSesion).comprobar());
  const fixture = TestBed.createComponent(PaginaFlota);
  await fixture.whenStable();
  return { fixture, pagina: fixture.nativeElement as HTMLElement, repositorio: completo };
}

/** Botón dentro del elemento cuyo texto es el indicado. */
function boton(elemento: Element, texto: string): HTMLButtonElement | undefined {
  return [...elemento.querySelectorAll<HTMLButtonElement>('button')].find((b) => b.textContent!.trim() === texto);
}

/** Pulsa un botón por su texto dentro del elemento y espera a que la vista se actualice. */
async function pulsar(fixture: ComponentFixture<PaginaFlota>, texto: string, elemento: Element = fixture.nativeElement): Promise<void> {
  boton(elemento, texto)!.click();
  await fixture.whenStable();
}

/** Tarjeta del vehículo en la posición indicada. */
function tarjeta(pagina: HTMLElement, indice: number): HTMLElement {
  return pagina.querySelectorAll<HTMLElement>('.tarjeta-vehiculo')[indice];
}

/** Escribe un valor en el campo del formulario del vehículo. */
function escribir(pagina: HTMLElement, campo: keyof DatosVehiculo, valor: string): void {
  const entrada = pagina.querySelector<HTMLInputElement | HTMLSelectElement>(`[name="vehiculo.${campo}"]`)!;
  entrada.value = valor;
  entrada.dispatchEvent(new Event('input'));
}

/** Llena el formulario del vehículo con los datos indicados. */
function llenar(pagina: HTMLElement, datos: Partial<Record<keyof DatosVehiculo, string>>): void {
  Object.entries(datos).forEach(([campo, valor]) => escribir(pagina, campo as keyof DatosVehiculo, valor!));
}

/** Envía el formulario del vehículo y espera a que la vista se actualice. */
async function enviar(fixture: ComponentFixture<PaginaFlota>): Promise<void> {
  (fixture.nativeElement as HTMLElement).querySelector('form')!.dispatchEvent(new Event('submit', { cancelable: true }));
  await fixture.whenStable();
}

/** Mensajes de error de los campos del formulario. */
function errores(pagina: HTMLElement): string[] {
  return [...pagina.querySelectorAll('.campo__error')].map((error) => error.textContent!.trim());
}

describe('PaginaFlota', () => {
  it('lista una tarjeta por vehículo con su descripción, estado y carga máxima en kits', async () => {
    const { pagina } = await renderizar([nhr, furgon, camioneta]);
    expect(pagina.querySelector('h1')?.textContent?.trim()).toBe('Tus vehículos');
    expect(pagina.querySelector('.sobretitulo')?.textContent?.trim()).toBe('Flota y capacidad');
    expect(pagina.querySelectorAll('.tarjeta-vehiculo').length).toBe(3);
    const primera = tarjeta(pagina, 0);
    expect(primera.querySelector('.tarjeta-vehiculo__nombre')?.textContent?.trim()).toBe('Vehículo 1');
    expect(primera.querySelector('.tarjeta-vehiculo__descripcion')?.textContent?.trim()).toBe(
      'Camión · IBA-1234 · Conductor: Luis Andrade',
    );
    expect(primera.querySelector('.tarjeta-vehiculo__estado')?.textContent?.trim()).toBe('Disponible');
    expect(primera.querySelector('.tarjeta-vehiculo__carga')?.textContent?.trim()).toBe('Carga máxima: 15.000 kits');
    expect(tarjeta(pagina, 2).querySelector('.tarjeta-vehiculo__estado')?.textContent?.trim()).toBe('No disponible');
    expect(pagina.querySelector('.panel-capacidad__capacidad')?.textContent?.trim()).toBe('24.000 kits por día');
    for (const ausente of ['Máx. instituciones por día', 'Hora de salida', 'Días disponibles', 'Solicitar re-optimización', 'kg']) {
      expect(pagina.textContent).not.toContain(ausente);
    }
  });

  it('agrega un vehículo con la placa en mayúsculas, recarga la lista y cierra el formulario', async () => {
    const { fixture, pagina, repositorio } = await renderizar([nhr]);
    await pulsar(fixture, 'Agregar vehículo');
    expect(pagina.querySelector<HTMLSelectElement>('[name="vehiculo.tipo"]')!.value).toBe('Camión');
    expect(pagina.querySelector<HTMLInputElement>('[name="vehiculo.disponible"]')!.checked).toBe(true);
    llenar(pagina, { nombre: 'Furgón azul', tipo: 'Furgón', placa: 'iba-777', conductor: 'María Cuasquer', capacidad_kits: '8000' });
    await enviar(fixture);
    expect(repositorio.crear).toHaveBeenCalledWith({
      nombre: 'Furgón azul',
      tipo: 'Furgón',
      placa: 'IBA-777',
      conductor: 'María Cuasquer',
      capacidad_kits: 8000,
      disponible: true,
    });
    expect(repositorio.listar).toHaveBeenCalledTimes(2);
    expect(pagina.querySelector('form')).toBeNull();
  });

  it('valida los campos sin llamar al backend y acepta los extremos de la capacidad', async () => {
    const { fixture, pagina, repositorio } = await renderizar([nhr]);
    await pulsar(fixture, 'Agregar vehículo');
    llenar(pagina, { placa: 'AB-12', capacidad_kits: '499' });
    await enviar(fixture);
    expect(repositorio.crear).not.toHaveBeenCalled();
    expect(errores(pagina)).toEqual([
      'El nombre debe tener entre 1 y 40 caracteres.',
      'La placa debe tener el formato ABC-1234 o ABC-123.',
      'El conductor debe tener entre 1 y 80 caracteres.',
      'La capacidad debe estar entre 500 y 50000 kits.',
    ]);
    llenar(pagina, { nombre: 'x'.repeat(41), placa: 'IBA-123', conductor: 'Luis', capacidad_kits: '50001' });
    await enviar(fixture);
    expect(repositorio.crear).not.toHaveBeenCalled();
    expect(errores(pagina)).toEqual(['El nombre debe tener entre 1 y 40 caracteres.', 'La capacidad debe estar entre 500 y 50000 kits.']);
    llenar(pagina, { nombre: 'x'.repeat(40), capacidad_kits: '500' });
    await enviar(fixture);
    expect(repositorio.crear).toHaveBeenCalledWith(expect.objectContaining({ placa: 'IBA-123', capacidad_kits: 500 }));
    await pulsar(fixture, 'Agregar vehículo');
    llenar(pagina, { nombre: 'Grande', placa: 'IBA-1235', conductor: 'Luis', capacidad_kits: '50000' });
    await enviar(fixture);
    expect(repositorio.crear).toHaveBeenLastCalledWith(expect.objectContaining({ capacidad_kits: 50000 }));
  });

  it('muestra el error del backend junto al campo sin cerrar el formulario', async () => {
    const { fixture, pagina, repositorio } = await renderizar([nhr], {
      crear: vi.fn(() =>
        throwError(() => ({ mensaje: 'Revisa los campos marcados.', campos: { placa: 'Ya tienes un vehículo con esa placa.' } })),
      ),
    });
    await pulsar(fixture, 'Agregar vehículo');
    llenar(pagina, { nombre: 'Otro', placa: 'IBA-1234', conductor: 'Luis', capacidad_kits: '9000' });
    await enviar(fixture);
    expect(pagina.querySelector('[name="vehiculo.placa"]')?.closest('.campo')?.textContent).toContain(
      'Ya tienes un vehículo con esa placa.',
    );
    expect(pagina.querySelector('form .mensaje-error')?.textContent).toContain('Revisa los campos marcados.');
    expect(repositorio.listar).toHaveBeenCalledTimes(1);
  });

  it('edita un vehículo con sus datos cargados y guarda al confirmar', async () => {
    const { fixture, pagina, repositorio } = await renderizar([nhr, furgon]);
    await pulsar(fixture, 'Editar', tarjeta(pagina, 1));
    expect(pagina.querySelector<HTMLInputElement>('[name="vehiculo.nombre"]')!.value).toBe('Vehículo 2');
    expect(pagina.querySelector<HTMLSelectElement>('[name="vehiculo.tipo"]')!.value).toBe('Furgón');
    expect(pagina.querySelector<HTMLInputElement>('[name="vehiculo.capacidad_kits"]')!.value).toBe('9000');
    escribir(pagina, 'capacidad_kits', '9500');
    await enviar(fixture);
    const { id, ...datos } = furgon;
    expect(repositorio.actualizar).toHaveBeenCalledWith(id, { ...datos, capacidad_kits: 9500 });
    expect(repositorio.listar).toHaveBeenCalledTimes(2);
    expect(pagina.querySelector('form')).toBeNull();
  });

  it('cambia la disponibilidad de un vehículo y recarga la lista', async () => {
    const { fixture, pagina, repositorio } = await renderizar([nhr, camioneta]);
    await pulsar(fixture, 'Marcar no disponible', tarjeta(pagina, 0));
    const { id, ...datos } = nhr;
    expect(repositorio.actualizar).toHaveBeenCalledWith(id, { ...datos, disponible: false });
    await pulsar(fixture, 'Marcar disponible', tarjeta(pagina, 1));
    const { id: otro, ...otros } = camioneta;
    expect(repositorio.actualizar).toHaveBeenLastCalledWith(otro, { ...otros, disponible: true });
    expect(repositorio.listar).toHaveBeenCalledTimes(3);
  });

  it('pide confirmación en línea antes de eliminar', async () => {
    const { fixture, pagina, repositorio } = await renderizar([nhr, furgon]);
    await pulsar(fixture, 'Eliminar', tarjeta(pagina, 1));
    expect(repositorio.eliminar).not.toHaveBeenCalled();
    expect(tarjeta(pagina, 1).querySelector('.tarjeta-vehiculo__confirmacion')?.textContent).toContain('¿Eliminar Vehículo 2?');
    await pulsar(fixture, 'Cancelar', tarjeta(pagina, 1));
    expect(pagina.querySelector('.tarjeta-vehiculo__confirmacion')).toBeNull();
    await pulsar(fixture, 'Eliminar', tarjeta(pagina, 1));
    await pulsar(fixture, 'Sí, eliminar', tarjeta(pagina, 1));
    expect(repositorio.eliminar).toHaveBeenCalledWith(2);
    expect(repositorio.listar).toHaveBeenCalledTimes(2);
  });

  it('muestra el motivo si falla un cambio de la lista', async () => {
    const { fixture, pagina } = await renderizar([nhr], {
      eliminar: vi.fn(() => throwError(() => ({ mensaje: 'No existe el vehículo 1.', campos: {} }))),
    });
    await pulsar(fixture, 'Eliminar', tarjeta(pagina, 0));
    await pulsar(fixture, 'Sí, eliminar', tarjeta(pagina, 0));
    expect(pagina.querySelector('.mensaje-error')?.textContent).toContain('No existe el vehículo 1.');
    expect(pagina.querySelectorAll('.tarjeta-vehiculo').length).toBe(1);
  });

  it('el panel compara la capacidad diaria con la demanda total que entrega el backend', async () => {
    const { pagina, repositorio } = await renderizar([nhr, furgon, camioneta]);
    expect(repositorio.demanda).toHaveBeenCalledTimes(1);
    expect(pagina.querySelector('.panel-capacidad__demanda')?.textContent?.trim()).toBe('99.933 kits pedidos');
    expect(pagina.querySelector('.panel-capacidad__dias')?.textContent?.replace(/\s+/g, ' ').trim()).toBe(
      'Días mínimos estimados: 5',
    );
    expect(pagina.querySelector('.panel-capacidad__aviso')).toBeNull();
  });

  it('el panel usa los días hábiles vigentes del ciclo para el subtítulo y el aviso', async () => {
    const { pagina } = await renderizar([nhr], {}, () => of({ ...configuracion, dias_habiles: 6 }));
    expect(pagina.querySelector('.panel-capacidad__subtitulo')?.textContent?.trim()).toBe(
      '6 días hábiles del ciclo · solo vehículos disponibles',
    );
    expect(pagina.querySelector('.panel-capacidad__aviso')?.textContent?.replace(/\s+/g, ' ').trim()).toBe(
      'Con esta flota necesitas al menos 7 días hábiles y el ciclo tiene 6. Lo que no alcance quedará pendiente.',
    );
    expect(pagina.textContent).not.toContain('por defecto');
  });

  it('si no se puede consultar la configuración el panel no nombra los días ni avisa por días', async () => {
    const { pagina } = await renderizar([nhr], {}, () =>
      throwError(() => ({ mensaje: 'No se pudo conectar con el servidor.', campos: {} })),
    );
    expect(pagina.querySelector('.panel-capacidad__subtitulo')?.textContent?.trim()).toBe('Solo vehículos disponibles');
    expect(pagina.querySelector('.panel-capacidad__aviso')).toBeNull();
    expect(pagina.querySelector('.mensaje-error')).toBeNull();
  });

  it('si no se puede consultar la demanda muestra solo la capacidad diaria', async () => {
    const { pagina } = await renderizar([nhr], {
      demanda: vi.fn(() => throwError(() => ({ mensaje: 'No se pudo conectar con el servidor.', campos: {} }))),
    });
    expect(pagina.querySelector('.panel-capacidad__capacidad')?.textContent?.trim()).toBe('15.000 kits por día');
    expect(pagina.querySelector('.panel-capacidad__demanda')).toBeNull();
    expect(pagina.querySelector('.panel-capacidad__dias')).toBeNull();
    expect(pagina.querySelector('.mensaje-error')).toBeNull();
  });

  it('sin vehículos invita a agregar el primero y el panel pide uno disponible', async () => {
    const { pagina } = await renderizar([]);
    expect(pagina.querySelector('.pagina-flota__vacia')?.textContent).toContain('Aún no tienes vehículos.');
    expect(pagina.querySelector('.panel-capacidad__aviso')?.textContent?.trim()).toBe(
      'Registra al menos un vehículo disponible antes de ejecutar.',
    );
  });
});
