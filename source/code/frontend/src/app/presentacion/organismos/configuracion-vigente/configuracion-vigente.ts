import { Component, computed, input, output } from '@angular/core';
import { Configuracion, DatosConfiguracion, ErrorConfiguracion, textoDiasHabiles } from '../../../dominio/configuracion';

@Component({
  selector: 'app-configuracion-vigente',
  templateUrl: './configuracion-vigente.html',
})
export class ConfiguracionVigente {
  readonly configuracion = input.required<Configuracion>();
  readonly errores = input<ErrorConfiguracion['campos']>({});
  readonly guardando = input(false);
  readonly guardar = output<DatosConfiguracion>();
  protected readonly ciclo = computed(() => textoDiasHabiles(this.configuracion().dias_habiles));
  protected readonly parametros = computed(() => {
    const { hormigas, iteraciones, alfa, beta, rho, p_mejor } = this.configuracion().aco;
    return Object.entries({ Hormigas: hormigas, Iteraciones: iteraciones, α: alfa, β: beta, ρ: rho, p_mejor }).map(
      ([etiqueta, valor]) => ({ etiqueta, valor: valor.toLocaleString('es-EC', { maximumFractionDigits: 4 }) }),
    );
  });

  /** Convierte el valor del campo en número, o en null si está vacío para que el backend lo rechace en vez de guardar 0. */
  protected numeroOVacio(valor: string): number | null {
    return valor.trim() === "" ? null : +valor;
  }
}
