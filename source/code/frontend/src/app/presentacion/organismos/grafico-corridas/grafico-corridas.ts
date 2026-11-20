import { Component, computed, input } from '@angular/core';
import { ResultadoAlgoritmo, colorAlgoritmo, escalaCorridas, textoRango } from '../../../dominio/comparacion';

@Component({
  selector: 'app-grafico-corridas',
  templateUrl: './grafico-corridas.html',
})
export class GraficoCorridas {
  readonly algoritmos = input.required<ResultadoAlgoritmo[]>();
  readonly corridas = input.required<number>();
  protected readonly escala = computed(() => escalaCorridas(this.algoritmos()));
  protected readonly color = colorAlgoritmo;
  protected readonly rango = textoRango;
}
