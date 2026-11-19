import { Component, computed, effect, inject, input, signal, untracked } from '@angular/core';
import { Router, RouterLink } from '@angular/router';
import { Observable } from 'rxjs';
import { RepositorioBodegas } from '../../../aplicacion/repositorio-bodegas';
import { RepositorioConfiguracion } from '../../../aplicacion/repositorio-configuracion';
import { RepositorioEjecuciones } from '../../../aplicacion/repositorio-ejecuciones';
import { RepositorioVehiculos } from '../../../aplicacion/repositorio-vehiculos';
import { RepositorioVias } from '../../../aplicacion/repositorio-vias';
import { ServicioSesion } from '../../../aplicacion/servicio-sesion';
import { Bodega, MENSAJE_SIN_BODEGA } from '../../../dominio/bodega';
import { MENSAJE_SIN_FLOTA, Vehiculo, disponibles } from '../../../dominio/vehiculo';
import { EstadoVia, EstadoVias } from '../../../dominio/via';
import { ErrorRuteo, Ejecucion, GeometriaRuta, SolicitudEjecucion, diasConRutas } from '../../../dominio/ejecucion';
import { FormularioEjecucion } from '../../organismos/formulario-ejecucion/formulario-ejecucion';
import { MapaRutas } from '../../organismos/mapa-rutas/mapa-rutas';
import { MenuUsuario } from '../../organismos/menu-usuario/menu-usuario';
import { PanelRutas } from '../../organismos/panel-rutas/panel-rutas';
import { PanelVias } from '../../organismos/panel-vias/panel-vias';
import { ResumenEjecucion } from '../../organismos/resumen-ejecucion/resumen-ejecucion';
import { PlantillaMapa } from '../../plantillas/plantilla-mapa/plantilla-mapa';

@Component({
  selector: 'app-pagina-rutas',
  imports: [PlantillaMapa, MapaRutas, MenuUsuario, FormularioEjecucion, ResumenEjecucion, PanelRutas, PanelVias, RouterLink],
  templateUrl: './pagina-rutas.html',
})
export class PaginaRutas {
  private readonly repositorio = inject(RepositorioEjecuciones);
  private readonly repositorioVias = inject(RepositorioVias);
  private readonly repositorioBodegas = inject(RepositorioBodegas);
  private readonly repositorioVehiculos = inject(RepositorioVehiculos);
  private readonly repositorioConfiguracion = inject(RepositorioConfiguracion);
  private readonly router = inject(Router);
  private readonly usuario = inject(ServicioSesion).usuario;
  readonly id = input<string>();
  protected readonly sinBodega = MENSAJE_SIN_BODEGA;
  protected readonly sinFlota = MENSAJE_SIN_FLOTA;
  protected readonly esProveedor = computed(() => this.usuario()?.rol === 'proveedor');
  protected readonly bodegas = signal<Bodega[]>([]);
  protected readonly vehiculos = signal<Vehiculo[] | null>(null);
  protected readonly diasHabiles = signal<number | null>(null);
  protected readonly formularioAvisaSinFlota = computed(() => {
    const vehiculos = this.vehiculos();
    return vehiculos !== null && disponibles(vehiculos).length === 0;
  });
  protected readonly errorVisible = computed(() => {
    const error = this.error();
    return error?.mensaje === MENSAJE_SIN_FLOTA && this.formularioAvisaSinFlota() ? null : error;
  });
  protected readonly ejecucion = signal<Ejecucion | null>(null);
  protected readonly geometrias = signal<GeometriaRuta[]>([]);
  protected readonly calculando = signal(false);
  protected readonly error = signal<ErrorRuteo | null>(null);
  protected readonly dia = signal<number | null>(null);
  protected readonly seleccionada = signal<number | null>(null);
  protected readonly vias = signal<EstadoVias | null>(null);
  protected readonly errorVias = signal<string | null>(null);
  protected readonly dias = computed(() => diasConRutas(this.ejecucion()?.rutas ?? []));
  protected readonly rutasVisibles = computed(() =>
    (this.ejecucion()?.rutas ?? []).filter((ruta) => this.dia() === null || ruta.dia === this.dia()),
  );

  /** Carga el estado de las vías, las bodegas, la flota y los días hábiles vigentes del proveedor, y abre la ejecución de la URL cada vez que cambia su id. */
  constructor() {
    this.cargarVias();
    if (this.esProveedor()) {
      this.cargarBodegas();
      this.cargarVehiculos();
      this.cargarDiasHabiles();
    }
    effect(() => {
      const id = this.id();
      if (id) untracked(() => this.cargar(Number(id)));
    });
  }

  /** Ejecuta ACO una sola vez a la vez desde la bodega elegida y, al terminar, navega a la ejecución creada. */
  protected ejecutar(solicitud: SolicitudEjecucion): void {
    if (this.calculando()) return;
    this.calculando.set(true);
    this.error.set(null);
    this.repositorio.ejecutar(solicitud).subscribe({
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

  /** Fuerza el estado de un corredor y recarga las vías. */
  protected forzarVia({ id, estado }: { id: string; estado: EstadoVia }): void {
    this.actualizarVias(this.repositorioVias.forzar(id, estado));
  }

  /** Quita el estado forzado de un corredor y recarga las vías. */
  protected quitarForzado(id: string): void {
    this.actualizarVias(this.repositorioVias.quitarForzado(id));
  }

  /** Aplica un cambio de estado de vía y, al terminar, recarga la lista y la capa del mapa. */
  private actualizarVias(cambio: Observable<unknown>): void {
    this.errorVias.set(null);
    cambio.subscribe({
      next: () => this.cargarVias(),
      error: (error: ErrorRuteo) => this.errorVias.set(error.mensaje),
    });
  }

  /** Consulta las bodegas del proveedor para elegir desde cuál sale la ejecución; si fallan, el backend usa la principal. */
  private cargarBodegas(): void {
    this.repositorioBodegas.listar().subscribe({
      next: (bodegas) => this.bodegas.set(bodegas),
      error: () => this.bodegas.set([]),
    });
  }

  /** Consulta la flota del proveedor para mostrar con qué vehículos sale la ejecución; si falla, no la muestra. */
  private cargarVehiculos(): void {
    this.repositorioVehiculos.listar().subscribe({
      next: (vehiculos) => this.vehiculos.set(vehiculos),
      error: () => this.vehiculos.set(null),
    });
  }

  /** Consulta los días hábiles de la configuración vigente para mostrar el ciclo; si falla, no lo muestra. */
  private cargarDiasHabiles(): void {
    this.repositorioConfiguracion.obtener().subscribe({
      next: (configuracion) => this.diasHabiles.set(configuracion.dias_habiles),
      error: () => this.diasHabiles.set(null),
    });
  }

  /** Consulta el estado de los corredores viales del ECU 911. */
  private cargarVias(): void {
    this.repositorioVias.consultar().subscribe({
      next: (vias) => this.vias.set(vias),
      error: (error: ErrorRuteo) => this.errorVias.set(error.mensaje),
    });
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
