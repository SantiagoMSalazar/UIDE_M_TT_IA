import { Component, input } from '@angular/core';
import { EstadoVia, claseEstadoVia } from '../../../dominio/via';

@Component({
  selector: 'app-estado-via',
  templateUrl: './estado-via.html',
})
export class EstadoViaChip {
  readonly estado = input.required<EstadoVia>();
  protected readonly claseEstadoVia = claseEstadoVia;
}
