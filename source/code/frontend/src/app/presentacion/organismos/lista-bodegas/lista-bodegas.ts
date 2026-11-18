import { Component, input, output, signal } from '@angular/core';
import { Bodega, textoCoordenadas } from '../../../dominio/bodega';

@Component({
  selector: 'app-lista-bodegas',
  templateUrl: './lista-bodegas.html',
})
export class ListaBodegas {
  readonly bodegas = input.required<Bodega[]>();
  readonly editar = output<Bodega>();
  readonly eliminar = output<Bodega>();
  readonly principal = output<Bodega>();
  protected readonly confirmando = signal<number | null>(null);
  protected readonly coordenadas = textoCoordenadas;

  /** Pide confirmar la eliminación de la bodega indicada, o la descarta con null. */
  protected pedirConfirmacion(id: number | null): void {
    this.confirmando.set(id);
  }

  /** Emite la eliminación confirmada y cierra la confirmación. */
  protected confirmarEliminacion(bodega: Bodega): void {
    this.confirmando.set(null);
    this.eliminar.emit(bodega);
  }
}
