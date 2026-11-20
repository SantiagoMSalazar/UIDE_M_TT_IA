import { Component, computed, inject, signal } from '@angular/core';
import { RepositorioComparaciones } from '../../../aplicacion/repositorio-comparaciones';
import { RepositorioConfiguracion } from '../../../aplicacion/repositorio-configuracion';
import {
  COMANDO_COMPARAR,
  CapaMapa,
  ClaveAlgoritmo,
  Comparacion,
  MENSAJE_SIN_COMPARACIONES,
  ORDEN_CAPAS,
  ResumenComparacion,
  colorAlgoritmo,
  ordenarRecientes,
  rutasDeVista,
  textoEscenario,
  textoEstadistica,
  textoFecha,
  textoLeyenda,
  textoVista,
  vistasRutas,
} from '../../../dominio/comparacion';
import { Configuracion, DatosConfiguracion, ErrorConfiguracion } from '../../../dominio/configuracion';
import { GeometriaRuta } from '../../../dominio/ejecucion';
import { LeyendaComparacion } from '../../moleculas/leyenda-comparacion/leyenda-comparacion';
import { CapasComparacion } from '../../organismos/capas-comparacion/capas-comparacion';
import { ConfiguracionVigente } from '../../organismos/configuracion-vigente/configuracion-vigente';
import { GraficoBrecha } from '../../organismos/grafico-brecha/grafico-brecha';
import { GraficoCorridas } from '../../organismos/grafico-corridas/grafico-corridas';
import { MapaComparacion } from '../../organismos/mapa-comparacion/mapa-comparacion';
import { MenuUsuario } from '../../organismos/menu-usuario/menu-usuario';
import { TablaComparacion } from '../../organismos/tabla-comparacion/tabla-comparacion';
import { PlantillaMapa } from '../../plantillas/plantilla-mapa/plantilla-mapa';

@Component({
  selector: 'app-pagina-comparacion',
  imports: [
    PlantillaMapa,
    MapaComparacion,
    MenuUsuario,
    CapasComparacion,
    LeyendaComparacion,
    TablaComparacion,
    GraficoBrecha,
    GraficoCorridas,
    ConfiguracionVigente,
  ],
  templateUrl: './pagina-comparacion.html',
})
export class PaginaComparacion {
  private readonly repositorio = inject(RepositorioComparaciones);
  private readonly repositorioConfiguracion = inject(RepositorioConfiguracion);
  protected readonly sinComparaciones = MENSAJE_SIN_COMPARACIONES;
  protected readonly comando = COMANDO_COMPARAR;
  protected readonly fecha = textoFecha;
  protected readonly lista = signal<ResumenComparacion[] | null>(null);
  protected readonly seleccion = signal<number | null>(null);
  protected readonly comparacion = signal<Comparacion | null>(null);
  protected readonly geometrias = signal<Partial<Record<ClaveAlgoritmo, GeometriaRuta[]>>>({});
  protected readonly visibles = signal<ClaveAlgoritmo[]>([...ORDEN_CAPAS]);
  protected readonly vista = signal(0);
  protected readonly configuracion = signal<Configuracion | null>(null);
  protected readonly erroresConfiguracion = signal<ErrorConfiguracion['campos']>({});
  protected readonly guardandoConfiguracion = signal(false);
  protected readonly publicando = signal(false);
  protected readonly error = signal<string | null>(null);
  protected readonly publicadaId = computed(() => {
    const configuracion = this.configuracion();
    if (configuracion) return configuracion.comparacion;
    return this.lista()?.find((comparacion) => comparacion.publicada)?.id ?? null;
  });
  protected readonly esPublicada = computed(() => this.seleccion() !== null && this.seleccion() === this.publicadaId());
  protected readonly escenario = computed(() => {
    const comparacion = this.comparacion();
    return comparacion ? textoEscenario(comparacion) : '';
  });
  protected readonly estadistica = computed(() => {
    const comparacion = this.comparacion();
    return comparacion ? textoEstadistica(comparacion) : '';
  });
  protected readonly vistas = computed(() => vistasRutas(this.comparacion()?.algoritmos ?? []));
  protected readonly vistaActual = computed(() => this.vistas()[this.vista()] ?? null);
  protected readonly tituloVista = computed(() => {
    const vista = this.vistaActual();
    return vista ? textoVista(vista) : '';
  });
  protected readonly leyenda = computed(() => {
    const vista = this.vistaActual();
    return vista ? textoLeyenda(this.comparacion()?.algoritmos ?? [], vista) : '';
  });
  protected readonly capas = computed<CapaMapa[]>(() => {
    const vista = this.vistaActual();
    const algoritmos = this.comparacion()?.algoritmos ?? [];
    if (!vista) return [];
    return ORDEN_CAPAS.filter((clave) => this.visibles().includes(clave)).flatMap((clave) => {
      const algoritmo = algoritmos.find((candidato) => candidato.algoritmo === clave);
      if (!algoritmo) return [];
      const geometrias = this.geometrias()[clave] ?? [];
      return [{ algoritmo: clave, color: colorAlgoritmo(clave), rutas: rutasDeVista(algoritmo.rutas, vista), geometrias }];
    });
  });
  protected readonly urlCsv = computed(() => {
    const id = this.seleccion();
    return id === null ? null : this.repositorio.urlCsv(id);
  });

  /** Carga las comparaciones guardadas, abre la más nueva y consulta la configuración vigente. */
  constructor() {
    this.cargarLista();
    this.repositorioConfiguracion.obtener().subscribe({
      next: (configuracion) => this.configuracion.set(configuracion),
      error: (error: ErrorConfiguracion) => this.error.set(error.mensaje),
    });
  }

  /** Abre la comparación elegida en el selector. */
  protected elegirComparacion(evento: Event): void {
    this.cargar(Number((evento.target as HTMLSelectElement).value));
  }

  /** Enciende o apaga la capa de un algoritmo en el mapa. */
  protected alternarCapa(clave: ClaveAlgoritmo): void {
    this.visibles.update((visibles) =>
      visibles.includes(clave) ? visibles.filter((visible) => visible !== clave) : [...visibles, clave],
    );
  }

  /** Publica los parámetros de ACO de la comparación elegida y muestra la configuración vigente que queda. */
  protected publicar(): void {
    const id = this.seleccion();
    if (id === null || this.publicando()) return;
    this.publicando.set(true);
    this.error.set(null);
    this.repositorio.publicar(id).subscribe({
      next: (configuracion) => {
        this.publicando.set(false);
        this.configuracion.set(configuracion);
      },
      error: (error: ErrorConfiguracion) => {
        this.publicando.set(false);
        this.error.set(error.mensaje);
      },
    });
  }

  /** Fija los días hábiles, el horario de visita, la velocidad segura y el margen; si el backend los rechaza, muestra cada motivo junto a su campo o, sin campos, bajo los días. */
  protected fijarConfiguracion(datos: DatosConfiguracion): void {
    this.guardandoConfiguracion.set(true);
    this.repositorioConfiguracion.actualizar(datos).subscribe({
      next: (configuracion) => {
        this.guardandoConfiguracion.set(false);
        this.erroresConfiguracion.set({});
        this.configuracion.set(configuracion);
      },
      error: (error: ErrorConfiguracion) => {
        this.guardandoConfiguracion.set(false);
        this.erroresConfiguracion.set(Object.keys(error.campos).length ? error.campos : { dias_habiles: error.mensaje });
      },
    });
  }

  /** Consulta las comparaciones guardadas, de la más nueva a la más vieja, y abre la primera. */
  private cargarLista(): void {
    this.repositorio.listar().subscribe({
      next: (lista) => {
        const ordenada = ordenarRecientes(lista);
        this.lista.set(ordenada);
        if (ordenada.length) this.cargar(ordenada[0].id);
      },
      error: (error: ErrorConfiguracion) => this.error.set(error.mensaje),
    });
  }

  /** Carga el detalle de la comparación y la geometría de la mejor corrida de cada algoritmo. */
  private cargar(id: number): void {
    this.seleccion.set(id);
    this.comparacion.set(null);
    this.geometrias.set({});
    this.vista.set(0);
    this.error.set(null);
    this.repositorio.obtener(id).subscribe({
      next: (comparacion) => {
        if (this.seleccion() !== id) return;
        this.comparacion.set(comparacion);
        comparacion.algoritmos.forEach(({ algoritmo }) => this.cargarGeometrias(id, algoritmo));
      },
      error: (error: ErrorConfiguracion) => this.error.set(error.mensaje),
    });
  }

  /** Consulta la geometría por calles de un algoritmo; si llega tarde para otra comparación, la descarta. */
  private cargarGeometrias(id: number, algoritmo: ClaveAlgoritmo): void {
    this.repositorio.geometrias(id, algoritmo).subscribe({
      next: (geometrias) => {
        if (this.seleccion() === id) this.geometrias.update((actuales) => ({ ...actuales, [algoritmo]: geometrias }));
      },
      error: (error: ErrorConfiguracion) => this.error.set(error.mensaje),
    });
  }
}
