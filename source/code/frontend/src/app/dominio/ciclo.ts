import { Ejecucion, formatear } from './ejecucion';

export interface AvanceEscuela {
  amie: string;
  nombre: string;
  demanda: number;
  entregados: number;
  faltan: number;
  completa: boolean;
}

export interface Ciclo {
  id: number;
  numero: number;
  iniciado_en: string;
  kits_total: number;
  kits_entregados: number;
  escuelas_total: number;
  escuelas_completas: number;
  escuelas: AvanceEscuela[];
}

export interface RespuestaEntrega {
  entregados: number;
  ciclo: Ciclo;
}

export interface EntregaParada {
  numero: number;
  orden: number;
  kits: number | null;
}

/** Avance del ciclo en una línea: número, kits entregados de la demanda y escuelas completas. */
export function textoAvanceCiclo(ciclo: Ciclo): string {
  return (
    `Ciclo ${ciclo.numero} · ${formatear(ciclo.kits_entregados)} de ${formatear(ciclo.kits_total)} kits entregados · ` +
    `${ciclo.escuelas_completas} de ${ciclo.escuelas_total} escuelas completas`
  );
}

/** Lo que planifica la próxima ejecución: los kits que faltan de las escuelas no completas, o el aviso de iniciar un nuevo ciclo si no queda ninguna. */
export function textoPorPlanificar(ciclo: Ciclo): string {
  const pendientes = ciclo.escuelas.filter((escuela) => !escuela.completa);
  if (ciclo.escuelas.length && !pendientes.length) {
    return 'Todas las escuelas tienen sus kits entregados; inicia un nuevo ciclo para volver a planificar.';
  }
  const kits = pendientes.reduce((total, escuela) => total + escuela.faltan, 0);
  return `La próxima ejecución planifica solo lo que falta: ${formatear(kits)} kits de ${pendientes.length} escuelas.`;
}

/** Lo entregado y lo que falta de la escuela en el ciclo, por ejemplo "Entregados 300 de 500 · faltan 200". */
export function textoAvanceEscuela(avance: AvanceEscuela): string {
  return `Entregados ${formatear(avance.entregados)} de ${formatear(avance.demanda)} · faltan ${formatear(avance.faltan)}`;
}

export interface ErrorCiclo {
  mensaje: string;
  campos: { kits?: string };
}

/** La ejecución con los kits entregados fijados en la parada de ese orden (desde 1) de la ruta de ese número. */
export function conEntrega(ejecucion: Ejecucion, numero: number, orden: number, entregados: number): Ejecucion {
  return {
    ...ejecucion,
    rutas: ejecucion.rutas.map((ruta) =>
      ruta.numero !== numero
        ? ruta
        : { ...ruta, paradas: ruta.paradas.map((parada, i) => (i + 1 === orden ? { ...parada, entregados } : parada)) },
    ),
  };
}
