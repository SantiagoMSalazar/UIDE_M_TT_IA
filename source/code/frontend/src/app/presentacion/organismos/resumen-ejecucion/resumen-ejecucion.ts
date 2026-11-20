import { Component, computed, input } from '@angular/core';
import {
  Ejecucion,
  corredoresPospuesta,
  diasConRutas,
  formatear,
  kitsPendientes,
  kitsPospuestos,
} from '../../../dominio/ejecucion';
import { DatoResumen } from '../../atomos/dato-resumen/dato-resumen';
import { EstadoViaChip } from '../../atomos/estado-via/estado-via';

@Component({
  selector: 'app-resumen-ejecucion',
  imports: [DatoResumen, EstadoViaChip],
  templateUrl: './resumen-ejecucion.html',
})
export class ResumenEjecucion {
  readonly ejecucion = input.required<Ejecucion>();
  protected readonly diasConRutas = diasConRutas;
  protected readonly formatear = formatear;
  protected readonly kitsPendientes = kitsPendientes;
  protected readonly kitsPospuestos = kitsPospuestos;
  protected readonly corredoresPospuesta = corredoresPospuesta;
  protected readonly viasNoHabilitadas = computed(() =>
    this.ejecucion().vias.filter((via) => via.estado !== 'HABILITADA'),
  );
}
