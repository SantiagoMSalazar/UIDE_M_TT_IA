"""Pruebas del endpoint POST /api/ruteo/ejecuciones/."""
from django.urls import resolve
from rest_framework.test import APIRequestFactory

from pruebas.ruteo.prueba_ejecutar_ruteo import DEPOSITO, ESCUELAS, FuenteFija, RepositorioFijo
from ruteo.aplicacion.ejecutar_ruteo import EjecutarRuteo
from ruteo.aplicacion.puertos import ErrorFuenteMatriz
from ruteo.presentacion.vistas import VistaEjecuciones


class FuenteCaida(FuenteFija):
    def obtener(self, puntos):
        """Simula que OSRM no responde."""
        raise ErrorFuenteMatriz("OSRM no responde")


def ejecutar(cuerpo: dict, escuelas=ESCUELAS, fuente=None):
    """Invoca la vista con adaptadores falsos y devuelve la respuesta."""
    caso = EjecutarRuteo(RepositorioFijo(escuelas), fuente or FuenteFija(), DEPOSITO)
    vista = VistaEjecuciones.as_view(fabrica_caso_uso=lambda: caso)
    return vista(APIRequestFactory().post("/api/ruteo/ejecuciones/", cuerpo, format="json"))


def prueba_la_ruta_apunta_a_la_vista() -> None:
    """La URL pública resuelve a VistaEjecuciones."""
    assert resolve("/api/ruteo/ejecuciones/").func.view_class is VistaEjecuciones


def prueba_responde_200_con_rutas_cronograma_y_paradas() -> None:
    """Devuelve la distancia total, la factibilidad y cada ruta con su día, vehículo y paradas."""
    respuesta = ejecutar({"max_escuelas_por_ruta": 3, "hormigas": 2, "iteraciones": 3, "semilla": 7})

    assert respuesta.status_code == 200
    datos = respuesta.data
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
