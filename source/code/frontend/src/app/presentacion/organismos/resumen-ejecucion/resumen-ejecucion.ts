import { Component, input } from '@angular/core';
import { Ejecucion, diasConRutas, formatear } from '../../../dominio/ejecucion';
import { DatoResumen } from '../../atomos/dato-resumen/dato-resumen';

@Component({
  selector: 'app-resumen-ejecucion',
  imports: [DatoResumen],
  templateUrl: './resumen-ejecucion.html',
})
export class ResumenEjecucion {
  readonly ejecucion = input.required<Ejecucion>();
  protected readonly diasConRutas = diasConRutas;
  protected readonly formatear = formatear;
}
