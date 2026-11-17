import { Component, computed, effect, inject, input, signal, untracked } from '@angular/core';
import { Router } from '@angular/router';
import { RepositorioEjecuciones } from '../../../aplicacion/repositorio-ejecuciones';
import {
  ErrorRuteo,
  Ejecucion,
  GeometriaRuta,
  ParametrosEjecucion,
  diasConRutas,
} from '../../../dominio/ejecucion';
import { FormularioEjecucion } from '../../organismos/formulario-ejecucion/formulario-ejecucion';
import { MapaRutas } from '../../organismos/mapa-rutas/mapa-rutas';
import { PanelRutas } from '../../organismos/panel-rutas/panel-rutas';
import { ResumenEjecucion } from '../../organismos/resumen-ejecucion/resumen-ejecucion';
import { PlantillaMapa } from '../../plantillas/plantilla-mapa/plantilla-mapa';

@Component({
  selector: 'app-pagina-rutas',
  imports: [PlantillaMapa, MapaRutas, FormularioEjecucion, ResumenEjecucion, PanelRutas],
  templateUrl: './pagina-rutas.html',
})
export class PaginaRutas {
  private readonly repositorio = inject(RepositorioEjecuciones);
  private readonly router = inject(Router);
  readonly id = input<string>();
  protected readonly ejecucion = signal<Ejecucion | null>(null);
  protected readonly geometrias = signal<GeometriaRuta[]>([]);
  protected readonly calculando = signal(false);
  protected readonly error = signal<ErrorRuteo | null>(null);
  protected readonly dia = signal<number | null>(null);
  protected readonly seleccionada = signal<number | null>(null);
  protected readonly dias = computed(() => diasConRutas(this.ejecucion()?.rutas ?? []));
  protected readonly rutasVisibles = computed(() =>
    (this.ejecucion()?.rutas ?? []).filter((ruta) => this.dia() === null || ruta.dia === this.dia()),
  );

  /** Abre la ejecución de la URL cada vez que cambia su id. */
  constructor() {
    effect(() => {
      const id = this.id();
      if (id) untracked(() => this.cargar(Number(id)));
    });
  }

  /** Ejecuta ACO una sola vez a la vez y, al terminar, navega a la ejecución creada. */
  protected ejecutar(parametros: ParametrosEjecucion): void {
    if (this.calculando()) return;
    this.calculando.set(true);
    this.error.set(null);
    this.repositorio.ejecutar(parametros).subscribe({
      next: (ejecucion) => {
        this.calculando.set(false);
        this.router.navigate(['/rutas', ejecucion.id]);
      },
      error: (error: ErrorRuteo) => {
        this.calculando.set(false);
        this.error.set(error);
      },
    });
  }

  /** Muestra solo las rutas del día elegido y suelta la ruta elegida si queda oculta. */
  protected elegirDia(dia: number | null): void {
    this.dia.set(dia);
    if (!this.rutasVisibles().some((ruta) => ruta.numero === this.seleccionada())) this.seleccionada.set(null);
  }

  /** Elige la ruta indicada o la suelta si ya estaba elegida. */
  protected elegirRuta(numero: number): void {
    this.seleccionada.update((actual) => (actual === numero ? null : numero));
  }

  /** Carga la ejecución guardada y la geometría de sus rutas. */
  private cargar(id: number): void {
    this.ejecucion.set(null);
    this.geometrias.set([]);
    this.error.set(null);
    this.dia.set(null);
    this.seleccionada.set(null);
    this.repositorio.obtener(id).subscribe({
      next: (ejecucion) => this.ejecucion.set(ejecucion),
      error: (error: ErrorRuteo) => this.error.set(error),
    });
    this.repositorio.geometrias(id).subscribe({
      next: (geometrias) => this.geometrias.set(geometrias),
      error: (error: ErrorRuteo) => this.error.set(error),
    });
  }
}
