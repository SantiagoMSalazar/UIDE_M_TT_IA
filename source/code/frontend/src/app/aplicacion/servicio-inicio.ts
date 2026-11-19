import { Injectable, inject } from '@angular/core';
import { Observable, catchError, map, of } from 'rxjs';
import { Usuario } from '../dominio/sesion';
import { RepositorioBodegas } from './repositorio-bodegas';

@Injectable({ providedIn: 'root' })
export class ServicioInicio {
  private readonly bodegas = inject(RepositorioBodegas);

  /** Página a la que entra el usuario: el proveedor sin bodegas a /bodegas; con bodegas, o si no se pueden consultar, y el especialista TI a /rutas. */
  paginaInicial(usuario: Usuario): Observable<string> {
    if (usuario.rol !== 'proveedor') return of('/rutas');
    return this.bodegas.listar().pipe(
      map((bodegas) => (bodegas.length ? '/rutas' : '/bodegas')),
      catchError(() => of('/rutas')),
    );
  }
}
