import { Component, input, output, signal } from '@angular/core';
import { FormField, form, required } from '@angular/forms/signals';
import { Credenciales, ErrorSesion, MENSAJE_CUENTA } from '../../../dominio/sesion';

@Component({
  selector: 'app-formulario-ingreso',
  imports: [FormField],
  templateUrl: './formulario-ingreso.html',
})
export class FormularioIngreso {
  readonly enviando = input(false);
  readonly error = input<ErrorSesion | null>(null);
  readonly ingresar = output<Credenciales>();
  protected readonly visible = signal(false);
  protected readonly aviso = signal<string | null>(null);
  protected readonly formulario = form(
    signal<Credenciales>({ identificador: '', contrasena: '', recordar: true }),
    (ruta) => {
      required(ruta.identificador, { message: 'Escribe tu correo institucional o RUC.' });
      required(ruta.contrasena, { message: 'Escribe tu contraseña.' });
    },
    { name: 'ingreso' },
  );

  /** Mensaje de error del campo: primero el de validación tras tocarlo y, si no hay, el del backend. */
  protected mensaje(campo: 'identificador' | 'contrasena'): string | undefined {
    const estado = this.formulario[campo]();
    return (estado.touched() && estado.errors()[0]?.message) || this.error()?.campos[campo];
  }

  /** Muestra u oculta la contraseña. */
  protected alternarVisible(): void {
    this.visible.update((visible) => !visible);
  }

  /** Muestra cómo recuperar o solicitar la cuenta, sin enviar correos. */
  protected mostrarAvisoCuenta(): void {
    this.aviso.set(MENSAJE_CUENTA);
  }

  /** Emite las credenciales si son válidas; si no, muestra los errores de cada campo. */
  protected enviar(evento: Event): void {
    evento.preventDefault();
    this.formulario.identificador().markAsTouched();
    this.formulario.contrasena().markAsTouched();
    if (this.formulario().valid()) this.ingresar.emit(this.formulario().value());
  }
}
