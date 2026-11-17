import { HttpClient, HttpErrorResponse } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable, catchError, of, throwError } from 'rxjs';
import { RepositorioSalud } from '../aplicacion/repositorio-salud';
import { ReporteSalud } from '../dominio/salud';

@Injectable()
export class RepositorioSaludHttp extends RepositorioSalud {
  private readonly http = inject(HttpClient);

  /** Consulta GET /api/salud/ y trata el 503 con reporte como un reporte válido. */
  consultar(): Observable<ReporteSalud> {
    return this.http
      .get<ReporteSalud>('/api/salud/')
      .pipe(
        catchError((error: HttpErrorResponse) =>
          error.status === 503 && error.error?.componentes
            ? of(error.error as ReporteSalud)
            : throwError(() => error),
        ),
      );
  }
}
