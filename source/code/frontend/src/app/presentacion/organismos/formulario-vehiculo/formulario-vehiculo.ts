import { Component, effect, input, output, signal, untracked } from '@angular/core';
import { FormField, form, validate } from '@angular/forms/signals';
import {
  CAPACIDAD_MAXIMA,
  CAPACIDAD_MINIMA,
  DatosVehiculo,
  ErrorVehiculo,
  MENSAJES_VEHICULO,
  PATRON_PLACA,
  TIPOS_VEHICULO,
  VEHICULO_NUEVO,
  normalizarVehiculo,
} from '../../../dominio/vehiculo';

type CampoValidado = keyof typeof MENSAJES_VEHICULO;

/** Error de validación con el mensaje del campo cuando la condición no se cumple. */
function exigir(cumple: boolean, campo: CampoValidado) {
  return cumple ? null : { kind: campo, message: MENSAJES_VEHICULO[campo] };
}

/** Indica si el texto, sin espacios en los extremos, tiene entre 1 y el máximo de caracteres. */
function largoValido(texto: string, maximo: number): boolean {
  const largo = texto.trim().length;
  return largo >= 1 && largo <= maximo;
}

@Component({
  selector: 'app-formulario-vehiculo',
  imports: [FormField],
  templateUrl: './formulario-vehiculo.html',
})
export class FormularioVehiculo {
  readonly inicial = input<DatosVehiculo>(VEHICULO_NUEVO);
  readonly enviando = input(false);
  readonly error = input<ErrorVehiculo | null>(null);
  readonly textoConfirmar = input('Agregar vehículo');
  readonly cancelable = input(false);
  readonly guardar = output<DatosVehiculo>();
  readonly cancelar = output<void>();
  protected readonly tipos = TIPOS_VEHICULO;
  protected readonly formulario = form(
    signal<DatosVehiculo>({ ...VEHICULO_NUEVO }),
    (ruta) => {
      validate(ruta.nombre, ({ value }) => exigir(largoValido(value(), 40), 'nombre'));
      validate(ruta.tipo, ({ value }) => exigir(TIPOS_VEHICULO.includes(value()), 'tipo'));
      validate(ruta.placa, ({ value }) => exigir(PATRON_PLACA.test(value().trim()), 'placa'));
      validate(ruta.conductor, ({ value }) => exigir(largoValido(value(), 80), 'conductor'));
      validate(ruta.capacidad_kits, ({ value }) =>
        exigir(Number.isInteger(value()) && value() >= CAPACIDAD_MINIMA && value() <= CAPACIDAD_MAXIMA, 'capacidad_kits'),
      );
    },
    { name: 'vehiculo' },
  );

  /** Carga los datos iniciales en el formulario y lo deja sin tocar cada vez que cambian. */
  constructor() {
    effect(() => {
      const inicial = this.inicial();
      untracked(() => this.formulario().reset({ ...inicial }));
    });
  }

  /** Mensaje de error del campo: primero el de validación tras tocarlo y, si no hay, el del backend. */
  protected mensaje(campo: CampoValidado): string | undefined {
    const estado = this.formulario[campo]();
    return (estado.touched() && estado.errors()[0]?.message) || this.error()?.campos[campo];
  }

  /** Emite el vehículo con la placa en mayúsculas si es válido; si no, muestra los errores de cada campo. */
  protected enviar(evento: Event): void {
    evento.preventDefault();
    (Object.keys(MENSAJES_VEHICULO) as CampoValidado[]).forEach((campo) => this.formulario[campo]().markAsTouched());
    if (this.formulario().valid() && !this.enviando()) this.guardar.emit(normalizarVehiculo(this.formulario().value()));
  }
}
