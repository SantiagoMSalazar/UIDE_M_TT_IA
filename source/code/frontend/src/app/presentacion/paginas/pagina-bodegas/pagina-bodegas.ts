import { Component, computed, inject, signal } from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { Router, RouterLink } from '@angular/router';
import { Observable, Subject, catchError, debounceTime, map, of, switchMap } from 'rxjs';
import { RepositorioBodegas } from '../../../aplicacion/repositorio-bodegas';
import {
  Bodega,
  Coordenadas,
  DatosBodega,
  ErrorBodega,
  HORA_SALIDA_POR_DEFECTO,
  ResultadoVerificacion,
  UBICACION_INICIAL,
  evaluarVerificacion,
  redondear,
} from '../../../dominio/bodega';
import { IndicadorPasos } from '../../moleculas/indicador-pasos/indicador-pasos';
import { FormularioBodega } from '../../organismos/formulario-bodega/formulario-bodega';
import { ListaBodegas } from '../../organismos/lista-bodegas/lista-bodegas';
import { MapaBodega } from '../../organismos/mapa-bodega/mapa-bodega';
import { MenuUsuario } from '../../organismos/menu-usuario/menu-usuario';
import { PlantillaMapa } from '../../plantillas/plantilla-mapa/plantilla-mapa';

const PAUSA_VERIFICACION_MS = 300;

const SIN_UBICACION = 'No pudimos obtener tu ubicación. Arrastra el pin en el mapa.';

@Component({
  selector: 'app-pagina-bodegas',
  imports: [PlantillaMapa, MapaBodega, MenuUsuario, IndicadorPasos, FormularioBodega, ListaBodegas, RouterLink],
  templateUrl: './pagina-bodegas.html',
})
export class PaginaBodegas {
  private readonly repositorio = inject(RepositorioBodegas);
  private readonly router = inject(Router);
  private readonly pin = new Subject<Coordenadas>();
  protected readonly bodegas = signal<Bodega[] | null>(null);
  protected readonly agregando = signal(false);
  protected readonly editando = signal<Bodega | null>(null);
  protected readonly ubicacion = signal<Coordenadas>(UBICACION_INICIAL);
  protected readonly verificacion = signal<ResultadoVerificacion | null>(null);
  protected readonly enviando = signal(false);
  protected readonly error = signal<ErrorBodega | null>(null);
  protected readonly errorLista = signal<string | null>(null);
  protected readonly primeraVez = computed(() => this.bodegas()?.length === 0);
  protected readonly formularioAbierto = computed(() => this.primeraVez() || this.agregando() || this.editando() !== null);
  protected readonly visibles = computed(() => (this.bodegas() ?? []).filter((bodega) => bodega.id !== this.editando()?.id));
  protected readonly inicial = computed(() => ({
    nombre: this.editando()?.nombre ?? '',
    hora_salida: this.editando()?.hora_salida ?? HORA_SALIDA_POR_DEFECTO,
  }));

  /** Verifica el pin en vivo tras una pausa sin moverlo y carga las bodegas del proveedor. */
  constructor() {
    this.pin
      .pipe(
        debounceTime(PAUSA_VERIFICACION_MS),
        switchMap((punto) =>
          this.repositorio.verificar(punto).pipe(
            map(evaluarVerificacion),
            catchError((error: ErrorBodega) => of({ valida: false, texto: error.mensaje })),
          ),
        ),
        takeUntilDestroyed(),
      )
      .subscribe((resultado) => this.verificacion.set(resultado));
    this.cargar();
  }

  /** Coloca el pin en el punto indicado y pide su verificación. */
  protected moverPin(punto: Coordenadas): void {
    this.ubicacion.set(punto);
    this.verificacion.set(null);
    this.pin.next(punto);
  }

  /** Mueve el pin a la ubicación que entrega el navegador. */
  protected usarUbicacion(): void {
    if (!navigator.geolocation) return this.error.set({ mensaje: SIN_UBICACION, campos: {} });
    navigator.geolocation.getCurrentPosition(
      ({ coords }) => this.moverPin({ latitud: coords.latitude, longitud: coords.longitude }),
      () => this.error.set({ mensaje: SIN_UBICACION, campos: {} }),
    );
  }

  /** Abre el formulario para una bodega nueva con el pin en Ibarra. */
  protected agregar(): void {
    this.error.set(null);
    this.agregando.set(true);
    this.moverPin(UBICACION_INICIAL);
  }

  /** Abre el formulario de la bodega indicada con el pin en su ubicación. */
  protected editar(bodega: Bodega): void {
    this.error.set(null);
    this.editando.set(bodega);
    this.moverPin({ latitud: bodega.latitud, longitud: bodega.longitud });
  }

  /** Cierra el formulario y vuelve a la lista. */
  protected cerrarFormulario(): void {
    this.error.set(null);
    this.agregando.set(false);
    this.editando.set(null);
  }

  /** Guarda la bodega con el pin actual; la primera lleva a /rutas y las demás vuelven a la lista. */
  protected guardar(campos: Pick<DatosBodega, 'nombre' | 'hora_salida'>): void {
    if (this.enviando()) return;
    const datos: DatosBodega = { ...campos, ...redondear(this.ubicacion()) };
    const editando = this.editando();
    const primeraVez = this.primeraVez();
    this.enviando.set(true);
    this.error.set(null);
    const peticion = editando ? this.repositorio.actualizar(editando.id, datos) : this.repositorio.crear(datos);
    peticion.subscribe({
      next: () => {
        this.enviando.set(false);
        if (primeraVez) return void this.router.navigateByUrl('/rutas');
        this.cerrarFormulario();
        this.cargar();
      },
      error: (error: ErrorBodega) => {
        this.enviando.set(false);
        this.error.set(error);
      },
    });
  }

  /** Marca la bodega como principal y recarga la lista. */
  protected marcarPrincipal(bodega: Bodega): void {
    this.cambiarLista(this.repositorio.marcarPrincipal(bodega.id));
  }

  /** Elimina la bodega ya confirmada y recarga la lista. */
  protected eliminar(bodega: Bodega): void {
    this.cambiarLista(this.repositorio.eliminar(bodega.id));
  }

  /** Aplica un cambio sobre la lista y la recarga; si falla, muestra el motivo. */
  private cambiarLista(cambio: Observable<unknown>): void {
    this.errorLista.set(null);
    cambio.subscribe({
      next: () => this.cargar(),
      error: (error: ErrorBodega) => this.errorLista.set(error.mensaje),
    });
  }

  /** Consulta las bodegas; sin ninguna, abre la configuración inicial con el pin en Ibarra. */
  private cargar(): void {
    this.repositorio.listar().subscribe({
      next: (bodegas) => {
        this.bodegas.set(bodegas);
        if (!bodegas.length) this.moverPin(UBICACION_INICIAL);
      },
      error: (error: ErrorBodega) => this.errorLista.set(error.mensaje),
    });
  }
}
