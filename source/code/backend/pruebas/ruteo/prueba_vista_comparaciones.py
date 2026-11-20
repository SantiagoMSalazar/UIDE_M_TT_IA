"""Pruebas de los endpoints /api/ruteo/comparaciones/ con las comparaciones, la configuración y OSRM en memoria."""
from dataclasses import replace
from datetime import UTC, datetime

import pytest
from django.urls import resolve
from rest_framework.test import APIClient, APIRequestFactory

from cuentas.dominio.perfiles import Perfil
from pruebas.cuentas.apoyo import autenticar
from pruebas.ruteo.prueba_comparaciones import COMPARACION, RepositorioComparacionesMemoria
from pruebas.ruteo.prueba_configuracion import RepositorioConfiguracionMemoria
from pruebas.ruteo.prueba_ejecutar_ruteo import ESCUELAS, velocidades
from pruebas.ruteo.prueba_geometria import FuenteCaida, FuenteRecta
from ruteo.aplicacion.comparaciones import ConsultarComparaciones
from ruteo.aplicacion.configuracion import GestionarConfiguracion
from ruteo.dominio.aco import ParametrosAco
from ruteo.dominio.configuracion import Configuracion
from ruteo.presentacion.vistas_comparaciones import (
    VistaComparacion, VistaComparaciones, VistaCsvComparacion, VistaGeometriasComparacion, VistaPublicarComparacion,
)

SIN_ACCESO = {"detalle": "Tu perfil no tiene acceso a esta sección."}
NO_EXISTE = {"detalle": "No existe la comparación 9."}
ALGORITMO_INVALIDO = {"algoritmo": ["Elige aco, gwo, clarke_wright u ortools."]}
ACO = {"hormigas": 30, "iteraciones": 200, "alfa": 1.5, "beta": 3.0, "rho": 0.1, "p_mejor": 0.2, "semilla": 0}
SEGUNDA = replace(COMPARACION, id=2, creada=datetime(2026, 5, 9, 10, 30, tzinfo=UTC), parametros=ParametrosAco(), instituciones=229)


def parada(indice: int, fin: str, kits: int) -> dict:
    """Una parada de la escuela ESCUELAS[indice] en JSON."""
    escuela = ESCUELAS[indice]
    return {
        "amie": escuela.amie, "nombre": escuela.nombre, "latitud": escuela.ubicacion.latitud,
        "longitud": escuela.ubicacion.longitud, "fin_servicio": fin, "kits": kits,
    }


RUTA_1 = {
    "numero": 1, "dia": 1, "vehiculo": 1, "distancia_km": 60.0, "carga": 100, "salida": "07:00",
    "paradas": [parada(1, "07:30", 40), parada(0, "08:00", 60)],
}
RUTA_2 = {"numero": 2, "dia": 1, "vehiculo": 2, "distancia_km": 40.0, "carga": 30, "salida": "07:10", "paradas": [parada(2, "07:30", 30)]}
RESUMEN = {
    "id": 1, "creada": "2026-05-08T15:00:00+00:00", "corridas": 2, "instituciones": 3, "vehiculos": 3,
    "capacidad_camion": 15000, "dias_habiles": 15, "aco": ACO, "publicada": True,
}
DETALLE = RESUMEN | {
    "hora_inicio_visita": "07:30",
    "hora_fin_visita": "16:00",
    "velocidad_segura_kmh": 60,
    "margen_contratiempos_pct": 15,
    "deposito": {"latitud": 0.36, "longitud": -78.13},
    "algoritmos": [
        {
            "algoritmo": "aco", "nombre": "ACO", "distancia_media_km": 101.0, "desviacion_km": 1.414, "mejor_km": 100.0,
            "peor_km": 102.0, "ventana_pct": 75.0, "computo_s": 31.0, "brecha_pct": 0.0, "mejor": True,
            "corridas": [
                {"semilla": 0, "distancia_km": 100.0, "ventana_pct": 100.0, "segundos": 30.0, "factible": True},
                {"semilla": 1, "distancia_km": 102.0, "ventana_pct": 50.0, "segundos": 32.0, "factible": True},
            ],
            "rutas": [RUTA_1, RUTA_2],
        },
        {
            "algoritmo": "ortools", "nombre": "OR-Tools", "distancia_media_km": 105.0, "desviacion_km": None, "mejor_km": 105.0,
            "peor_km": 105.0, "ventana_pct": 100.0, "computo_s": 60.0, "brecha_pct": 3.96, "mejor": False,
            "corridas": [{"semilla": None, "distancia_km": 105.0, "ventana_pct": 100.0, "segundos": 60.0, "factible": True}],
            "rutas": [{
                "numero": 1, "dia": 1, "vehiculo": 1, "distancia_km": 105.0, "carga": 60, "salida": "07:00",
                "paradas": [parada(0, "07:30", 60)],
            }],
        },
        {
            "algoritmo": "clarke_wright", "nombre": "Clarke-Wright", "distancia_media_km": 110.0, "desviacion_km": None,
            "mejor_km": 110.0, "peor_km": 110.0, "ventana_pct": 100.0, "computo_s": 0.5, "brecha_pct": 8.91, "mejor": False,
            "corridas": [{"semilla": None, "distancia_km": 110.0, "ventana_pct": 100.0, "segundos": 0.5, "factible": True}],
            "rutas": [],
        },
        {
            "algoritmo": "gwo", "nombre": "GWO", "distancia_media_km": 119.0, "desviacion_km": 1.414, "mejor_km": 118.0,
            "peor_km": 120.0, "ventana_pct": 50.0, "computo_s": 35.5, "brecha_pct": 17.82, "mejor": False,
            "corridas": [
                {"semilla": 0, "distancia_km": 120.0, "ventana_pct": 100.0, "segundos": 35.0, "factible": True},
                {"semilla": 1, "distancia_km": 118.0, "ventana_pct": 0.0, "segundos": 36.0, "factible": False},
            ],
            "rutas": [RUTA_1],
        },
    ],
}


def caso(*comparaciones, configuracion=Configuracion(20, comparacion=1), fuente=None, configuraciones=None) -> ConsultarComparaciones:
    """Arma la consulta en memoria con las comparaciones, la configuración vigente y la fuente de geometrías dadas."""
    return ConsultarComparaciones(
        RepositorioComparacionesMemoria(*comparaciones),
        GestionarConfiguracion(configuraciones or RepositorioConfiguracionMemoria(configuracion)), fuente or FuenteRecta(), velocidades(),
    )


def llamar(vista, ruta: str, consulta: ConsultarComparaciones, metodo="get", perfil=Perfil.ESPECIALISTA_TI, **argumentos):
    """Invoca la vista con la consulta en memoria y el perfil dado."""
    peticion = getattr(APIRequestFactory(), metodo)(ruta)
    return vista.as_view(fabrica_caso_uso=lambda: consulta)(autenticar(peticion, perfil), **argumentos)


@pytest.mark.parametrize(("ruta", "vista", "argumentos"), [
    ("/api/ruteo/comparaciones/", VistaComparaciones, {}),
    ("/api/ruteo/comparaciones/4/", VistaComparacion, {"comparacion_id": 4}),
    ("/api/ruteo/comparaciones/4/csv/", VistaCsvComparacion, {"comparacion_id": 4}),
    ("/api/ruteo/comparaciones/4/geometrias/", VistaGeometriasComparacion, {"comparacion_id": 4}),
    ("/api/ruteo/comparaciones/4/publicar/", VistaPublicarComparacion, {"comparacion_id": 4}),
])
def prueba_las_rutas_apuntan_a_sus_vistas(ruta: str, vista, argumentos: dict) -> None:
    """Cada URL pública resuelve a su vista con el id entero."""
    coincidencia = resolve(ruta)

    assert (coincidencia.func.view_class, coincidencia.kwargs) == (vista, argumentos)


@pytest.mark.parametrize(("metodo", "ruta"), [
    ("get", "/api/ruteo/comparaciones/"), ("get", "/api/ruteo/comparaciones/1/"), ("get", "/api/ruteo/comparaciones/1/csv/"),
    ("get", "/api/ruteo/comparaciones/1/geometrias/?algoritmo=aco"), ("post", "/api/ruteo/comparaciones/1/publicar/"),
])
def prueba_sin_sesion_responde_401(metodo: str, ruta: str) -> None:
    """Sin sesión todas responden 401 con el detalle exacto."""
    respuesta = getattr(APIClient(), metodo)(ruta)

    assert (respuesta.status_code, respuesta.json()) == (401, {"detalle": "Inicia sesión para continuar."})


@pytest.mark.parametrize(("vista", "metodo", "ruta", "argumentos"), [
    (VistaComparaciones, "get", "/api/ruteo/comparaciones/", {}),
    (VistaComparacion, "get", "/api/ruteo/comparaciones/1/", {"comparacion_id": 1}),
    (VistaCsvComparacion, "get", "/api/ruteo/comparaciones/1/csv/", {"comparacion_id": 1}),
    (VistaGeometriasComparacion, "get", "/api/ruteo/comparaciones/1/geometrias/?algoritmo=aco", {"comparacion_id": 1}),
    (VistaPublicarComparacion, "post", "/api/ruteo/comparaciones/1/publicar/", {"comparacion_id": 1}),
])
def prueba_el_proveedor_recibe_403_sin_trazar_ni_publicar(vista, metodo: str, ruta: str, argumentos: dict) -> None:
    """Solo el especialista TI usa las comparaciones: el proveedor recibe 403, sin consultar OSRM ni cambiar la vigente."""
    fuente, configuraciones = FuenteRecta(), RepositorioConfiguracionMemoria(Configuracion(20))
    consulta = caso(COMPARACION, fuente=fuente, configuraciones=configuraciones)

    respuesta = llamar(vista, ruta, consulta, metodo, Perfil.PROVEEDOR, **argumentos)

    assert (respuesta.status_code, respuesta.data) == (403, SIN_ACCESO)
    assert (fuente.trazados, configuraciones.configuracion) == ([], Configuracion(20))


def prueba_lista_de_la_mas_nueva_a_la_mas_vieja_con_la_publicada_marcada() -> None:
    """Cada elemento con id, fecha ISO, corridas por algoritmo, escenario, ACO y si es la publicada en la configuración vigente."""
    respuesta = llamar(VistaComparaciones, "/api/ruteo/comparaciones/", caso(COMPARACION, SEGUNDA))

    assert (respuesta.status_code, respuesta.data) == (200, [
        RESUMEN | {
            "id": 2, "creada": "2026-05-09T10:30:00+00:00", "instituciones": 229, "publicada": False,
            "aco": {"hormigas": 20, "iteraciones": 150, "alfa": 1.0, "beta": 4.0, "rho": 0.05, "p_mejor": 0.05, "semilla": 0},
        },
        RESUMEN,
    ])


def prueba_sin_comparaciones_la_lista_esta_vacia() -> None:
    """Sin comparaciones guardadas responde 200 con []."""
    respuesta = llamar(VistaComparaciones, "/api/ruteo/comparaciones/", caso())

    assert (respuesta.status_code, respuesta.data) == (200, [])


def prueba_el_detalle_trae_deposito_algoritmos_ordenados_por_distancia_media_y_estadistica() -> None:
    """El detalle repite el resumen y agrega el depósito, cada algoritmo con sus corridas y rutas, y Friedman, Wilcoxon y Mann-Whitney."""
    respuesta = llamar(VistaComparacion, "/api/ruteo/comparaciones/1/", caso(COMPARACION), comparacion_id=1)

    datos = dict(respuesta.data)
    estadistica = datos.pop("estadistica")
    assert (respuesta.status_code, datos) == (200, DETALLE)
    assert estadistica == {
        "friedman": {"chi2": pytest.approx(6.0), "p": pytest.approx(0.1116102251)},
        "wilcoxon": [
            {"contra": "gwo", "p": pytest.approx(0.25), "mejor": None},
            {"contra": "clarke_wright", "p": pytest.approx(0.25), "mejor": None},
            {"contra": "ortools", "p": pytest.approx(0.25), "mejor": None},
        ],
        "mann_whitney": {"u": 0.0, "p": pytest.approx(1 / 3), "a12": 1.0},
    }


def prueba_el_detalle_informa_el_horario_de_la_comparacion() -> None:
    """El detalle devuelve el inicio y el fin del horario con que se comparó, en HH:MM."""
    escenario = replace(COMPARACION.escenario, hora_inicio_visita_s=8 * 3600, hora_limite_servicio_s=15 * 3600 + 45 * 60)

    respuesta = llamar(
        VistaComparacion, "/api/ruteo/comparaciones/1/", caso(replace(COMPARACION, escenario=escenario)), comparacion_id=1,
    )

    assert (respuesta.data["hora_inicio_visita"], respuesta.data["hora_fin_visita"]) == ("08:00", "15:45")


def prueba_el_detalle_informa_la_velocidad_segura_y_el_margen_de_la_comparacion() -> None:
    """El detalle devuelve la velocidad segura y el margen de contratiempos con que se comparó."""
    escenario = replace(COMPARACION.escenario, velocidad_segura_kmh=45, margen_contratiempos_pct=30)

    respuesta = llamar(
        VistaComparacion, "/api/ruteo/comparaciones/1/", caso(replace(COMPARACION, escenario=escenario)), comparacion_id=1,
    )

    assert (respuesta.data["velocidad_segura_kmh"], respuesta.data["margen_contratiempos_pct"]) == (45, 30)


def prueba_una_comparacion_anterior_a_la_velocidad_segura_responde_velocidad_y_margen_null() -> None:
    """Las guardadas antes de la velocidad segura responden velocidad_segura_kmh y margen_contratiempos_pct null; lo demás no cambia."""
    anterior = replace(COMPARACION, con_velocidad_segura=False)

    respuesta = llamar(VistaComparacion, "/api/ruteo/comparaciones/1/", caso(anterior), comparacion_id=1)

    datos = dict(respuesta.data)
    datos.pop("estadistica")
    assert datos == DETALLE | {"velocidad_segura_kmh": None, "margen_contratiempos_pct": None}


def prueba_una_comparacion_anterior_al_horario_responde_horario_y_salidas_null() -> None:
    """Las guardadas antes del horario responden hora_inicio_visita, hora_fin_visita y la salida de cada ruta null; lo demás no cambia."""
    def sin_salidas(r):
        """La corrida con sus rutas sin salida."""
        return replace(r, rutas_programadas=tuple(replace(ruta, salida_s=None) for ruta in r.rutas_programadas))

    anterior = replace(
        COMPARACION, con_horario=False, clarke_wright=sin_salidas(COMPARACION.clarke_wright),
        aco=tuple(map(sin_salidas, COMPARACION.aco)), gwo=tuple(map(sin_salidas, COMPARACION.gwo)), ortools=sin_salidas(COMPARACION.ortools),
    )

    respuesta = llamar(VistaComparacion, "/api/ruteo/comparaciones/1/", caso(anterior), comparacion_id=1)

    datos = dict(respuesta.data)
    datos.pop("estadistica")
    assert datos == DETALLE | {
        "hora_inicio_visita": None, "hora_fin_visita": None,
        "algoritmos": [{**a, "rutas": [{**r, "salida": None} for r in a["rutas"]]} for a in DETALLE["algoritmos"]],
    }


def prueba_el_detalle_sin_semillas_suficientes_responde_friedman_y_mann_whitney_null() -> None:
    """Con una semilla e iguales distancias Friedman y Mann-Whitney son null y Wilcoxon da p null."""
    iguales = replace(
        COMPARACION, aco=COMPARACION.aco[:1], gwo=(replace(COMPARACION.gwo[0], distancia_m=100000.0),),
        clarke_wright=replace(COMPARACION.clarke_wright, distancia_m=100000.0), ortools=replace(COMPARACION.ortools, distancia_m=100000.0),
    )

    respuesta = llamar(VistaComparacion, "/api/ruteo/comparaciones/1/", caso(iguales), comparacion_id=1)

    assert respuesta.data["estadistica"] == {
        "friedman": None,
        "wilcoxon": [{"contra": clave, "p": None, "mejor": None} for clave in ("gwo", "clarke_wright", "ortools")],
        "mann_whitney": None,
    }


@pytest.mark.parametrize(("vista", "metodo", "ruta"), [
    (VistaComparacion, "get", "/api/ruteo/comparaciones/9/"),
    (VistaCsvComparacion, "get", "/api/ruteo/comparaciones/9/csv/"),
    (VistaGeometriasComparacion, "get", "/api/ruteo/comparaciones/9/geometrias/?algoritmo=gwo"),
    (VistaPublicarComparacion, "post", "/api/ruteo/comparaciones/9/publicar/"),
])
def prueba_una_comparacion_inexistente_responde_404_sin_cambiar_nada(vista, metodo: str, ruta: str) -> None:
    """Un id desconocido responde 404 con el detalle exacto y la vigente no cambia."""
    configuraciones = RepositorioConfiguracionMemoria(Configuracion(20))

    respuesta = llamar(vista, ruta, caso(COMPARACION, configuraciones=configuraciones), metodo, comparacion_id=9)

    assert (respuesta.status_code, respuesta.data) == (404, NO_EXISTE)
    assert configuraciones.configuracion == Configuracion(20)


def prueba_csv_descarga_una_fila_por_corrida_con_la_ventana() -> None:
    """text/csv adjunto como comparacion-<id>.csv, con las columnas del comando más ventana_pct."""
    respuesta = llamar(VistaCsvComparacion, "/api/ruteo/comparaciones/1/csv/", caso(COMPARACION), comparacion_id=1)

    assert (respuesta.status_code, respuesta["Content-Type"]) == (200, "text/csv; charset=utf-8")
    assert respuesta["Content-Disposition"] == 'attachment; filename="comparacion-1.csv"'
    assert respuesta.content.decode("utf-8").splitlines() == [
        "algoritmo,semilla,distancia_km,rutas,dias,factible,segundos,ventana_pct",
        "Clarke-Wright,,110.000,2,1,sí,0.50,100.00",
        "ACO,0,100.000,2,1,sí,30.00,100.00",
        "ACO,1,102.000,2,1,sí,32.00,50.00",
        "GWO,0,120.000,2,1,sí,35.00,100.00",
        "GWO,1,118.000,3,2,no,36.00,0.00",
        "OR-Tools,,105.000,2,1,sí,60.00,100.00",
    ]


def prueba_geometrias_traza_la_mejor_corrida_del_algoritmo_como_en_las_ejecuciones() -> None:
    """Responde [{"numero", "coordenadas"}] de la mejor corrida, del depósito de la comparación a sus paradas y de vuelta."""
    respuesta = llamar(
        VistaGeometriasComparacion, "/api/ruteo/comparaciones/1/geometrias/?algoritmo=ortools", caso(COMPARACION), comparacion_id=1,
    )

    escuela = ESCUELAS[0].ubicacion
    assert (respuesta.status_code, respuesta.data) == (200, [
        {"numero": 1, "coordenadas": [[0.36, -78.13], [escuela.latitud, escuela.longitud], [0.36, -78.13]]},
    ])


@pytest.mark.parametrize("consulta", ["?algoritmo=dijkstra", "?algoritmo=ACO", "", "?algoritmo="])
def prueba_geometrias_con_algoritmo_desconocido_o_faltante_responde_400_sin_trazar(consulta: str) -> None:
    """Un algoritmo fuera de aco, gwo, clarke_wright y ortools responde 400 en el campo algoritmo sin consultar OSRM."""
    fuente = FuenteRecta()

    respuesta = llamar(
        VistaGeometriasComparacion, f"/api/ruteo/comparaciones/1/geometrias/{consulta}", caso(COMPARACION, fuente=fuente),
        comparacion_id=1,
    )

    assert (respuesta.status_code, respuesta.data, fuente.trazados) == (400, ALGORITMO_INVALIDO, [])


def prueba_geometrias_responde_503_si_osrm_falla() -> None:
    """Si OSRM no traza responde 503 con su detalle."""
    respuesta = llamar(
        VistaGeometriasComparacion, "/api/ruteo/comparaciones/1/geometrias/?algoritmo=aco", caso(COMPARACION, fuente=FuenteCaida()),
        comparacion_id=1,
    )

    assert (respuesta.status_code, respuesta.data) == (503, {"detalle": "OSRM no responde"})


def prueba_publicar_responde_la_configuracion_vigente_con_el_aco_de_la_comparacion() -> None:
    """200 con los días vigentes, los seis parámetros de ACO de la comparación con semilla 0 y la comparación de origen; queda publicada."""
    configuraciones = RepositorioConfiguracionMemoria(Configuracion(20))
    consulta = caso(COMPARACION, configuraciones=configuraciones)

    respuesta = llamar(VistaPublicarComparacion, "/api/ruteo/comparaciones/1/publicar/", consulta, "post", comparacion_id=1)

    assert (respuesta.status_code, respuesta.data) == (200, {
        "dias_habiles": 20, "aco": ACO, "comparacion": 1, "hora_inicio_visita": "07:30", "hora_fin_visita": "16:00",
        "velocidad_segura_kmh": 60, "margen_contratiempos_pct": 15,
    })
    assert configuraciones.configuracion == Configuracion(20, COMPARACION.parametros, 1)
    assert llamar(VistaComparacion, "/api/ruteo/comparaciones/1/", consulta, comparacion_id=1).data["publicada"] is True
