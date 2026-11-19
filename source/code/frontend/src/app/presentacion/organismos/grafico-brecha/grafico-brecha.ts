import { Component, computed, input } from '@angular/core';
import { ResultadoAlgoritmo, colorAlgoritmo, textoBrecha } from '../../../dominio/comparacion';

@Component({
  selector: 'app-grafico-brecha',
  templateUrl: './grafico-brecha.html',
})
export class GraficoBrecha {
  readonly algoritmos = input.required<ResultadoAlgoritmo[]>();
  protected readonly color = colorAlgoritmo;
  protected readonly brecha = textoBrecha;
  private readonly maxima = computed(() => Math.max(0, ...this.algoritmos().map((algoritmo) => algoritmo.brecha_pct)));

  /** Ancho de la barra en porcentaje, relativo a la mayor brecha. */
  protected ancho(brecha: number): number {
    return this.maxima() ? (brecha / this.maxima()) * 100 : 0;
  }
}
