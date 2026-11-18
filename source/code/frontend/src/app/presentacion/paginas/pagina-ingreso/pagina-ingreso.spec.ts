import { Component } from '@angular/core';
import { ComponentFixture, TestBed } from '@angular/core/testing';
import { Router, provideRouter } from '@angular/router';
import { Observable, Subject, of, throwError } from 'rxjs';
import { RepositorioBodegas } from '../../../aplicacion/repositorio-bodegas';
import { RepositorioSesion } from '../../../aplicacion/repositorio-sesion';
import { Bodega } from '../../../dominio/bodega';
import { ServicioSesion } from '../../../aplicacion/servicio-sesion';
import { Credenciales, Usuario } from '../../../dominio/sesion';
import { MapaDecorativo } from '../../organismos/mapa-decorativo/mapa-decorativo';
import { PaginaIngreso } from './pagina-ingreso';

@Component({ selector: 'app-mapa-decorativo', template: '' })
class MapaFalso {}

const usuario: Usuario = { identificador: 'logistica@alimentosandinos.ec', nombre: 'Alimentos Andinos', rol: 'proveedor' };

const MENSAJE = 'Contacta al especialista TI de la Coordinación Zonal 1 para recuperar o solicitar tu cuenta.';

const bodega: Bodega = { id: 1, nombre: 'Bodega Central', latitud: 0.35, longitud: -78.12, hora_salida: '07:00', principal: true };

/** Renderiza la página con un backend que responde el inicio de sesión y las bodegas del proveedor. */
async function renderizar(
  ingresar: (credenciales: Credenciales) => Observable<Usuario> = () => of(usuario),
  bodegas: Bodega[] = [bodega],
) {
  const repositorio = { consultar: vi.fn(() => of(null)), ingresar: vi.fn(ingresar), salir: vi.fn() };
  TestBed.configureTestingModule({
    imports: [PaginaIngreso],
    providers: [
      provideRouter([]),
      { provide: RepositorioSesion, useValue: repositorio },
      { provide: RepositorioBodegas, useValue: { listar: () => of(bodegas) } },
    ],
  });
  TestBed.overrideComponent(PaginaIngreso, { remove: { imports: [MapaDecorativo] }, add: { imports: [MapaFalso] } });
  const navegar = vi.spyOn(TestBed.inject(Router), 'navigateByUrl').mockResolvedValue(true);
  const fixture = TestBed.createComponent(PaginaIngreso);
  await fixture.whenStable();
  return { fixture, pagina: fixture.nativeElement as HTMLElement, repositorio, navegar };
}

/** Campo del formulario de ingreso por su nombre. */
function campo(pagina: HTMLElement, nombre: keyof Credenciales): HTMLInputElement {
  return pagina.querySelector<HTMLInputElement>(`input[name="ingreso.${nombre}"]`)!;
}

/** Escribe un valor en el campo indicado. */
function escribir(pagina: HTMLElement, nombre: keyof Credenciales, valor: string): void {
  const entrada = campo(pagina, nombre);
  entrada.value = valor;
  entrada.dispatchEvent(new Event('input'));
}

/** Llena las credenciales y envía el formulario. */
async function ingresar(fixture: ComponentFixture<PaginaIngreso>, contrasena = 'secreta-123'): Promise<void> {
  const pagina = fixture.nativeElement as HTMLElement;
  escribir(pagina, 'identificador', 'logistica@alimentosandinos.ec');
  escribir(pagina, 'contrasena', contrasena);
  pagina.querySelector('form')!.dispatchEvent(new Event('submit', { cancelable: true }));
  await fixture.whenStable();
}

/** Botón de la página cuyo texto es el indicado. */
function boton(pagina: HTMLElement, texto: string): HTMLButtonElement {
  return [...pagina.querySelectorAll<HTMLButtonElement>('button')].find((b) => b.textContent!.trim() === texto)!;
}

describe('PaginaIngreso', () => {
  it('muestra el formulario del mockup', async () => {
    const { pagina } = await renderizar();
    const texto = pagina.textContent!;
    expect(texto).toContain('PlanEscolar');
    expect(texto).toContain('Iniciar sesión');
    expect(texto).toContain('Correo institucional o RUC');
    expect(texto).toContain('Contraseña');
    expect(texto).toContain('Mantener la sesión iniciada');
    expect(texto).toContain('Tu perfil define lo que ves');
    expect(campo(pagina, 'recordar').checked).toBe(true);
    expect(boton(pagina, 'Ingresar')).toBeDefined();
  });

  it('envía identificador, contrasena y recordar, y navega a la página inicial', async () => {
    const { fixture, repositorio, navegar } = await renderizar();
    await ingresar(fixture);
    expect(repositorio.ingresar).toHaveBeenCalledWith({
      identificador: 'logistica@alimentosandinos.ec',
      contrasena: 'secreta-123',
      recordar: true,
    });
    expect(navegar).toHaveBeenCalledWith('/rutas');
    expect(TestBed.inject(ServicioSesion).usuario()).toEqual(usuario);
  });

  it('lleva al proveedor sin bodegas a /bodegas al ingresar', async () => {
    const { fixture, navegar } = await renderizar(undefined, []);
    await ingresar(fixture);
    expect(navegar).toHaveBeenCalledWith('/bodegas');
  });

  it('envía recordar en false si se desmarca "Mantener la sesión iniciada"', async () => {
    const { fixture, pagina, repositorio } = await renderizar();
    campo(pagina, 'recordar').click();
    await ingresar(fixture);
    expect(repositorio.ingresar).toHaveBeenCalledWith(expect.objectContaining({ recordar: false }));
  });

  it('muestra el error del backend en el formulario sin navegar', async () => {
    const { fixture, pagina, navegar } = await renderizar(() =>
      throwError(() => ({ mensaje: 'Correo, RUC o contraseña incorrectos.', campos: {} })),
    );
    await ingresar(fixture, 'equivocada');
    expect(pagina.querySelector('form .mensaje-error')?.textContent).toContain('Correo, RUC o contraseña incorrectos.');
    expect(navegar).not.toHaveBeenCalled();
    expect(boton(pagina, 'Ingresar').disabled).toBe(false);
  });

  it('muestra los errores por campo del backend junto a cada campo', async () => {
    const { fixture, pagina } = await renderizar(() =>
      throwError(() => ({ mensaje: 'Revisa los campos marcados.', campos: { contrasena: 'Este campo es requerido.' } })),
    );
    await ingresar(fixture);
    expect(campo(pagina, 'contrasena').closest('.campo')?.textContent).toContain('Este campo es requerido.');
  });

  it('pide los campos vacíos sin llamar al backend', async () => {
    const { fixture, pagina, repositorio } = await renderizar();
    pagina.querySelector('form')!.dispatchEvent(new Event('submit', { cancelable: true }));
    await fixture.whenStable();
    expect(repositorio.ingresar).not.toHaveBeenCalled();
    expect([...pagina.querySelectorAll('.campo__error')].map((error) => error.textContent!.trim())).toEqual([
      'Escribe tu correo institucional o RUC.',
      'Escribe tu contraseña.',
    ]);
  });

  it('bloquea un segundo envío mientras ingresa', async () => {
    const respuesta = new Subject<Usuario>();
    const { fixture, pagina, repositorio } = await renderizar(() => respuesta);
    await ingresar(fixture);
    await ingresar(fixture);
    expect(repositorio.ingresar).toHaveBeenCalledTimes(1);
    expect(pagina.querySelector<HTMLButtonElement>('button[type="submit"]')!.disabled).toBe(true);
  });

  it('muestra y oculta la contraseña', async () => {
    const { fixture, pagina } = await renderizar();
    const ver = pagina.querySelector<HTMLButtonElement>('button[aria-label="Mostrar contraseña"]')!;
    expect(campo(pagina, 'contrasena').type).toBe('password');
    ver.click();
    await fixture.whenStable();
    expect(campo(pagina, 'contrasena').type).toBe('text');
    expect(ver.getAttribute('aria-label')).toBe('Ocultar contraseña');
    ver.click();
    await fixture.whenStable();
    expect(campo(pagina, 'contrasena').type).toBe('password');
  });

  it('muestra el mensaje de cuenta con "¿Olvidaste tu contraseña?"', async () => {
    const { fixture, pagina } = await renderizar();
    expect(pagina.textContent).not.toContain(MENSAJE);
    boton(pagina, '¿Olvidaste tu contraseña?').click();
    await fixture.whenStable();
    expect(pagina.querySelector('[role="status"]')?.textContent?.trim()).toBe(MENSAJE);
  });

  it('muestra el mensaje de cuenta con "Solicitar acceso"', async () => {
    const { fixture, pagina, repositorio } = await renderizar();
    boton(pagina, 'Solicitar acceso').click();
    await fixture.whenStable();
    expect(pagina.querySelector('[role="status"]')?.textContent?.trim()).toBe(MENSAJE);
    expect(repositorio.ingresar).not.toHaveBeenCalled();
  });
});
