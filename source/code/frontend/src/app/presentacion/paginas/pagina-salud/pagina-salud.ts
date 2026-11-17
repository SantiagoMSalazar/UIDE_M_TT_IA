import { Component, OnInit, inject, signal } from '@angular/core';
import { RepositorioSalud } from '../../../aplicacion/repositorio-salud';
import { ReporteSalud } from '../../../dominio/salud';
import { IndicadorEstado } from '../../atomos/indicador-estado/indicador-estado';
import { TarjetaComponente } from '../../moleculas/tarjeta-componente/tarjeta-componente';

@Component({
  selector: 'app-pagina-salud',
  imports: [IndicadorEstado, TarjetaComponente],
  templateUrl: './pagina-salud.html',
})
export class PaginaSalud implements OnInit {
  private readonly repositorio = inject(RepositorioSalud);
  protected readonly reporte = signal<ReporteSalud | undefined>(undefined);
  protected readonly fallo = signal(false);

  /** Solicita el reporte de salud al abrir la página. */
  ngOnInit(): void {
    this.repositorio.consultar().subscribe({
      next: (reporte) => this.reporte.set(reporte),
      error: () => this.fallo.set(true),
    });
  }
}
