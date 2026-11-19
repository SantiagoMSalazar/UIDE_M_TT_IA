import { Component, computed, input, linkedSignal, output, signal } from '@angular/core';
import { FormField, form, maxLength, required, validate } from '@angular/forms/signals';
import {
  Coordenadas,
  DatosBodega,
  ErrorBodega,
  HORA_LIMITE,
  ResultadoVerificacion,
  textoCoordenadas,
} from '../../../dominio/bodega';
import { AvisoVerificacion } from '../../moleculas/aviso-verificacion/aviso-verificacion';

type CamposBodega = Pick<DatosBodega, 'nombre' | 'hora_salida'>;

@Component({
  selector: 'app-formulario-bodega',
  imports: [FormField, AvisoVerificacion],
  templateUrl: './formulario-bodega.html',
})
export class FormularioBodega {
  readonly inicial = input.required<CamposBodega>();
  readonly coordenadas = input.required<Coordenadas>();
  readonly verificacion = input<ResultadoVerificacion | null>(null);
  readonly enviando = input(false);
  readonly error = input<ErrorBodega | null>(null);
  readonly textoConfirmar = input('Confirmar bodega');
  readonly cancelable = input(false);
  readonly guardar = output<CamposBodega>();
  readonly usarUbicacion = output<void>();
  readonly cancelar = output<void>();
  protected readonly copiado = signal(false);
  protected readonly texto = computed(() => textoCoordenadas(this.coordenadas()));
  protected readonly formulario = form(
    linkedSignal(() => ({ ...this.inicial() })),
    (ruta) => {
      required(ruta.nombre, { message: 'Escribe el nombre de la bodega.' });
      maxLength(ruta.nombre, 80, { message: 'Máximo 80 caracteres.' });
      required(ruta.hora_salida, { message: 'Escribe la hora de salida.' });
      validate(ruta.hora_salida, ({ value }) =>
        value() >= HORA_LIMITE ? { kind: 'hora_limite', message: `La hora de salida debe ser anterior a las ${HORA_LIMITE}.` } : null,
      );
    },
    { name: 'bodega' },
  );

  /** Mensaje de error del campo: primero el de validación tras tocarlo y, si no hay, el del backend. */
  protected mensaje(campo: keyof CamposBodega): string | undefined {
    const estado = this.formulario[campo]();
    return (estado.touched() && estado.errors()[0]?.message) || this.error()?.campos[campo];
  }

  /** Copia las coordenadas del pin al portapapeles. */
  protected copiar(): void {
    navigator.clipboard?.writeText(this.texto()).then(() => this.copiado.set(true));
  }

  /** Emite el nombre y la hora si son válidos y el punto pasó la verificación; si no, muestra los errores de cada campo. */
  protected enviar(evento: Event): void {
    evento.preventDefault();
    this.formulario.nombre().markAsTouched();
    this.formulario.hora_salida().markAsTouched();
    if (this.formulario().valid() && this.verificacion()?.valida && !this.enviando()) this.guardar.emit(this.formulario().value());
  }
}
