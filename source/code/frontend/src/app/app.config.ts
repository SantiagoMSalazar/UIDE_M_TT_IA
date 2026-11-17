import { ApplicationConfig, provideBrowserGlobalErrorListeners } from '@angular/core';
import { provideHttpClient } from '@angular/common/http';
import { provideRouter } from '@angular/router';
import { RepositorioSalud } from './aplicacion/repositorio-salud';
import { RepositorioSaludHttp } from './infraestructura/repositorio-salud-http';
import { routes } from './app.routes';

export const appConfig: ApplicationConfig = {
  providers: [
    provideBrowserGlobalErrorListeners(),
    provideRouter(routes),
    provideHttpClient(),
    { provide: RepositorioSalud, useClass: RepositorioSaludHttp },
  ],
};
