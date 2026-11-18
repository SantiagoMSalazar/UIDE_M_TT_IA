import { Observable } from 'rxjs';
import { Credenciales, Usuario } from '../dominio/sesion';

export abstract class RepositorioSesion {
  /** Consulta el usuario de la sesión vigente; entrega null si no hay sesión. */
  abstract consultar(): Observable<Usuario | null>;

  /** Inicia sesión con las credenciales y entrega el usuario. */
  abstract ingresar(credenciales: Credenciales): Observable<Usuario>;

  /** Cierra la sesión vigente. */
  abstract salir(): Observable<void>;
}
