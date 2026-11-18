"""Pruebas de los endpoints POST /api/ruteo/ejecuciones/ y GET /api/ruteo/ejecuciones/<id>/."""
from django.urls import resolve
from rest_framework.test import APIRequestFactory

from pruebas.cuentas.apoyo import autenticar
from pruebas.ruteo.prueba_ejecutar_ruteo import (
    DEPOSITO, ESCUELAS, FuenteFija, RepositorioEjecucionesMemoria, RepositorioFijo, velocidades,
)
from pruebas.ruteo.prueba_vias import A, RepositorioViasMemoria
from ruteo.aplicacion.ejecutar_ruteo import EjecutarRuteo
from ruteo.aplicacion.puertos import ErrorFuenteMatriz
from ruteo.presentacion.vistas import VistaEjecucion, VistaEjecuciones


class FuenteCaida(FuenteFija):
    def obtener(self, puntos, version=""):
        """Simula que OSRM no responde."""
        raise ErrorFuenteMatriz("OSRM no responde")


def ejecutar(cuerpo: dict, escuelas=ESCUELAS, fuente=None, ejecuciones=None, vias=None):
    """Invoca la vista con adaptadores falsos y devuelve la respuesta."""
    caso = EjecutarRuteo(
        RepositorioFijo(escuelas), fuente or FuenteFija(), ejecuciones or RepositorioEjecucionesMemoria(), DEPOSITO,
        velocidades(vias),
    )
    vista = VistaEjecuciones.as_view(fabrica_caso_uso=lambda: caso)
    return vista(autenticar(APIRequestFactory().post("/api/ruteo/ejecuciones/", cuerpo, format="json")))


def consultar(identificador: int, ejecuciones):
    """Invoca la vista de consulta con el repositorio dado y devuelve la respuesta."""
    vista = VistaEjecucion.as_view(fabrica_repositorio=lambda: ejecuciones)
    peticion = autenticar(APIRequestFactory().get(f"/api/ruteo/ejecuciones/{identificador}/"))
    return vista(peticion, ejecucion_id=identificador)


def prueba_la_ruta_apunta_a_la_vista() -> None:
    """La URL pública resuelve a VistaEjecuciones."""
    assert resolve("/api/ruteo/ejecuciones/").func.view_class is VistaEjecuciones


def prueba_la_ruta_de_una_ejecucion_apunta_a_su_vista() -> None:
    """La URL con id resuelve a VistaEjecucion con el id entero."""
    coincidencia = resolve("/api/ruteo/ejecuciones/42/")

    assert coincidencia.func.view_class is VistaEjecucion
    assert coincidencia.kwargs == {"ejecucion_id": 42}


def prueba_responde_201_con_id_rutas_cronograma_y_paradas() -> None:
    """Guarda la ejecución y devuelve su id, la distancia total, la factibilidad y cada ruta con sus paradas."""
    ejecuciones = RepositorioEjecucionesMemoria()
    respuesta = ejecutar({"max_escuelas_por_ruta": 3, "hormigas": 2, "iteraciones": 3, "semilla": 7}, ejecuciones=ejecuciones)

    assert respuesta.status_code == 201
    assert respuesta["Location"] == "/api/ruteo/ejecuciones/1/"
    assert list(ejecuciones.ejecuciones) == [1]
    datos = respuesta.data
    assert datos["id"] == 1
    assert datos["factible"] is True
    assert datos["incumplimientos"] == []
    assert datos["distancia_total_km"] == 20.0
    assert datos["parametros"] == {
        "vehiculos": 3,
        "dias_habiles": 10,
        "max_escuelas_por_ruta": 3,
        "hormigas": 2,
        "iteraciones": 3,
        "semilla": 7,
    }
    assert len(datos["rutas"]) == 1
    ruta = datos["rutas"][0]
    assert (ruta["numero"], ruta["dia"], ruta["vehiculo"], ruta["distancia_km"]) == (1, 1, 1, 20.0)
    assert [parada["fin_servicio"] for parada in ruta["paradas"]] == ["07:30", "08:00", "08:30"]
    assert sorted(parada["amie"] for parada in ruta["paradas"]) == ["10H00001", "10H00002", "10H00003"]
    assert set(ruta["paradas"][0]) == {"amie", "nombre", "latitud", "longitud", "fin_servicio"}
    assert datos["duracion_s"] >= 0


def prueba_responde_400_con_parametros_invalidos() -> None:
    """Rechaza valores menores a 1 y presupuestos de iteraciones demasiado grandes."""
    respuesta = ejecutar({"vehiculos": 0, "iteraciones": 5000})

    assert respuesta.status_code == 400
    assert set(respuesta.data) == {"vehiculos", "iteraciones"}


def prueba_get_devuelve_el_mismo_json_que_el_post() -> None:
    """La consulta por id responde 200 con el mismo cuerpo que la creación."""
    ejecuciones = RepositorioEjecucionesMemoria()
    creada = ejecutar({"max_escuelas_por_ruta": 2, "hormigas": 2, "iteraciones": 3}, ejecuciones=ejecuciones)

    respuesta = consultar(creada.data["id"], ejecuciones)

    assert respuesta.status_code == 200
    assert respuesta.data == creada.data


def prueba_get_responde_404_si_la_ejecucion_no_existe() -> None:
    """Un id desconocido responde 404 con el detalle exacto."""
    respuesta = consultar(99, RepositorioEjecucionesMemoria())

    assert respuesta.status_code == 404
    assert respuesta.data == {"detalle": "no existe la ejecución 99"}


def prueba_responde_409_si_no_hay_escuelas() -> None:
    """Sin escuelas importadas indica cómo resolverlo."""
    respuesta = ejecutar({}, escuelas=())

    assert respuesta.status_code == 409
    assert respuesta.data == {
        "detalle": "no hay escuelas PAE registradas; impórtelas con manage.py importar_instituciones"
    }


def prueba_responde_503_si_la_matriz_no_esta_disponible() -> None:
    """Un fallo de OSRM se informa como servicio no disponible."""
    respuesta = ejecutar({}, fuente=FuenteCaida())

    assert respuesta.status_code == 503
    assert respuesta.data == {"detalle": "OSRM no responde"}


def prueba_responde_409_con_las_escuelas_sin_acceso_y_los_corredores_cerrados() -> None:
    """Un cierre que aísla escuelas no cae: lista las escuelas por AMIE y nombre y los corredores cerrados."""
    vias = RepositorioViasMemoria()
    vias.forzar(A, "CERRADA")

    respuesta = ejecutar({}, fuente=FuenteFija(inaccesibles=(2,)), vias=vias)

    assert respuesta.status_code == 409
    assert respuesta.data == {
        "detalle": "las vías cerradas dejan sin acceso por carretera a 1 escuela(s)",
        "escuelas_sin_acceso": [{"amie": "10H00002", "nombre": "Escuela 2"}],
        "corredores_cerrados": [{"id": "id-a", "descripcion": "corredor id-a"}],
    }


def prueba_get_incluye_la_version_de_velocidades_y_el_estado_de_cada_corredor() -> None:
    """La ejecución guardada informa con qué velocidades y estado efectivo de cada corredor se calculó."""
    vias, ejecuciones = RepositorioViasMemoria(), RepositorioEjecucionesMemoria()
    vias.forzar(A, "CERRADA")
    creada = ejecutar({"hormigas": 2, "iteraciones": 2}, ejecuciones=ejecuciones, vias=vias)

    datos = consultar(creada.data["id"], ejecuciones).data

    assert set(datos) == {
        "id", "factible", "incumplimientos", "distancia_total_km", "duracion_s", "parametros", "rutas",
        "version_velocidades", "vias",
    }
    assert datos["version_velocidades"] == ejecuciones.obtener(1).version_velocidades != ""
    assert datos["vias"] == [
        {"id": "id-a", "descripcion": "corredor id-a", "estado": "CERRADA"},
        {"id": "id-b", "descripcion": "corredor id-b", "estado": None},
    ]
