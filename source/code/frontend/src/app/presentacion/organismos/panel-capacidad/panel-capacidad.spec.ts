import { TestBed } from '@angular/core/testing';
import { Vehiculo } from '../../../dominio/vehiculo';
import { PanelCapacidad } from './panel-capacidad';

/** Vehículo de prueba con la capacidad y la disponibilidad indicadas. */
function vehiculo(id: number, nombre: string, capacidad_kits: number, disponible = true): Vehiculo {
  return { id, nombre, tipo: 'Camión', placa: `IBA-12${id}0`, conductor: 'Luis Andrade', capacidad_kits, disponible };
}

const flota = [vehiculo(1, 'NHR blanco', 15000), vehiculo(2, 'Furgón azul', 9000), vehiculo(3, 'Camioneta', 6500)];

/** Renderiza el panel con los vehículos, la demanda y los días hábiles vigentes indicados y entrega su elemento. */
async function renderizar(vehiculos: Vehiculo[], demanda: number | null, diasHabiles: number | null = 15): Promise<HTMLElement> {
  const fixture = TestBed.createComponent(PanelCapacidad);
  fixture.componentRef.setInput('vehiculos', vehiculos);
  fixture.componentRef.setInput('demanda', demanda);
  fixture.componentRef.setInput('diasHabiles', diasHabiles);
  await fixture.whenStable();
  return fixture.nativeElement as HTMLElement;
}

/** Texto recortado del elemento que cumple el selector, o null si no está. */
function texto(panel: HTMLElement, selector: string): string | null {
  return panel.querySelector(selector)?.textContent?.trim().replace(/\s+/g, ' ') ?? null;
}

describe('PanelCapacidad', () => {
  it('compara la capacidad diaria de la flota disponible con la demanda y estima los días mínimos', async () => {
    const panel = await renderizar([...flota, vehiculo(4, 'Reserva', 20000, false)], 99933);
    expect(texto(panel, 'h2')).toBe('Capacidad del ciclo');
    expect(texto(panel, '.panel-capacidad__subtitulo')).toBe('15 días hábiles del ciclo · solo vehículos disponibles');
    expect(panel.textContent).not.toContain('por defecto');
    expect(texto(panel, '.panel-capacidad__capacidad')).toBe('30.500 kits por día');
    expect(texto(panel, '.panel-capacidad__demanda')).toBe('99.933 kits pedidos');
    expect(texto(panel, '.panel-capacidad__dias')).toBe('Días mínimos estimados: 4');
    expect(panel.querySelector('.panel-capacidad__aviso')).toBeNull();
    const filas = [...panel.querySelectorAll('.panel-capacidad__vehiculos li')];
    expect(filas.map((fila) => [...fila.querySelectorAll('span')].map((parte) => parte.textContent!.trim()).filter(Boolean).join(' '))).toEqual([
      'NHR blanco 15.000 kits',
      'Furgón azul 9.000 kits',
      'Camioneta 6.500 kits',
    ]);
  });

  it('no avisa cuando el mínimo es justo los días hábiles vigentes', async () => {
    const panel = await renderizar([vehiculo(1, 'NHR', 6663)], 99933);
    expect(texto(panel, '.panel-capacidad__dias')).toBe('Días mínimos estimados: 15');
    expect(panel.querySelector('.panel-capacidad__aviso')).toBeNull();
  });

  it('avisa cuando el mínimo supera los días hábiles vigentes', async () => {
    const panel = await renderizar([vehiculo(1, 'NHR', 6662)], 99933);
    expect(texto(panel, '.panel-capacidad__dias')).toBe('Días mínimos estimados: 16');
    expect(texto(panel, '.panel-capacidad__aviso')).toBe(
      'Con esta flota necesitas al menos 16 días hábiles y el ciclo tiene 15. Lo que no alcance quedará pendiente.',
    );
  });

  it('usa los días hábiles que fijó el especialista en el subtítulo y en el aviso', async () => {
    const justo = await renderizar([vehiculo(1, 'NHR', 9000)], 99933, 12);
    expect(texto(justo, '.panel-capacidad__subtitulo')).toBe('12 días hábiles del ciclo · solo vehículos disponibles');
    expect(justo.querySelector('.panel-capacidad__aviso')).toBeNull();
    TestBed.resetTestingModule();
    const corto = await renderizar([vehiculo(1, 'NHR', 9000)], 99933, 11);
    expect(texto(corto, '.panel-capacidad__aviso')).toBe(
      'Con esta flota necesitas al menos 12 días hábiles y el ciclo tiene 11. Lo que no alcance quedará pendiente.',
    );
    TestBed.resetTestingModule();
    const uno = await renderizar([vehiculo(1, 'NHR', 9000)], 99933, 1);
    expect(texto(uno, '.panel-capacidad__subtitulo')).toBe('1 día hábil del ciclo · solo vehículos disponibles');
  });

  it('sin los días hábiles vigentes no los nombra ni avisa por días', async () => {
    const panel = await renderizar([vehiculo(1, 'NHR', 1000)], 99933, null);
    expect(texto(panel, '.panel-capacidad__subtitulo')).toBe('Solo vehículos disponibles');
    expect(texto(panel, '.panel-capacidad__dias')).toBe('Días mínimos estimados: 100');
    expect(panel.querySelector('.panel-capacidad__aviso')).toBeNull();
    expect(panel.textContent).not.toContain('null');
  });

  it('sin vehículos disponibles pide registrar uno y no estima días', async () => {
    const panel = await renderizar([vehiculo(1, 'NHR', 15000, false)], 99933);
    expect(texto(panel, '.panel-capacidad__capacidad')).toBe('0 kits por día');
    expect(panel.querySelector('.panel-capacidad__dias')).toBeNull();
    expect(texto(panel, '.panel-capacidad__aviso')).toBe('Registra al menos un vehículo disponible antes de ejecutar.');
  });

  it('sin la demanda total muestra solo la capacidad diaria', async () => {
    const panel = await renderizar(flota, null);
    expect(texto(panel, '.panel-capacidad__capacidad')).toBe('30.500 kits por día');
    expect(panel.querySelector('.panel-capacidad__demanda')).toBeNull();
    expect(panel.querySelector('.panel-capacidad__dias')).toBeNull();
    expect(panel.textContent).not.toContain('null');
  });
});
