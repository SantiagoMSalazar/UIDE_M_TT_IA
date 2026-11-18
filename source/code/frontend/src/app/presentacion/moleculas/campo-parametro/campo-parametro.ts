import { Component, computed, input } from '@angular/core';
import { FieldTree, FormField } from '@angular/forms/signals';

@Component({
  selector: 'app-campo-parametro',
  imports: [FormField],
  templateUrl: './campo-parametro.html',
})
export class CampoParametro {
  readonly etiqueta = input.required<string>();
  readonly campo = input.required<FieldTree<number>>();
  readonly errorServidor = input<string>();
  protected readonly mensaje = computed(() => {
    const estado = this.campo()();
    return (estado.touched() && estado.errors()[0]?.message) || this.errorServidor();
  });
}
