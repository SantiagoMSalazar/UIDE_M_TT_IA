import { Component, input } from '@angular/core';

@Component({
  selector: 'app-leyenda-comparacion',
  templateUrl: './leyenda-comparacion.html',
})
export class LeyendaComparacion {
  readonly titulo = input.required<string>();
  readonly distancias = input.required<string>();
}
