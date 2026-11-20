import { ApplicationConfig, provideBrowserGlobalErrorListeners } from '@angular/core';
import { provideHttpClient, withInterceptors, withXsrfConfiguration } from '@angular/common/http';
import { provideRouter, withComponentInputBinding } from '@angular/router';
import { RepositorioBodegas } from './aplicacion/repositorio-bodegas';
import { RepositorioCiclo } from './aplicacion/repositorio-ciclo';
import { RepositorioComparaciones } from './aplicacion/repositorio-comparaciones';
import { RepositorioConfiguracion } from './aplicacion/repositorio-configuracion';
import { RepositorioEjecuciones } from './aplicacion/repositorio-ejecuciones';
import { RepositorioSalud } from './aplicacion/repositorio-salud';
import { RepositorioSesion } from './aplicacion/repositorio-sesion';
import { RepositorioVehiculos } from './aplicacion/repositorio-vehiculos';
import { RepositorioVias } from './aplicacion/repositorio-vias';
import { interceptorSesion } from './infraestructura/interceptor-sesion';
import { RepositorioBodegasHttp } from './infraestructura/repositorio-bodegas-http';
import { RepositorioCicloHttp } from './infraestructura/repositorio-ciclo-http';
import { RepositorioComparacionesHttp } from './infraestructura/repositorio-comparaciones-http';
import { RepositorioConfiguracionHttp } from './infraestructura/repositorio-configuracion-http';
import { RepositorioEjecucionesHttp } from './infraestructura/repositorio-ejecuciones-http';
import { RepositorioSaludHttp } from './infraestructura/repositorio-salud-http';
import { RepositorioSesionHttp } from './infraestructura/repositorio-sesion-http';
import { RepositorioVehiculosHttp } from './infraestructura/repositorio-vehiculos-http';
import { RepositorioViasHttp } from './infraestructura/repositorio-vias-http';
import { routes } from './app.routes';

export const appConfig: ApplicationConfig = {
  providers: [
    provideBrowserGlobalErrorListeners(),
    provideRouter(routes, withComponentInputBinding()),
    provideHttpClient(
      withXsrfConfiguration({ cookieName: 'csrftoken', headerName: 'X-CSRFToken' }),
      withInterceptors([interceptorSesion]),
    ),
    { provide: RepositorioSalud, useClass: RepositorioSaludHttp },
    { provide: RepositorioEjecuciones, useClass: RepositorioEjecucionesHttp },
    { provide: RepositorioVias, useClass: RepositorioViasHttp },
    { provide: RepositorioSesion, useClass: RepositorioSesionHttp },
    { provide: RepositorioBodegas, useClass: RepositorioBodegasHttp },
    { provide: RepositorioVehiculos, useClass: RepositorioVehiculosHttp },
    { provide: RepositorioConfiguracion, useClass: RepositorioConfiguracionHttp },
    { provide: RepositorioComparaciones, useClass: RepositorioComparacionesHttp },
    { provide: RepositorioCiclo, useClass: RepositorioCicloHttp },
  ],
};
