import { ApplicationConfig, provideBrowserGlobalErrorListeners } from '@angular/core';
import { provideHttpClient } from '@angular/common/http';
import { provideRouter, withComponentInputBinding } from '@angular/router';
import { RepositorioEjecuciones } from './aplicacion/repositorio-ejecuciones';
import { RepositorioSalud } from './aplicacion/repositorio-salud';
import { RepositorioEjecucionesHttp } from './infraestructura/repositorio-ejecuciones-http';
import { RepositorioSaludHttp } from './infraestructura/repositorio-salud-http';
import { routes } from './app.routes';

export const appConfig: ApplicationConfig = {
  providers: [
    provideBrowserGlobalErrorListeners(),
    provideRouter(routes, withComponentInputBinding()),
    provideHttpClient(),
    { provide: RepositorioSalud, useClass: RepositorioSaludHttp },
    { provide: RepositorioEjecuciones, useClass: RepositorioEjecucionesHttp },
  ],
};
