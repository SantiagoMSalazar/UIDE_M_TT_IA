import { Component, computed, input, output, signal } from '@angular/core';
import { Ciclo, textoAvanceCiclo } from '../../../dominio/ciclo';

@Component({
  selector: 'app-panel-ciclo',
  templateUrl: './panel-ciclo.html',
})
export class PanelCiclo {
  readonly ciclo = input.required<Ciclo>();
  readonly error = input<string | null>(null);
  readonly iniciar = output<void>();
  protected readonly confirmando = signal(false);
  protected readonly avance = computed(() => textoAvanceCiclo(this.ciclo()));

  /** Pide confirmar el inicio de un nuevo ciclo, o lo descarta con false. */
  protected pedirConfirmacion(confirmando: boolean): void {
    this.confirmando.set(confirmando);
  }

  /** Emite el inicio confirmado y cierra la confirmación. */
  protected confirmar(): void {
    this.confirmando.set(false);
    this.iniciar.emit();
  }
}
