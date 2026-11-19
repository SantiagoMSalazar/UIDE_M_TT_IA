import { Component, computed, inject, signal } from '@angular/core';
import { Observable } from 'rxjs';
import { RepositorioConfiguracion } from '../../../aplicacion/repositorio-configuracion';
import { RepositorioVehiculos } from '../../../aplicacion/repositorio-vehiculos';
import { DatosVehiculo, ErrorVehiculo, VEHICULO_NUEVO, Vehiculo, datosDeVehiculo } from '../../../dominio/vehiculo';
import { FormularioVehiculo } from '../../organismos/formulario-vehiculo/formulario-vehiculo';
import { ListaVehiculos } from '../../organismos/lista-vehiculos/lista-vehiculos';
import { MenuUsuario } from '../../organismos/menu-usuario/menu-usuario';
import { PanelCapacidad } from '../../organismos/panel-capacidad/panel-capacidad';
import { PlantillaPagina } from '../../plantillas/plantilla-pagina/plantilla-pagina';

@Component({
  selector: 'app-pagina-flota',
  imports: [PlantillaPagina, MenuUsuario, FormularioVehiculo, ListaVehiculos, PanelCapacidad],
  templateUrl: './pagina-flota.html',
})
export class PaginaFlota {
  private readonly repositorio = inject(RepositorioVehiculos);
  private readonly repositorioConfiguracion = inject(RepositorioConfiguracion);
  protected readonly vehiculos = signal<Vehiculo[] | null>(null);
  protected readonly demanda = signal<number | null>(null);
  protected readonly diasHabiles = signal<number | null>(null);
  protected readonly agregando = signal(false);
  protected readonly editando = signal<Vehiculo | null>(null);
  protected readonly enviando = signal(false);
  protected readonly error = signal<ErrorVehiculo | null>(null);
  protected readonly errorLista = signal<string | null>(null);
  protected readonly formularioAbierto = computed(() => this.agregando() || this.editando() !== null);
  protected readonly visibles = computed(() => (this.vehiculos() ?? []).filter((vehiculo) => vehiculo.id !== this.editando()?.id));
  protected readonly inicial = computed(() => {
    const editando = this.editando();
    return editando ? datosDeVehiculo(editando) : VEHICULO_NUEVO;
  });

  /** Carga los vehículos del proveedor, la demanda total y los días hábiles vigentes del ciclo; si la demanda o los días fallan, el panel no los usa. */
  constructor() {
    this.cargar();
    this.repositorio.demanda().subscribe({
      next: (demanda) => this.demanda.set(demanda.kits),
      error: () => this.demanda.set(null),
    });
    this.repositorioConfiguracion.obtener().subscribe({
      next: (configuracion) => this.diasHabiles.set(configuracion.dias_habiles),
      error: () => this.diasHabiles.set(null),
    });
  }

  /** Abre el formulario para un vehículo nuevo. */
  protected agregar(): void {
    this.error.set(null);
    this.editando.set(null);
    this.agregando.set(true);
  }

  /** Abre el formulario con los datos del vehículo indicado. */
  protected editar(vehiculo: Vehiculo): void {
    this.error.set(null);
    this.agregando.set(false);
    this.editando.set(vehiculo);
  }

  /** Cierra el formulario y vuelve a la lista. */
  protected cerrarFormulario(): void {
    this.error.set(null);
    this.agregando.set(false);
    this.editando.set(null);
  }

  /** Guarda el vehículo nuevo o editado y, al terminar, cierra el formulario y recarga la lista. */
  protected guardar(datos: DatosVehiculo): void {
    if (this.enviando()) return;
    const editando = this.editando();
    this.enviando.set(true);
    this.error.set(null);
    const peticion = editando ? this.repositorio.actualizar(editando.id, datos) : this.repositorio.crear(datos);
    peticion.subscribe({
      next: () => {
        this.enviando.set(false);
        this.cerrarFormulario();
        this.cargar();
      },
      error: (error: ErrorVehiculo) => {
        this.enviando.set(false);
        this.error.set(error);
      },
    });
  }

  /** Cambia la disponibilidad del vehículo y recarga la lista. */
  protected alternar(vehiculo: Vehiculo): void {
    this.cambiarLista(this.repositorio.actualizar(vehiculo.id, { ...datosDeVehiculo(vehiculo), disponible: !vehiculo.disponible }));
  }

  /** Elimina el vehículo ya confirmado y recarga la lista. */
  protected eliminar(vehiculo: Vehiculo): void {
    this.cambiarLista(this.repositorio.eliminar(vehiculo.id));
  }

  /** Aplica un cambio sobre la lista y la recarga; si falla, muestra el motivo. */
  private cambiarLista(cambio: Observable<unknown>): void {
    this.errorLista.set(null);
    cambio.subscribe({
      next: () => this.cargar(),
      error: (error: ErrorVehiculo) => this.errorLista.set(error.mensaje),
    });
  }

  /** Consulta los vehículos del proveedor. */
  private cargar(): void {
    this.repositorio.listar().subscribe({
      next: (vehiculos) => this.vehiculos.set(vehiculos),
      error: (error: ErrorVehiculo) => this.errorLista.set(error.mensaje),
    });
  }
}
