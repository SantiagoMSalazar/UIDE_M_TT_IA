import { Comparacion, ResultadoAlgoritmo, ResumenComparacion } from '../app/dominio/comparacion';
import { Ruta } from '../app/dominio/ejecucion';

/** Ruta de prueba de un día y vehículo con la distancia indicada y una parada. */
function ruta(numero: number, dia: number, vehiculo: number, distancia_km: number): Ruta {
  return {
    numero,
    dia,
    vehiculo,
    salida: '07:00',
    distancia_km,
    carga: 500,
    paradas: [{ amie: `10H0000${numero}`, nombre: `UE ${numero}`, latitud: 0.3, longitud: -78.1, fin_servicio: '08:00', kits: 500 }],
  };
}

/** Resultado de prueba de un algoritmo; sin desviación es determinista. */
function resultado(datos: Partial<ResultadoAlgoritmo> & Pick<ResultadoAlgoritmo, 'algoritmo' | 'nombre'>): ResultadoAlgoritmo {
  return {
    distancia_media_km: 0,
    desviacion_km: null,
    mejor_km: 0,
    peor_km: 0,
    ventana_pct: 100,
    computo_s: 1,
    brecha_pct: 0,
    mejor: false,
    corridas: [],
    rutas: [],
    ...datos,
  };
}

export const resumenComparacion: ResumenComparacion = {
  id: 3,
  creada: '2026-11-18T14:03:47+00:00',
  corridas: 5,
  instituciones: 229,
  vehiculos: 3,
  capacidad_camion: 15000,
  dias_habiles: 10,
  aco: { hormigas: 30, iteraciones: 200, alfa: 1, beta: 3, rho: 0.1, p_mejor: 0.05, semilla: 0 },
  publicada: false,
};

export const comparacionEjemplo: Comparacion = {
  ...resumenComparacion,
  deposito: { latitud: 0.3517, longitud: -78.1222 },
  algoritmos: [
    resultado({
      algoritmo: 'aco',
      nombre: 'ACO',
      distancia_media_km: 3524.9,
      desviacion_km: 14.2,
      mejor_km: 3501.3,
      peor_km: 3551.8,
      ventana_pct: 100,
      computo_s: 142.4,
      brecha_pct: 0,
      mejor: true,
      rutas: [ruta(1, 1, 1, 72.4), ruta(2, 1, 3, 40), ruta(3, 2, 1, 50)],
    }),
    resultado({
      algoritmo: 'clarke_wright',
      nombre: 'Clarke-Wright',
      distancia_media_km: 3672.9,
      mejor_km: 3672.9,
      peor_km: 3672.9,
      ventana_pct: 97.2,
      computo_s: 0.42,
      brecha_pct: 4.2,
      rutas: [ruta(1, 1, 1, 76.8), ruta(2, 1, 3, 44)],
    }),
    resultado({
      algoritmo: 'ortools',
      nombre: 'OR-Tools',
      distancia_media_km: 3701.1,
      mejor_km: 3701.1,
      peor_km: 3701.1,
      ventana_pct: 100,
      computo_s: 60,
      brecha_pct: 5,
      rutas: [ruta(1, 1, 1, 70.9), ruta(2, 1, 3, 41), ruta(3, 2, 2, 55)],
    }),
    resultado({
      algoritmo: 'gwo',
      nombre: 'GWO',
      distancia_media_km: 4138,
      desviacion_km: 31.4,
      mejor_km: 4090.2,
      peor_km: 4201.7,
      ventana_pct: 96,
      computo_s: 188.3,
      brecha_pct: 17.4,
      rutas: [ruta(1, 1, 1, 81.2), ruta(2, 1, 3, 45)],
    }),
  ],
  estadistica: {
    friedman: { chi2: 81.27, p: 0.0000004 },
    wilcoxon: [
      { contra: 'gwo', p: 0.0021, mejor: 'aco' },
      { contra: 'ortools', p: 0.018, mejor: 'aco' },
      { contra: 'clarke_wright', p: null, mejor: null },
    ],
    mann_whitney: { u: 0, p: 0.0079, a12: 1 },
  },
};
