import { Component, input, linkedSignal, output, signal } from '@angular/core';
import { form, max, min, required } from '@angular/forms/signals';
import { Bodega, bodegaPorDefecto } from '../../../dominio/bodega';
import { ErrorRuteo, PARAMETROS_POR_DEFECTO, ParametrosEjecucion, SolicitudEjecucion } from '../../../dominio/ejecucion';
import { CampoParametro } from '../../moleculas/campo-parametro/campo-parametro';

const CAMPOS: { nombre: keyof ParametrosEjecucion; etiqueta: string; minimo: number; maximo?: number }[] = [
  { nombre: 'vehiculos', etiqueta: 'Vehículos', minimo: 1 },
  { nombre: 'dias_habiles', etiqueta: 'Días hábiles', minimo: 1 },
  { nombre: 'max_escuelas_por_ruta', etiqueta: 'Máx. escuelas por ruta', minimo: 1 },
  { nombre: 'hormigas', etiqueta: 'Hormigas', minimo: 1, maximo: 100 },
  { nombre: 'iteraciones', etiqueta: 'Iteraciones', minimo: 1, maximo: 1000 },
  { nombre: 'semilla', etiqueta: 'Semilla', minimo: 0 },
];

@Component({
  selector: 'app-formulario-ejecucion',
  imports: [CampoParametro],
  templateUrl: './formulario-ejecucion.html',
})
export class FormularioEjecucion {
  readonly calculando = input(false);
  readonly erroresServidor = input<ErrorRuteo['campos']>({});
  readonly bodegas = input<Bodega[]>([]);
  readonly ejecutar = output<SolicitudEjecucion>();
  protected readonly campos = CAMPOS;
  protected readonly bodega = linkedSignal(() => bodegaPorDefecto(this.bodegas())?.id ?? null);
  protected readonly formulario = form(
    signal({ ...PARAMETROS_POR_DEFECTO }),
    (ruta) => {
      for (const { nombre, minimo, maximo } of CAMPOS) {
        required(ruta[nombre], { message: 'Obligatorio' });
        min(ruta[nombre], minimo, { message: `Mínimo ${minimo}` });
        if (maximo) max(ruta[nombre], maximo, { message: `Máximo ${maximo}` });
      }
    },
    { name: 'parametros' },
  );

  /** Recuerda la bodega elegida en el selector. */
  protected elegirBodega(evento: Event): void {
    this.bodega.set(Number((evento.target as HTMLSelectElement).value));
  }

  /** Emite los parámetros y, si hay, la bodega elegida cuando son válidos; si no, muestra los errores de cada campo. */
  protected enviar(evento: Event): void {
    evento.preventDefault();
    CAMPOS.forEach(({ nombre }) => this.formulario[nombre]().markAsTouched());
    if (!this.formulario().valid()) return;
    const bodega = this.bodega();
    this.ejecutar.emit(bodega === null ? this.formulario().value() : { ...this.formulario().value(), bodega });
  }
}
