import { ParametrosAco } from './configuracion';
import { GeometriaRuta, Ruta } from './ejecucion';

export type ClaveAlgoritmo = 'aco' | 'gwo' | 'clarke_wright' | 'ortools';

export interface ResumenComparacion {
  id: number;
  creada: string;
  corridas: number;
  instituciones: number;
  vehiculos: number;
  capacidad_camion: number | null;
  dias_habiles: number;
  aco: ParametrosAco;
  publicada: boolean;
}

export interface Corrida {
  semilla: number;
  distancia_km: number;
  ventana_pct: number;
  segundos: number;
  factible: boolean;
}

export interface ResultadoAlgoritmo {
  algoritmo: ClaveAlgoritmo;
  nombre: string;
  distancia_media_km: number;
  desviacion_km: number | null;
  mejor_km: number;
  peor_km: number;
  ventana_pct: number;
  computo_s: number;
  brecha_pct: number;
  mejor: boolean;
  corridas: Corrida[];
  rutas: Ruta[];
}

export interface Wilcoxon {
  contra: string;
  p: number | null;
  mejor: string | boolean | null;
}

export interface Estadistica {
  friedman: { chi2: number; p: number } | null;
  wilcoxon: Wilcoxon[];
  mann_whitney: { u: number; p: number; a12: number } | null;
}

export interface Comparacion extends ResumenComparacion {
  deposito: { latitud: number; longitud: number };
  algoritmos: ResultadoAlgoritmo[];
  estadistica: Estadistica;
}

export interface Vista {
  dia: number;
  vehiculo: number;
}

export interface CapaMapa {
  algoritmo: ClaveAlgoritmo;
  color: string;
  rutas: Ruta[];
  geometrias: GeometriaRuta[];
}

export const ORDEN_CAPAS: ClaveAlgoritmo[] = ['aco', 'gwo', 'ortools', 'clarke_wright'];

export const MENSAJE_SIN_COMPARACIONES = 'Aún no hay comparaciones guardadas. Créalas en el backend con';

export const COMANDO_COMPARAR = 'python manage.py comparar_algoritmos --guardar';

const COLORES: Record<ClaveAlgoritmo, string> = {
  aco: '#1A73E8',
  gwo: '#9334E6',
  ortools: '#188038',
  clarke_wright: '#E8710A',
};

const NOMBRES: Record<ClaveAlgoritmo, string> = {
  aco: 'ACO',
  gwo: 'GWO',
  ortools: 'OR-Tools',
  clarke_wright: 'Clarke-Wright',
};

const ORDEN_LEYENDA: [ClaveAlgoritmo, string][] = [
  ['aco', 'ACO'],
  ['ortools', 'OR-Tools'],
  ['clarke_wright', 'CW'],
  ['gwo', 'GWO'],
];

const FECHA = new Intl.DateTimeFormat('es-EC', {
  timeZone: 'America/Guayaquil',
  day: '2-digit',
  month: '2-digit',
  year: 'numeric',
  hour: '2-digit',
  minute: '2-digit',
  hourCycle: 'h23',
});

/** Número con formato de Ecuador y como máximo los decimales indicados. */
function numero(valor: number, decimales = 0): string {
  return valor.toLocaleString('es-EC', { maximumFractionDigits: decimales });
}

/** Valor p en texto: "< 0,001" si es muy pequeño, o "= 0,018" con tres decimales como máximo. */
function textoP(p: number): string {
  return p < 0.001 ? '< 0,001' : `= ${numero(p, 3)}`;
}

/** Nombre visible de un algoritmo a partir de su clave; si no la conoce, devuelve el texto tal cual. */
export function nombreAlgoritmo(clave: string): string {
  return NOMBRES[clave as ClaveAlgoritmo] ?? clave;
}

/** Color con el que se dibuja un algoritmo en la tabla, los gráficos y el mapa. */
export function colorAlgoritmo(clave: ClaveAlgoritmo): string {
  return COLORES[clave];
}

/** Comparaciones de la más nueva a la más vieja. */
export function ordenarRecientes(comparaciones: ResumenComparacion[]): ResumenComparacion[] {
  return [...comparaciones].sort((a, b) => Date.parse(b.creada) - Date.parse(a.creada));
}

/** Fecha y hora de la comparación en la hora de Ecuador, por ejemplo "18/11/2026, 09:03". */
export function textoFecha(creada: string): string {
  return FECHA.format(new Date(creada));
}

/** Escenario de la comparación; la matriz OSRM incluye las instituciones y el depósito. */
export function textoEscenario(comparacion: ResumenComparacion): string {
  const matriz = numero(comparacion.instituciones + 1);
  return [
    `${numero(comparacion.instituciones)} instituciones`,
    `${comparacion.vehiculos} vehículos`,
    `${comparacion.dias_habiles} días`,
    `matriz OSRM ${matriz} × ${matriz}`,
    `${comparacion.corridas} corridas por algoritmo`,
  ].join(' · ');
}

/** Distancia en kilómetros con formato de Ecuador, por ejemplo "1.248 km". */
export function textoKm(km: number, decimales = 0): string {
  return `${numero(km, decimales)} km`;
}

/** Desviación estándar como "± 14", o "—" si el algoritmo es determinista. */
export function textoDesviacion(desviacion: number | null): string {
  return desviacion === null ? '—' : `± ${numero(desviacion)}`;
}

/** Porcentaje con un decimal como máximo, por ejemplo "97,2 %". */
export function textoPorcentaje(valor: number): string {
  return `${numero(valor, 1)} %`;
}

/** Segundos de cómputo: con un decimal si son menos de 10 y enteros si no. */
export function textoComputo(segundos: number): string {
  return `${numero(segundos, segundos < 10 ? 1 : 0)} s`;
}

/** Brecha frente a la mejor solución: "0 %" para la mejor o "+3,0 %" con un decimal. */
export function textoBrecha(brecha: number): string {
  if (brecha === 0) return '0 %';
  return `+${brecha.toLocaleString('es-EC', { minimumFractionDigits: 1, maximumFractionDigits: 1 })} %`;
}

/** Rango de distancias de las corridas, o "determinista" si el algoritmo no varía. */
export function textoRango(algoritmo: ResultadoAlgoritmo): string {
  return algoritmo.desviacion_km === null ? 'determinista' : `${numero(algoritmo.mejor_km)}–${numero(algoritmo.peor_km)}`;
}

/** Escala común del gráfico de corridas: cinco marcas y la posición en porcentaje del rango y la media de cada algoritmo. */
export function escalaCorridas(algoritmos: ResultadoAlgoritmo[]) {
  const minimo = Math.min(...algoritmos.map((algoritmo) => algoritmo.mejor_km));
  const maximo = Math.max(...algoritmos.map((algoritmo) => algoritmo.peor_km));
  const tramo = maximo - minimo || 1;
  const porcentaje = (km: number) => ((km - minimo) / tramo) * 100;
  return {
    marcas: [0, 1, 2, 3, 4].map((indice) => numero(minimo + (tramo * indice) / 4)),
    posicion: (algoritmo: ResultadoAlgoritmo) => ({
      desde: porcentaje(algoritmo.mejor_km),
      ancho: porcentaje(algoritmo.peor_km) - porcentaje(algoritmo.mejor_km),
      media: porcentaje(algoritmo.distancia_media_km),
    }),
  };
}

/** Algoritmo mejor de un contraste de Wilcoxon: la clave que manda el backend o, si llega un booleano, ACO o el contrario. */
function mejorDeWilcoxon({ contra, mejor }: Wilcoxon): string | null {
  if (typeof mejor === 'boolean') return mejor ? 'ACO' : nombreAlgoritmo(contra);
  return mejor === null ? null : nombreAlgoritmo(mejor);
}

/** Texto de Friedman, Wilcoxon de ACO frente a cada algoritmo y Mann-Whitney de ACO frente a GWO; omite lo que no se calculó. */
export function textoEstadistica({ estadistica }: Comparacion): string {
  const partes: string[] = [];
  const { friedman, mann_whitney } = estadistica;
  if (friedman) partes.push(`Friedman χ² = ${numero(friedman.chi2, 1)} · p ${textoP(friedman.p)}.`);
  estadistica.wilcoxon
    .filter((contraste) => contraste.p !== null)
    .forEach((contraste, indice) => {
      const mejor = mejorDeWilcoxon(contraste);
      const prefijo = indice === 0 ? 'Wilcoxon ' : '';
      const detalle = mejor ? ` (${mejor} mejor)` : '';
      partes.push(`${prefijo}ACO vs ${nombreAlgoritmo(contraste.contra)}: p ${textoP(contraste.p!)}${detalle}.`);
    });
  if (mann_whitney) {
    const { u, p, a12 } = mann_whitney;
    partes.push(`Mann-Whitney ACO vs GWO: U = ${numero(u, 1)} · p ${textoP(p)} · A12 = ${numero(a12, 2)}.`);
  }
  return partes.join(' ');
}

/** Pares de día y vehículo que tienen ruta en algún algoritmo, ordenados por día y vehículo. */
export function vistasRutas(algoritmos: ResultadoAlgoritmo[]): Vista[] {
  const claves = new Set(algoritmos.flatMap((algoritmo) => algoritmo.rutas.map((ruta) => `${ruta.dia}-${ruta.vehiculo}`)));
  return [...claves]
    .map((clave) => clave.split('-').map(Number))
    .map(([dia, vehiculo]) => ({ dia, vehiculo }))
    .sort((a, b) => a.dia - b.dia || a.vehiculo - b.vehiculo);
}

/** Día y vehículo en texto, por ejemplo "Día 1 · Vehículo 3". */
export function textoVista(vista: Vista): string {
  return `Día ${vista.dia} · Vehículo ${vista.vehiculo}`;
}

/** Rutas del día y vehículo indicados. */
export function rutasDeVista(rutas: Ruta[], vista: Vista): Ruta[] {
  return rutas.filter((ruta) => ruta.dia === vista.dia && ruta.vehiculo === vista.vehiculo);
}

/** Distancia de cada algoritmo en el día y vehículo, en el orden ACO, OR-Tools, CW y GWO; omite los que no tienen ruta. */
export function textoLeyenda(algoritmos: ResultadoAlgoritmo[], vista: Vista): string {
  return ORDEN_LEYENDA.flatMap(([clave, corto]) => {
    const rutas = rutasDeVista(algoritmos.find((algoritmo) => algoritmo.algoritmo === clave)?.rutas ?? [], vista);
    const km = rutas.reduce((total, ruta) => total + ruta.distancia_km, 0);
    return rutas.length ? [`${corto} ${textoKm(km, 1)}`] : [];
  }).join(' · ');
}
