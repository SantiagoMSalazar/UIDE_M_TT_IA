import { Injectable, inject, signal } from '@angular/core';
import { Observable, of, tap } from 'rxjs';
import { Credenciales, Usuario } from '../dominio/sesion';
import { RepositorioSesion } from './repositorio-sesion';

@Injectable({ providedIn: 'root' })
export class ServicioSesion {
  private readonly repositorio = inject(RepositorioSesion);
  private readonly actual = signal<Usuario | null | undefined>(undefined);
  readonly usuario = this.actual.asReadonly();

  /** Entrega el usuario de la sesión; solo pregunta al backend la primera vez. */
  comprobar(): Observable<Usuario | null> {
    const conocido = this.actual();
    if (conocido !== undefined) return of(conocido);
    return this.repositorio.consultar().pipe(tap((usuario) => this.actual.set(usuario)));
  }

  /** Inicia sesión y recuerda al usuario. */
  ingresar(credenciales: Credenciales): Observable<Usuario> {
    return this.repositorio.ingresar(credenciales).pipe(tap((usuario) => this.actual.set(usuario)));
  }

  /** Cierra la sesión en el backend y olvida al usuario. */
  salir(): Observable<void> {
    return this.repositorio.salir().pipe(tap(() => this.olvidar()));
  }

  /** Olvida al usuario sin llamar al backend, por ejemplo cuando la API responde 401. */
  olvidar(): void {
    this.actual.set(null);
  }
}
