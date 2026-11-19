import { Component, input } from '@angular/core';
import {
  ResultadoAlgoritmo,
  colorAlgoritmo,
  textoComputo,
  textoDesviacion,
  textoKm,
  textoPorcentaje,
} from '../../../dominio/comparacion';

@Component({
  selector: 'app-tabla-comparacion',
  templateUrl: './tabla-comparacion.html',
})
export class TablaComparacion {
  readonly algoritmos = input.required<ResultadoAlgoritmo[]>();
  readonly publicada = input(false);
  protected readonly color = colorAlgoritmo;
  protected readonly km = textoKm;
  protected readonly desviacion = textoDesviacion;
  protected readonly porcentaje = textoPorcentaje;
  protected readonly computo = textoComputo;
}
