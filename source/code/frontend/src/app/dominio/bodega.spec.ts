import { evaluarVerificacion, redondear, textoCoordenadas } from './bodega';
import { puntoBodega } from './ejecucion';

describe('evaluarVerificacion', () => {
  it('da por válido un punto conectado dentro de Imbabura y dice a cuántos metros está la vía', () => {
    expect(evaluarVerificacion({ dentro_imbabura: true, distancia_red_m: 12.4, conectada: true })).toEqual({
      valida: true,
      texto: 'Punto conectado a la red vial (OSRM) a 12 m. Dentro de Imbabura.',
    });
  });

  it('rechaza un punto fuera de Imbabura', () => {
    expect(evaluarVerificacion({ dentro_imbabura: false, distancia_red_m: 8, conectada: true })).toEqual({
      valida: false,
      texto: 'La bodega debe estar dentro de Imbabura.',
    });
  });

  it('rechaza un punto lejos de la red vial', () => {
    expect(evaluarVerificacion({ dentro_imbabura: true, distancia_red_m: 820, conectada: false })).toEqual({
      valida: false,
      texto: 'El punto está a más de 500 m de una vía. Acércalo a una calle.',
    });
  });
});

describe('coordenadas de la bodega', () => {
  it('muestran cinco decimales para copiarlas', () => {
    expect(textoCoordenadas({ latitud: 0.3517, longitud: -78.1222 })).toBe('0.35170, -78.12220');
  });

  it('se envían con seis decimales', () => {
    expect(redondear({ latitud: 0.351712345, longitud: -78.122298765 })).toEqual({ latitud: 0.351712, longitud: -78.122299 });
  });
});

describe('puntoBodega', () => {
  const geometrias = [{ numero: 1, coordenadas: [[0.3, -78.1], [0.31, -78.2]] as [number, number][] }];

  it('usa la bodega guardada en la ejecución', () => {
    const bodega = { id: 3, nombre: 'Bodega Norte', latitud: 0.4, longitud: -78.15, hora_salida: '06:30' };
    expect(puntoBodega(bodega, geometrias)).toEqual([0.4, -78.15]);
  });

  it('sin bodega guardada usa el primer punto de las geometrías', () => {
    expect(puntoBodega(null, geometrias)).toEqual([0.3, -78.1]);
  });

  it('sin bodega ni geometrías no hay punto', () => {
    expect(puntoBodega(null, [])).toBeUndefined();
  });
});
