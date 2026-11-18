import { Component, input } from '@angular/core';

@Component({
  selector: 'app-dato-resumen',
  templateUrl: './dato-resumen.html',
})
export class DatoResumen {
  readonly valor = input.required<string>();
  readonly etiqueta = input.required<string>();
}
