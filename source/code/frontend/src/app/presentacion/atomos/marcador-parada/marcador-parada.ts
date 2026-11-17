import { Component, input } from '@angular/core';

@Component({
  selector: 'app-marcador-parada',
  templateUrl: './marcador-parada.html',
})
export class MarcadorParada {
  readonly numero = input.required<number>();
  readonly color = input.required<string>();
}
