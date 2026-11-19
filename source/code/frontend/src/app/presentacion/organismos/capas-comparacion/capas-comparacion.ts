import { Component, input, output } from '@angular/core';
import { ClaveAlgoritmo, ORDEN_CAPAS, Vista, colorAlgoritmo, nombreAlgoritmo, textoVista } from '../../../dominio/comparacion';
import { Chip } from '../../atomos/chip/chip';

@Component({
  selector: 'app-capas-comparacion',
  imports: [Chip],
  templateUrl: './capas-comparacion.html',
})
export class CapasComparacion {
  readonly visibles = input.required<ClaveAlgoritmo[]>();
  readonly vistas = input.required<Vista[]>();
  readonly vista = input(0);
  readonly alternar = output<ClaveAlgoritmo>();
  readonly elegirVista = output<number>();
  protected readonly algoritmos = ORDEN_CAPAS;
  protected readonly color = colorAlgoritmo;
  protected readonly nombre = nombreAlgoritmo;
  protected readonly textoVista = textoVista;

  /** Avisa el índice del día y vehículo elegido en el selector. */
  protected elegir(evento: Event): void {
    this.elegirVista.emit(Number((evento.target as HTMLSelectElement).value));
  }
}
