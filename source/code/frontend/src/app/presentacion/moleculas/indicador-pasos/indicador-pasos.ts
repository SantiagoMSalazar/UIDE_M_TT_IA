import { Component, input } from '@angular/core';

@Component({
  selector: 'app-indicador-pasos',
  templateUrl: './indicador-pasos.html',
})
export class IndicadorPasos {
  readonly paso = input<1 | 2>(1);
}
