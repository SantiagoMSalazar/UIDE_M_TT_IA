import { textoDiasHabiles } from './configuracion';

describe('textoDiasHabiles', () => {
  it('nombra los días hábiles del ciclo en plural y en singular', () => {
    expect(textoDiasHabiles(15)).toBe('15 días hábiles');
    expect(textoDiasHabiles(60)).toBe('60 días hábiles');
    expect(textoDiasHabiles(1)).toBe('1 día hábil');
  });
});
