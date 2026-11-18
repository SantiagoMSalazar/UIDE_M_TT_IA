import { Component, input, output } from '@angular/core';

@Component({
  selector: 'app-chip',
  templateUrl: './chip.html',
})
export class Chip {
  readonly activo = input(false);
  readonly elegir = output();
}
