import { Corredor, EstadoVia, agruparPorProvincia } from './via';

/** Crea un corredor de prueba de la provincia dada con su estado efectivo. */
function corredor(id: string, provincia: string, estado: EstadoVia): Corredor {
  return {
    id,
    descripcion: `corredor ${id}`,
    provincia,
    estado_oficial: estado,
    estado_forzado: null,
    estado_efectivo: estado,
    observaciones: 'SN',
    consultado_en: '2026-11-20T12:00:00+00:00',
    geometria: [],
  };
}

describe('agruparPorProvincia', () => {
  it('pone Imbabura primero y las vecinas en orden alfabético, cada una con sus corredores en el orden recibido', () => {
    const grupos = agruparPorProvincia([
      corredor('a', 'PICHINCHA', 'HABILITADA'),
      corredor('b', 'IMBABURA', 'HABILITADA'),
      corredor('c', 'CARCHI', 'CERRADA'),
      corredor('d', 'PICHINCHA', 'CERRADA'),
    ]);
    expect(grupos.map((g) => [g.provincia, g.corredores.map((c) => c.id)])).toEqual([
      ['IMBABURA', ['b']],
      ['CARCHI', ['c']],
      ['PICHINCHA', ['a', 'd']],
    ]);
  });

  it('cuenta por provincia las habilitadas, las parciales (parcial o con restricción) y las cerradas', () => {
    const [sucumbios] = agruparPorProvincia([
      corredor('a', 'SUCUMBIOS', 'HABILITADA'),
      corredor('b', 'SUCUMBIOS', 'PARCIALMENTE HABILITADA'),
      corredor('c', 'SUCUMBIOS', 'HABILITADA CON RESTRICCIÓN VEHICULAR'),
      corredor('d', 'SUCUMBIOS', 'CERRADA'),
      corredor('e', 'SUCUMBIOS', 'HABILITADA'),
    ]);
    expect(sucumbios.conteo).toEqual({ habilitada: 2, parcial: 2, cerrada: 1 });
  });

  it('no cuenta los corredores que todavía no tienen estado y sin corredores no da grupos', () => {
    const sinEstado = { ...corredor('a', 'CARCHI', 'HABILITADA'), estado_oficial: null, estado_efectivo: null };
    expect(agruparPorProvincia([sinEstado as unknown as Corredor])[0].conteo).toEqual({ habilitada: 0, parcial: 0, cerrada: 0 });
    expect(agruparPorProvincia([])).toEqual([]);
  });
});
