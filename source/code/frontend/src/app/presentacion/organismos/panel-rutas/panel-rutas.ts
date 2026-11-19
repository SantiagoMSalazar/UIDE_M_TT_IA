import { Component, computed, input, output } from '@angular/core';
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
  readonly elegirDia = output<number | null>();
  readonly elegirRuta = output<number>();
  protected readonly colorVehiculo = colorVehiculo;
  protected readonly formatear = formatear;
  protected readonly rutaSeleccionada = computed(() =>
    this.rutas().find((ruta) => ruta.numero === this.seleccionada()),
  );
  protected readonly vehiculo = computed(() => {
    const ruta = this.rutaSeleccionada();
    return ruta ? vehiculoDeRuta(ruta.vehiculo, this.flota()) : null;
  });
}
