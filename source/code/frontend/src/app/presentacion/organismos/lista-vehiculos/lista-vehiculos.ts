import { Component, input, output, signal } from '@angular/core';
import { colorVehiculo, formatear } from '../../../dominio/ejecucion';
import { Vehiculo, descripcionVehiculo } from '../../../dominio/vehiculo';

@Component({
  selector: 'app-lista-vehiculos',
  templateUrl: './lista-vehiculos.html',
})
export class ListaVehiculos {
  readonly vehiculos = input.required<Vehiculo[]>();
  readonly acciones = input(true);
  readonly editar = output<Vehiculo>();
  readonly eliminar = output<Vehiculo>();
  readonly alternar = output<Vehiculo>();
  protected readonly confirmando = signal<number | null>(null);
  protected readonly descripcion = descripcionVehiculo;
  protected readonly formatear = formatear;
  protected readonly color = colorVehiculo;

  /** Pide confirmar la eliminación del vehículo indicado, o la descarta con null. */
  protected pedirConfirmacion(id: number | null): void {
    this.confirmando.set(id);
  }

  /** Emite la eliminación confirmada y cierra la confirmación. */
  protected confirmarEliminacion(vehiculo: Vehiculo): void {
    this.confirmando.set(null);
    this.eliminar.emit(vehiculo);
  }
}
