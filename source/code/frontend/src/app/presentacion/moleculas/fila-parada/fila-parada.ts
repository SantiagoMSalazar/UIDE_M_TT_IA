import { Component, input } from '@angular/core';
import { Parada, formatear } from '../../../dominio/ejecucion';
import { MarcadorParada } from '../../atomos/marcador-parada/marcador-parada';

@Component({
  selector: 'app-fila-parada',
  imports: [MarcadorParada],
  templateUrl: './fila-parada.html',
})
export class FilaParada {
  readonly parada = input.required<Parada>();
  readonly orden = input.required<number>();
  readonly color = input.required<string>();
  protected readonly formatear = formatear;
}
