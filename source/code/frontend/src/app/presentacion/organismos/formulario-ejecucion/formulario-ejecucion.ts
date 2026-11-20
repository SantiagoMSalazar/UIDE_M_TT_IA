import { Component, computed, input, linkedSignal, output } from '@angular/core';
import { RouterLink } from '@angular/router';
import { Bodega, bodegaPorDefecto } from '../../../dominio/bodega';
import { textoDiasHabiles } from '../../../dominio/configuracion';
import { ErrorRuteo, SolicitudEjecucion } from '../../../dominio/ejecucion';
import { MENSAJE_SIN_FLOTA, Vehiculo, disponibles, resumenFlota } from '../../../dominio/vehiculo';

@Component({
  selector: 'app-formulario-ejecucion',
  imports: [RouterLink],
  templateUrl: './formulario-ejecucion.html',
})
export class FormularioEjecucion {
  readonly calculando = input(false);
  readonly erroresServidor = input<ErrorRuteo['campos']>({});
  readonly bodegas = input<Bodega[]>([]);
  readonly vehiculos = input<Vehiculo[] | null>(null);
  readonly diasHabiles = input<number | null>(null);
  readonly porPlanificar = input<string | null>(null);
  readonly ejecutar = output<SolicitudEjecucion>();
  protected readonly sinFlota = MENSAJE_SIN_FLOTA;
  protected readonly hayFlota = computed(() => disponibles(this.vehiculos() ?? []).length > 0);
  protected readonly resumenFlota = computed(() => resumenFlota(this.vehiculos() ?? []));
  protected readonly ciclo = computed(() => {
    const dias = this.diasHabiles();
    return dias === null ? null : `Ciclo de ${textoDiasHabiles(dias)}`;
  });
  protected readonly bodega = linkedSignal(() => bodegaPorDefecto(this.bodegas())?.id ?? null);

  /** Recuerda la bodega elegida en el selector. */
  protected elegirBodega(evento: Event): void {
    this.bodega.set(Number((evento.target as HTMLSelectElement).value));
  }

  /** Emite la bodega elegida, si hay; los días hábiles y los parámetros de ACO los pone la configuración vigente. */
  protected enviar(evento: Event): void {
    evento.preventDefault();
    const bodega = this.bodega();
    this.ejecutar.emit(bodega === null ? {} : { bodega });
  }
}
