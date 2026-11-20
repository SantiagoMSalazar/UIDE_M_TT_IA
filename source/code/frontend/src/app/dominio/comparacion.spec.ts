import { comparacionEjemplo, resumenComparacion } from '../../pruebas/comparacion-ejemplo';
import {
  colorAlgoritmo,
  escalaCorridas,
  ordenarRecientes,
  rutasDeVista,
  textoBrecha,
  textoComputo,
  textoDesviacion,
  textoEscenario,
  textoEstadistica,
  textoFecha,
  textoKm,
  textoLeyenda,
  textoPorcentaje,
  textoRango,
  textoVista,
  vistasRutas,
} from './comparacion';

const [aco, cw, ortools, gwo] = comparacionEjemplo.algoritmos;

describe('comparación de algoritmos', () => {
  it('ordena las comparaciones de la más nueva a la más vieja', () => {
    const vieja = { ...resumenComparacion, id: 1, creada: '2026-11-01T10:00:00+00:00' };
    const nueva = { ...resumenComparacion, id: 2, creada: '2026-11-20T10:00:00+00:00' };
    expect(ordenarRecientes([vieja, resumenComparacion, nueva]).map((c) => c.id)).toEqual([2, 3, 1]);
  });

  it('nombra la fecha de la comparación en la hora de Ecuador', () => {
    expect(textoFecha('2026-11-18T14:03:47+00:00')).toBe('18/11/2026, 09:03');
  });

  it('describe el escenario con la matriz OSRM de instituciones más el depósito', () => {
    expect(textoEscenario(resumenComparacion)).toBe(
      '229 instituciones · 3 vehículos · 10 días · matriz OSRM 230 × 230 · 5 corridas por algoritmo',
    );
  });

  it('da formato de Ecuador a distancia, σ, ventana y cómputo', () => {
    expect(textoKm(1248.4)).toBe('1.248 km');
    expect(textoKm(72.44, 1)).toBe('72,4 km');
    expect(textoDesviacion(14.2)).toBe('± 14');
    expect(textoDesviacion(null)).toBe('—');
    expect(textoPorcentaje(100)).toBe('100 %');
    expect(textoPorcentaje(97.24)).toBe('97,2 %');
    expect(textoComputo(142.4)).toBe('142 s');
    expect(textoComputo(0.42)).toBe('0,4 s');
    expect(textoComputo(60)).toBe('60 s');
  });

  it('nombra la brecha con signo y un decimal, y la mejor como 0 %', () => {
    expect(textoBrecha(0)).toBe('0 %');
    expect(textoBrecha(3)).toBe('+3,0 %');
    expect(textoBrecha(17.44)).toBe('+17,4 %');
  });

  it('nombra el rango de las corridas o "determinista" sin desviación', () => {
    expect(textoRango(aco)).toBe('3.501–3.552');
    expect(textoRango(ortools)).toBe('determinista');
  });

  it('ubica el rango y la media de cada algoritmo en la escala común de las corridas', () => {
    const escala = escalaCorridas(comparacionEjemplo.algoritmos);
    expect(escala.marcas).toHaveLength(5);
    expect([escala.marcas[0], escala.marcas[1], escala.marcas[4]]).toEqual(['3.501', '3.676', '4.202']);
    const posicion = escala.posicion(aco);
    expect(posicion.desde).toBeCloseTo(0);
    expect(posicion.ancho).toBeCloseTo(((3551.8 - 3501.3) / (4201.7 - 3501.3)) * 100);
    expect(posicion.media).toBeCloseTo(((3524.9 - 3501.3) / (4201.7 - 3501.3)) * 100);
    expect(escala.posicion(gwo).desde + escala.posicion(gwo).ancho).toBeCloseTo(100);
  });

  it('arma el texto de Friedman, Wilcoxon y Mann-Whitney y omite lo que no se calculó', () => {
    expect(textoEstadistica(comparacionEjemplo)).toBe(
      'Friedman χ² = 81,3 · p < 0,001. Wilcoxon ACO vs GWO: p = 0,002 (ACO mejor). ACO vs OR-Tools: p = 0,018 (ACO mejor). Mann-Whitney ACO vs GWO: U = 0 · p = 0,008 · A12 = 1.',
    );
    const sinPruebas = {
      ...comparacionEjemplo,
      estadistica: {
        friedman: null,
        wilcoxon: [{ contra: 'ortools', p: 0.4, mejor: 'ortools' }, { contra: 'gwo', p: 0.3, mejor: null }],
        mann_whitney: null,
      },
    };
    expect(textoEstadistica(sinPruebas)).toBe('Wilcoxon ACO vs OR-Tools: p = 0,4 (OR-Tools mejor). ACO vs GWO: p = 0,3.');
    expect(textoEstadistica({ ...sinPruebas, estadistica: { friedman: null, wilcoxon: [], mann_whitney: null } })).toBe('');
  });

  it('acepta mejor como booleano de ACO en Wilcoxon', () => {
    const booleano = {
      ...comparacionEjemplo,
      estadistica: { friedman: null, wilcoxon: [{ contra: 'ortools', p: 0.018, mejor: false }], mann_whitney: null },
    };
    expect(textoEstadistica(booleano)).toBe('Wilcoxon ACO vs OR-Tools: p = 0,018 (OR-Tools mejor).');
  });

  it('lista los días y vehículos con rutas de cualquier algoritmo, en orden', () => {
    expect(vistasRutas(comparacionEjemplo.algoritmos)).toEqual([
      { dia: 1, vehiculo: 1 },
      { dia: 1, vehiculo: 3 },
      { dia: 2, vehiculo: 1 },
      { dia: 2, vehiculo: 2 },
    ]);
    expect(textoVista({ dia: 1, vehiculo: 3 })).toBe('Día 1 · Vehículo 3');
    expect(rutasDeVista(aco.rutas, { dia: 1, vehiculo: 3 }).map((ruta) => ruta.numero)).toEqual([2]);
  });

  it('arma la leyenda de distancias del día y vehículo en el orden ACO, OR-Tools, CW y GWO', () => {
    expect(textoLeyenda(comparacionEjemplo.algoritmos, { dia: 1, vehiculo: 1 })).toBe(
      'ACO 72,4 km · OR-Tools 70,9 km · CW 76,8 km · GWO 81,2 km',
    );
    expect(textoLeyenda(comparacionEjemplo.algoritmos, { dia: 2, vehiculo: 2 })).toBe('OR-Tools 55 km');
    expect([cw, gwo].map((a) => colorAlgoritmo(a.algoritmo))).toEqual(['#E8710A', '#9334E6']);
  });
});
