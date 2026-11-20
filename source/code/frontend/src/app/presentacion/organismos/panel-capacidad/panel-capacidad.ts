import { Component, computed, input } from '@angular/core';
import { textoDiasHabiles } from '../../../dominio/configuracion';
import { colorVehiculo, formatear } from '../../../dominio/ejecucion';
import { MENSAJE_SIN_FLOTA, Vehiculo, capacidadDiaria, diasMinimos } from '../../../dominio/vehiculo';

@Component({
  selector: 'app-panel-capacidad',
  templateUrl: './panel-capacidad.html',
})
export class PanelCapacidad {
  readonly vehiculos = input.required<Vehiculo[]>();
  readonly demanda = input<number | null>(null);
  readonly diasHabiles = input<number | null>(null);
  protected readonly sinFlota = MENSAJE_SIN_FLOTA;
  protected readonly formatear = formatear;
  protected readonly color = colorVehiculo;
  protected readonly capacidad = computed(() => capacidadDiaria(this.vehiculos()));
  protected readonly subtitulo = computed(() => {
    const dias = this.diasHabiles();
    return dias === null ? 'Solo vehículos disponibles' : `${textoDiasHabiles(dias)} del ciclo · solo vehículos disponibles`;
  });
  protected readonly dias = computed(() => {
    const demanda = this.demanda();
    return demanda === null ? null : diasMinimos(demanda, this.capacidad());
  });
  protected readonly excede = computed(() => {
    const diasHabiles = this.diasHabiles();
    return diasHabiles !== null && (this.dias() ?? 0) > diasHabiles;
  });
}
