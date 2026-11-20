import { Component, computed, input, output } from '@angular/core';
import { formatear } from '../../../dominio/ejecucion';
import { ESTADOS_VIA, EstadoVia, EstadoVias, agruparPorProvincia, formatearFecha } from '../../../dominio/via';
import { EstadoViaChip } from '../../atomos/estado-via/estado-via';

@Component({
  selector: 'app-panel-vias',
  imports: [EstadoViaChip],
  templateUrl: './panel-vias.html',
})
export class PanelVias {
  readonly estado = input<EstadoVias | null>(null);
  readonly error = input<string | null>(null);
  readonly forzar = output<{ id: string; estado: EstadoVia }>();
  readonly quitar = output<string>();
  protected readonly provincias = computed(() => agruparPorProvincia(this.estado()?.corredores ?? []));
  protected readonly estados = ESTADOS_VIA;
  protected readonly formatear = formatear;
  protected readonly formatearFecha = formatearFecha;

  /** Quita el forzado si se elige el estado oficial; si no, fuerza el estado elegido. */
  protected cambiar(id: string, valor: string): void {
    if (valor) this.forzar.emit({ id, estado: valor as EstadoVia });
    else this.quitar.emit(id);
  }
}
