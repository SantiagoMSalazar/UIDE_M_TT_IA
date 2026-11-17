import { Component, input, output } from '@angular/core';
import { Chip } from '../../atomos/chip/chip';

@Component({
  selector: 'app-filtro-dias',
  imports: [Chip],
  templateUrl: './filtro-dias.html',
})
export class FiltroDias {
  readonly dias = input.required<number[]>();
  readonly dia = input<number | null>(null);
  readonly elegir = output<number | null>();
}
