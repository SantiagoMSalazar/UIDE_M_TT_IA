import { TestBed } from '@angular/core/testing';
import { Vehiculo } from '../../../dominio/vehiculo';
import { PanelCapacidad } from './panel-capacidad';

/** Vehículo de prueba con la capacidad y la disponibilidad indicadas. */
function vehiculo(id: number, nombre: string, capacidad_kits: number, disponible = true): Vehiculo {
  return { id, nombre, tipo: 'Camión', placa: `IBA-12${id}0`, conductor: 'Luis Andrade', capacidad_kits, disponible };
}

const flota = [vehiculo(1, 'NHR blanco', 15000), vehiculo(2, 'Furgón azul', 9000), vehiculo(3, 'Camioneta', 6500)];

/** Renderiza el panel con los vehículos y la demanda indicados y entrega su elemento. */
async function renderizar(vehiculos: Vehiculo[], demanda: number | null): Promise<HTMLElement> {
  const fixture = TestBed.createComponent(PanelCapacidad);
  fixture.componentRef.setInput('vehiculos', vehiculos);
  fixture.componentRef.setInput('demanda', demanda);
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

  it('no avisa cuando el mínimo es justo los 10 días hábiles', async () => {
    const panel = await renderizar([vehiculo(1, 'NHR', 10000)], 99933);
    expect(texto(panel, '.panel-capacidad__dias')).toBe('Días mínimos estimados: 10');
    expect(panel.querySelector('.panel-capacidad__aviso')).toBeNull();
  });

  it('avisa cuando el mínimo supera los 10 días hábiles por defecto', async () => {
    const panel = await renderizar([vehiculo(1, 'NHR', 9000)], 99933);
    expect(texto(panel, '.panel-capacidad__dias')).toBe('Días mínimos estimados: 12');
    expect(texto(panel, '.panel-capacidad__aviso')).toBe(
      'Con esta flota necesitas al menos 12 días hábiles y el ciclo tiene 10. Lo que no alcance quedará pendiente.',
    );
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
