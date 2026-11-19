import { Component, inject, signal } from '@angular/core';
import { Router } from '@angular/router';
import { switchMap } from 'rxjs';
import { ServicioInicio } from '../../../aplicacion/servicio-inicio';
import { ServicioSesion } from '../../../aplicacion/servicio-sesion';
import { Credenciales, ErrorSesion } from '../../../dominio/sesion';
import { Marca } from '../../atomos/marca/marca';
import { FormularioIngreso } from '../../organismos/formulario-ingreso/formulario-ingreso';
import { MapaDecorativo } from '../../organismos/mapa-decorativo/mapa-decorativo';
import { PlantillaIngreso } from '../../plantillas/plantilla-ingreso/plantilla-ingreso';

@Component({
  selector: 'app-pagina-ingreso',
  imports: [PlantillaIngreso, MapaDecorativo, Marca, FormularioIngreso],
  templateUrl: './pagina-ingreso.html',
})
export class PaginaIngreso {
  private readonly sesion = inject(ServicioSesion);
  private readonly inicio = inject(ServicioInicio);
  private readonly router = inject(Router);
  protected readonly enviando = signal(false);
  protected readonly error = signal<ErrorSesion | null>(null);

  /** Inicia sesión una sola vez a la vez y, al lograrlo, lleva al usuario a su página inicial. */
  protected ingresar(credenciales: Credenciales): void {
    if (this.enviando()) return;
    this.enviando.set(true);
    this.error.set(null);
    this.sesion
      .ingresar(credenciales)
      .pipe(switchMap((usuario) => this.inicio.paginaInicial(usuario)))
      .subscribe({
        next: (pagina) => {
          this.enviando.set(false);
          this.router.navigateByUrl(pagina);
        },
        error: (error: ErrorSesion) => {
          this.enviando.set(false);
          this.error.set(error);
        },
      });
  }
}
