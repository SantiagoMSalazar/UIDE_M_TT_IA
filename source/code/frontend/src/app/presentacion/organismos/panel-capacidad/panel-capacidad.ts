import { Component, computed, input } from '@angular/core';
import { PARAMETROS_POR_DEFECTO, colorVehiculo, formatear } from '../../../dominio/ejecucion';
import { MENSAJE_SIN_FLOTA, Vehiculo, capacidadDiaria, diasMinimos } from '../../../dominio/vehiculo';

@Component({
  selector: 'app-panel-capacidad',
  templateUrl: './panel-capacidad.html',
})
export class PanelCapacidad {
  readonly vehiculos = input.required<Vehiculo[]>();
  readonly demanda = input<number | null>(null);
  protected readonly diasHabiles = PARAMETROS_POR_DEFECTO.dias_habiles;
  protected readonly sinFlota = MENSAJE_SIN_FLOTA;
  protected readonly formatear = formatear;
  protected readonly color = colorVehiculo;
  protected readonly capacidad = computed(() => capacidadDiaria(this.vehiculos()));
  protected readonly dias = computed(() => {
    const demanda = this.demanda();
    return demanda === null ? null : diasMinimos(demanda, this.capacidad());
  });
  protected readonly excede = computed(() => (this.dias() ?? 0) > this.diasHabiles);
}
