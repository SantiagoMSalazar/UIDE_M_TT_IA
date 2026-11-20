import { Component, computed, input, output } from '@angular/core';
import { AvanceEscuela, textoAvanceEscuela } from '../../../dominio/ciclo';
import { Parada, formatear } from '../../../dominio/ejecucion';
import { MarcadorParada } from '../../atomos/marcador-parada/marcador-parada';

@Component({
  selector: 'app-fila-parada',
  imports: [MarcadorParada],
  templateUrl: './fila-parada.html',
})
export class FilaParada {
  readonly parada = input.required<Parada>();
  readonly orden = input.required<number>();
  readonly color = input.required<string>();
  readonly avance = input<AvanceEscuela | null>(null);
  readonly editable = input(false);
  readonly error = input<string | null>(null);
  readonly entregar = output<number | null>();
  protected readonly formatear = formatear;
  protected readonly textoAvance = textoAvanceEscuela;
  protected readonly entregados = computed(() => this.parada().entregados ?? null);

  /** Emite los kits escritos como número, o null si la entrada quedó vacía; el backend los valida. */
  protected guardar(valor: string): void {
    this.entregar.emit(valor.trim() === '' ? null : Number(valor));
  }
}
