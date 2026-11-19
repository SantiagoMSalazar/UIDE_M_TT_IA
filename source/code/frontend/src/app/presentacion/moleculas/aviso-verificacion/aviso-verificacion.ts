import { Component, input } from '@angular/core';
import { ResultadoVerificacion } from '../../../dominio/bodega';

@Component({
  selector: 'app-aviso-verificacion',
  templateUrl: './aviso-verificacion.html',
})
export class AvisoVerificacion {
  readonly resultado = input<ResultadoVerificacion | null>(null);
}
