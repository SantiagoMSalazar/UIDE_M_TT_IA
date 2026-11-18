export type Rol = 'proveedor' | 'especialista_ti';

export interface Usuario {
  identificador: string;
  nombre: string;
  rol: Rol;
}

export interface Credenciales {
  identificador: string;
  contrasena: string;
  recordar: boolean;
}

export interface ErrorSesion {
  mensaje: string;
  campos: Partial<Record<keyof Credenciales, string>>;
}

export const MENSAJE_CUENTA =
  'Contacta al especialista TI de la Coordinación Zonal 1 para recuperar o solicitar tu cuenta.';

const NOMBRES_ROL: Record<Rol, string> = {
  proveedor: 'Proveedor',
  especialista_ti: 'Especialista TI',
};

/** Nombre visible del perfil del usuario. */
export function nombreRol(rol: Rol): string {
  return NOMBRES_ROL[rol];
}

/** Iniciales del avatar: la primera letra de las dos primeras palabras del nombre, o del identificador si no hay nombre. */
export function iniciales(usuario: Usuario): string {
  const palabras = usuario.nombre.trim().split(/\s+/).filter(Boolean);
  const letras = palabras.length ? palabras.slice(0, 2).map((palabra) => palabra[0]) : [usuario.identificador[0] ?? ''];
  return letras.join('').toUpperCase();
}

/** Página a la que entra el usuario al iniciar sesión o al abrir /ingresar con la sesión vigente; hoy ambos perfiles entran a /rutas. */
export function paginaInicial(_usuario: Usuario): string {
  return '/rutas';
}
