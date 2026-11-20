import { Component, computed, input, output } from '@angular/core';
import { AvanceEscuela, Ciclo, EntregaParada } from '../../../dominio/ciclo';
import { Ruta, colorVehiculo, formatear } from '../../../dominio/ejecucion';
import { VehiculoEjecucion, vehiculoDeRuta } from '../../../dominio/vehiculo';
import { FilaParada } from '../../moleculas/fila-parada/fila-parada';
import { FilaRuta } from '../../moleculas/fila-ruta/fila-ruta';
import { FiltroDias } from '../../moleculas/filtro-dias/filtro-dias';

@Component({
  selector: 'app-panel-rutas',
  imports: [FiltroDias, FilaRuta, FilaParada],
  templateUrl: './panel-rutas.html',
})
export class PanelRutas {
  readonly rutas = input.required<Ruta[]>();
  readonly dias = input.required<number[]>();
  readonly dia = input<number | null>(null);
  readonly seleccionada = input<number | null>(null);
  readonly flota = input<VehiculoEjecucion[]>([]);
  readonly ciclo = input<Ciclo | null>(null);
  readonly editable = input(false);
  readonly cicloAnterior = input(false);
  readonly errorEntrega = input<{ numero: number; orden: number; mensaje: string } | null>(null);
  readonly elegirDia = output<number | null>();
  readonly elegirRuta = output<number>();
  readonly entregar = output<EntregaParada>();
  protected readonly colorVehiculo = colorVehiculo;
  protected readonly formatear = formatear;
  protected readonly rutaSeleccionada = computed(() =>
    this.rutas().find((ruta) => ruta.numero === this.seleccionada()),
  );
  protected readonly vehiculo = computed(() => {
    const ruta = this.rutaSeleccionada();
    return ruta ? vehiculoDeRuta(ruta.vehiculo, this.flota()) : null;
  });
  private readonly avances = computed(
    () => new Map((this.ciclo()?.escuelas ?? []).map((avance) => [avance.amie, avance] as const)),
  );

  /** Avance en el ciclo de la escuela de la parada, solo si sus entregas se pueden registrar. */
  protected avanceDe(amie: string): AvanceEscuela | null {
    return this.editable() ? (this.avances().get(amie) ?? null) : null;
  }

  /** Mensaje del último registro rechazado si fue en esa parada. */
  protected errorDe(numero: number, orden: number): string | null {
    const error = this.errorEntrega();
    return error && error.numero === numero && error.orden === orden ? error.mensaje : null;
  }
}
