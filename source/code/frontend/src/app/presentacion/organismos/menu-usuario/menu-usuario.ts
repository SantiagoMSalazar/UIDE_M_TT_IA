import { Component, computed, inject, signal } from '@angular/core';
import { Router } from '@angular/router';
import { ServicioSesion } from '../../../aplicacion/servicio-sesion';
import { iniciales, nombreRol } from '../../../dominio/sesion';

@Component({
  selector: 'app-menu-usuario',
  templateUrl: './menu-usuario.html',
})
export class MenuUsuario {
  private readonly sesion = inject(ServicioSesion);
  private readonly router = inject(Router);
  protected readonly usuario = this.sesion.usuario;
  protected readonly abierto = signal(false);
  protected readonly iniciales = computed(() => {
    const usuario = this.usuario();
    return usuario ? iniciales(usuario) : '';
  });
  protected readonly rol = computed(() => {
    const usuario = this.usuario();
    return usuario ? nombreRol(usuario.rol) : '';
  });

  /** Abre o cierra el menú del avatar. */
  protected alternar(): void {
    this.abierto.update((abierto) => !abierto);
  }

  /** Cierra el menú y lleva a la página indicada. */
  protected irA(pagina: string): void {
    this.abierto.set(false);
    this.router.navigateByUrl(pagina);
  }

  /** Cierra la sesión en el backend y lleva a /ingresar. */
  protected cerrarSesion(): void {
    this.sesion.salir().subscribe(() => this.router.navigateByUrl('/ingresar'));
  }
}
