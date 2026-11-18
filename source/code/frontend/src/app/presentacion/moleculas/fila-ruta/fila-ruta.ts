import { Component, input, output } from '@angular/core';
import { Ruta, colorVehiculo, formatear } from '../../../dominio/ejecucion';

@Component({
  selector: 'app-fila-ruta',
  templateUrl: './fila-ruta.html',
})
export class FilaRuta {
  readonly ruta = input.required<Ruta>();
  readonly seleccionada = input(false);
  readonly elegir = output();
  protected readonly colorVehiculo = colorVehiculo;
  protected readonly formatear = formatear;
}
