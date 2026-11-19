export interface Coordenadas {
  latitud: number;
  longitud: number;
}

export interface DatosBodega extends Coordenadas {
  nombre: string;
  hora_salida: string;
}

export interface Bodega extends DatosBodega {
  id: number;
  principal: boolean;
}

export type BodegaEjecucion = Omit<Bodega, 'principal'>;

export interface VerificacionBodega {
  dentro_imbabura: boolean;
  distancia_red_m: number | null;
  conectada: boolean;
}

export interface ResultadoVerificacion {
  valida: boolean;
  texto: string;
}

export interface ErrorBodega {
  mensaje: string;
  campos: Partial<Record<keyof DatosBodega, string>>;
}

export const UBICACION_INICIAL: Coordenadas = { latitud: 0.3517, longitud: -78.1222 };

export const HORA_SALIDA_POR_DEFECTO = '07:00';

export const MENSAJE_SIN_BODEGA = 'Registra tu bodega antes de ejecutar.';

export const HORA_LIMITE = '16:00';

export const FUERA_DE_IMBABURA = 'La bodega debe estar dentro de Imbabura.';

export const LEJOS_DE_LA_RED = 'El punto está a más de 500 m de una vía. Acércalo a una calle.';

/** Decide si el punto sirve como bodega y redacta el aviso en vivo con la distancia a la red o el motivo del rechazo. */
export function evaluarVerificacion(verificacion: VerificacionBodega): ResultadoVerificacion {
  if (!verificacion.dentro_imbabura) return { valida: false, texto: FUERA_DE_IMBABURA };
  if (!verificacion.conectada) return { valida: false, texto: LEJOS_DE_LA_RED };
  const metros = Math.round(verificacion.distancia_red_m ?? 0);
  return { valida: true, texto: `Punto conectado a la red vial (OSRM) a ${metros} m. Dentro de Imbabura.` };
}

/** Coordenadas con cinco decimales, listas para mostrar y copiar. */
export function textoCoordenadas(coordenadas: Coordenadas): string {
  return `${coordenadas.latitud.toFixed(5)}, ${coordenadas.longitud.toFixed(5)}`;
}

/** Coordenadas con seis decimales (unos 10 cm), como se envían al backend. */
export function redondear(coordenadas: Coordenadas): Coordenadas {
  return { latitud: Number(coordenadas.latitud.toFixed(6)), longitud: Number(coordenadas.longitud.toFixed(6)) };
}

/** Bodega que se elige por defecto: la principal o, si no hay, la primera. */
export function bodegaPorDefecto(bodegas: Bodega[]): Bodega | undefined {
  return bodegas.find((bodega) => bodega.principal) ?? bodegas[0];
}
