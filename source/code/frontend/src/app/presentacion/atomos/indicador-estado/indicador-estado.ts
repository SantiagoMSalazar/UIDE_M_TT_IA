import { Component, input } from '@angular/core';
import { EstadoComponente } from '../../../dominio/salud';

@Component({
  selector: 'app-indicador-estado',
  templateUrl: './indicador-estado.html',
})
export class IndicadorEstado {
  readonly estado = input.required<EstadoComponente>();
}
