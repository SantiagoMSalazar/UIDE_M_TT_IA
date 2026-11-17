import { Component, input } from '@angular/core';
import { ComponenteSalud } from '../../../dominio/salud';
import { IndicadorEstado } from '../../atomos/indicador-estado/indicador-estado';

@Component({
  selector: 'app-tarjeta-componente',
  imports: [IndicadorEstado],
  templateUrl: './tarjeta-componente.html',
})
export class TarjetaComponente {
  readonly componente = input.required<ComponenteSalud>();
}
