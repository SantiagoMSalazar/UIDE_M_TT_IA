"""Pruebas de los endpoints POST /api/ruteo/ejecuciones/ y GET /api/ruteo/ejecuciones/<id>/."""
from dataclasses import replace

from django.urls import resolve
from rest_framework.test import APIRequestFactory

from cuentas.dominio.perfiles import Perfil
from pruebas.cuentas.apoyo import autenticar
from pruebas.ruteo.prueba_bodegas import OTAVALO, con_bodegas, gestor
from pruebas.ruteo.prueba_configuracion import RepositorioConfiguracionMemoria
from pruebas.ruteo.prueba_ejecutar_ruteo import (
    DEPOSITO, ESCUELAS, FuenteFija, RepositorioEjecucionesMemoria, RepositorioFijo, velocidades,
)
from pruebas.ruteo.prueba_vehiculos import RepositorioVehiculosMemoria
from pruebas.ruteo.prueba_vias import A, RepositorioViasMemoria
from ruteo.aplicacion.configuracion import GestionarConfiguracion
from ruteo.aplicacion.ejecutar_ruteo import EjecutarRuteo
from ruteo.aplicacion.puertos import ErrorFuenteMatriz
from ruteo.aplicacion.vehiculos import GestionarVehiculos
from ruteo.dominio.aco import ParametrosAco
from ruteo.dominio.configuracion import Configuracion
from ruteo.dominio.modelo import Escenario
from ruteo.dominio.vehiculos import Vehiculo
from ruteo.presentacion.vistas import VistaEjecucion, VistaEjecuciones


class FuenteCaida(FuenteFija):
    def obtener(self, puntos, version=""):
        """Simula que OSRM no responde."""
        raise ErrorFuenteMatriz("OSRM no responde")


BODEGA_IBARRA = {"id": 1, "nombre": "Bodega Ibarra", "latitud": DEPOSITO.latitud, "longitud": DEPOSITO.longitud, "hora_salida": "07:00"}
SIN_VEHICULOS = {"detalle": "Registra al menos un vehículo disponible antes de ejecutar."}
CONFIGURACION = Configuracion(10, ParametrosAco(hormigas=2, iteraciones=3))


def flota(*vehiculos: tuple[int, int, bool]) -> RepositorioVehiculosMemoria:
    """Guarda en memoria, en orden, los vehículos (usuario, capacidad en kits, disponible) con nombre, placa y conductor según su id."""
    repositorio = RepositorioVehiculosMemoria()
    for usuario_id, capacidad, disponible in vehiculos:
        n = len(repositorio.vehiculos) + 1
        repositorio.guardar(usuario_id, Vehiculo(None, f"Vehículo {n}", "Camión", f"IBA-{1000 + n}", f"Conductor {n}", capacidad, disponible))
    return repositorio


def json_flota(*numeros_ids_capacidades: tuple[int, int, int]) -> list[dict]:
    """JSON de la flota de una ejecución con los vehículos (número, id de origen, capacidad) creados por `flota`."""
    return [
        {"numero": numero, "nombre": f"Vehículo {i}", "tipo": "Camión", "placa": f"IBA-{1000 + i}", "conductor": f"Conductor {i}", "capacidad_kits": c}
        for numero, i, c in numeros_ids_capacidades
    ]


def ejecutar(
    cuerpo: dict, escuelas=ESCUELAS, fuente=None, ejecuciones=None, vias=None, bodegas=None, perfil=Perfil.PROVEEDOR,
    usuario_id: int = 1, vehiculos=None, configuracion: Configuracion | None = CONFIGURACION,
):
    """Invoca la vista con adaptadores falsos y, si no se dan, la Bodega Ibarra del usuario 1 a las 07:00, tres vehículos suyos de 15000 kits y la configuración vigente de 10 días con 2 hormigas y 3 iteraciones."""
    caso = EjecutarRuteo(
        RepositorioFijo(escuelas), fuente or FuenteFija(), ejecuciones or RepositorioEjecucionesMemoria(), DEPOSITO,
        velocidades(vias),
    )
    repositorio = con_bodegas((1, "Bodega Ibarra", DEPOSITO, 7 * 3600)) if bodegas is None else bodegas
    vehiculos = flota(*[(1, 15000, True)] * 3) if vehiculos is None else vehiculos
    vista = VistaEjecuciones.as_view(
        fabrica_caso_uso=lambda: caso, fabrica_bodegas=lambda: gestor(repositorio),
        fabrica_vehiculos=lambda: GestionarVehiculos(vehiculos),
        fabrica_configuracion=lambda: GestionarConfiguracion(RepositorioConfiguracionMemoria(configuracion)),
    )
    peticion = APIRequestFactory().post("/api/ruteo/ejecuciones/", cuerpo, format="json")
    return vista(autenticar(peticion, perfil, usuario_id))


def consultar(identificador: int, ejecuciones, perfil=Perfil.PROVEEDOR, usuario_id: int = 1):
    """Invoca la vista de consulta con el repositorio y el usuario dados y devuelve la respuesta."""
    vista = VistaEjecucion.as_view(fabrica_repositorio=lambda: ejecuciones)
    peticion = autenticar(APIRequestFactory().get(f"/api/ruteo/ejecuciones/{identificador}/"), perfil, usuario_id)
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
    """Guarda la ejecución y devuelve su id, la distancia total, la factibilidad y cada ruta con su carga y sus paradas con kits; cada viaje de 10 min de OSRM dura 11 min 30 s con el 15 % vigente."""
    ejecuciones = RepositorioEjecucionesMemoria()
    escuelas = tuple(replace(escuela, demanda=100 * i) for i, escuela in enumerate(ESCUELAS, 1))
    respuesta = ejecutar({}, escuelas=escuelas, ejecuciones=ejecuciones, vehiculos=flota(*[(1, 600, True)] * 3))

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
        "capacidad_camion": None,
        "hormigas": 2,
        "iteraciones": 3,
        "semilla": 0,
        "hora_inicio_visita": "07:30",
        "hora_fin_visita": "16:00",
        "velocidad_segura_kmh": 60,
        "margen_contratiempos_pct": 15,
    }
    assert len(datos["rutas"]) == 1
    ruta = datos["rutas"][0]
    assert (ruta["numero"], ruta["dia"], ruta["vehiculo"], ruta["distancia_km"], ruta["carga"]) == (1, 1, 1, 20.0, 600)
    assert ruta["salida"] == "07:18"
    assert [parada["fin_servicio"] for parada in ruta["paradas"]] == ["07:50", "08:21", "08:53"]
    assert sorted((parada["amie"], parada["kits"]) for parada in ruta["paradas"]) == [
        ("10H00001", 100), ("10H00002", 200), ("10H00003", 300),
    ]
    assert set(ruta) == {"numero", "dia", "vehiculo", "distancia_km", "carga", "salida", "paradas"}
    assert set(ruta["paradas"][0]) == {"amie", "nombre", "latitud", "longitud", "fin_servicio", "kits", "entregados"}
    assert {parada["entregados"] for parada in ruta["paradas"]} == {None}
    assert (datos["pendientes"], datos["pospuestas"]) == ([], [])
    assert datos["flota"] == json_flota((1, 1, 600), (2, 2, 600), (3, 3, 600))
    assert datos["duracion_s"] >= 0


def prueba_usa_los_vehiculos_disponibles_del_proveedor_numerados_por_id() -> None:
    """Toma solo los vehículos disponibles del proveedor, en orden de id: la flota los numera 1..K y el escenario lleva sus capacidades."""
    ejecuciones = RepositorioEjecucionesMemoria()
    vehiculos = flota((1, 15000, True), (2, 9000, True), (1, 20000, False), (1, 6500, True))

    datos = ejecutar({}, ejecuciones=ejecuciones, vehiculos=vehiculos).data

    assert datos["flota"] == json_flota((1, 1, 15000), (2, 4, 6500))
    assert (datos["parametros"]["vehiculos"], datos["parametros"]["capacidad_camion"]) == (2, None)
    assert ejecuciones.obtener(1).escenario == Escenario(2, 10, capacidades=(15000, 6500))
    assert {ruta["vehiculo"] for ruta in datos["rutas"]} <= {1, 2}


def prueba_ignora_vehiculos_capacidad_y_maximo_de_escuelas_del_cuerpo_aunque_sean_invalidos() -> None:
    """vehiculos, capacidad_camion y max_escuelas_por_ruta no se validan ni se usan: manda la flota."""
    ejecuciones = RepositorioEjecucionesMemoria()
    cuerpo = {"vehiculos": 0, "capacidad_camion": -5, "max_escuelas_por_ruta": 0}

    respuesta = ejecutar(cuerpo, ejecuciones=ejecuciones, vehiculos=flota((1, 700, True)))

    assert respuesta.status_code == 201
    assert set(respuesta.data["parametros"]) == {
        "vehiculos", "dias_habiles", "capacidad_camion", "hormigas", "iteraciones", "semilla", "hora_inicio_visita", "hora_fin_visita",
        "velocidad_segura_kmh", "margen_contratiempos_pct",
    }
    assert (respuesta.data["parametros"]["vehiculos"], respuesta.data["parametros"]["capacidad_camion"]) == (1, None)
    assert ejecuciones.obtener(1).escenario == Escenario(1, 10, capacidades=(700,))


def prueba_sin_vehiculos_disponibles_responde_409_sin_ejecutar() -> None:
    """Sin vehículos, con todos no disponibles o con solo los de otro proveedor responde 409 con el detalle exacto y no guarda nada."""
    ejecuciones = RepositorioEjecucionesMemoria()

    for vehiculos in (flota(), flota((1, 15000, False)), flota((2, 15000, True))):
        respuesta = ejecutar({}, ejecuciones=ejecuciones, vehiculos=vehiculos)
        assert (respuesta.status_code, respuesta.data) == (409, SIN_VEHICULOS)
    assert ejecuciones.ejecuciones == {}


def prueba_sin_bodega_ni_vehiculos_responde_primero_el_409_de_bodega() -> None:
    """Si faltan la bodega y los vehículos, el 409 es el de la bodega."""
    respuesta = ejecutar({}, bodegas=con_bodegas(), vehiculos=flota())

    assert (respuesta.status_code, respuesta.data) == (409, {"detalle": "Registra tu bodega antes de ejecutar."})


def prueba_con_flota_mixta_cada_ruta_cabe_en_su_vehiculo_de_la_flota() -> None:
    """Con capacidades 1000 y 500, cada ruta lleva a lo sumo la capacidad del vehículo cuyo número indica, uno por día."""
    escuelas = tuple(replace(e, demanda=d) for e, d in zip(ESCUELAS, (900, 450, 400)))

    datos = ejecutar(
        {}, escuelas=escuelas, vehiculos=flota((1, 1000, True), (1, 500, True)),
        configuracion=Configuracion(2, ParametrosAco(hormigas=3, iteraciones=5)),
    ).data

    capacidades = {v["numero"]: v["capacidad_kits"] for v in datos["flota"]}
    assert capacidades == {1: 1000, 2: 500}
    assert datos["rutas"] and all(ruta["carga"] <= capacidades[ruta["vehiculo"]] for ruta in datos["rutas"])
    assert len({(ruta["dia"], ruta["vehiculo"]) for ruta in datos["rutas"]}) == len(datos["rutas"])


def prueba_la_flota_de_la_ejecucion_no_cambia_al_editar_o_borrar_el_vehiculo() -> None:
    """La ejecución guarda una copia: editar o borrar después el vehículo no cambia su consulta."""
    ejecuciones, vehiculos = RepositorioEjecucionesMemoria(), flota((1, 15000, True), (1, 9000, True))
    creada = ejecutar({}, ejecuciones=ejecuciones, vehiculos=vehiculos).data

    gestor_vehiculos = GestionarVehiculos(vehiculos)
    gestor_vehiculos.actualizar(1, 1, Vehiculo(None, "Otro", "Furgón", "XYZ-999", "Otra", 500, False))
    gestor_vehiculos.eliminar(1, 2)

    assert consultar(1, ejecuciones).data["flota"] == creada["flota"] == json_flota((1, 1, 15000), (2, 2, 9000))


def prueba_la_escuela_dividida_sale_en_varias_rutas_y_lo_que_no_cabe_en_pendientes_por_amie() -> None:
    """Con un vehículo de 400 kits y un día la escuela de 900 kits va en partes de 400 y lo que no entra queda pendiente con nombre, ordenado por AMIE."""
    ejecuciones = RepositorioEjecucionesMemoria()
    escuelas = (replace(ESCUELAS[0], demanda=300), replace(ESCUELAS[1], demanda=900), replace(ESCUELAS[2], demanda=50))
    configuracion = Configuracion(1, ParametrosAco(hormigas=2, iteraciones=3))

    datos = ejecutar({}, escuelas=escuelas, ejecuciones=ejecuciones, vehiculos=flota((1, 400, True)), configuracion=configuracion).data

    assert len(datos["rutas"]) == 1
    ruta = datos["rutas"][0]
    assert ruta["carga"] == sum(parada["kits"] for parada in ruta["paradas"]) <= 400
    assert [p["amie"] for p in datos["pendientes"]] == sorted(p["amie"] for p in datos["pendientes"])
    assert all(set(p) == {"amie", "nombre", "kits_pendientes"} and p["kits_pendientes"] > 0 for p in datos["pendientes"])
    for escuela in escuelas:
        entregados = sum(p["kits"] for p in ruta["paradas"] if p["amie"] == escuela.amie)
        pendientes = [p for p in datos["pendientes"] if p["amie"] == escuela.amie]
        assert entregados + sum(p["kits_pendientes"] for p in pendientes) == escuela.demanda
        assert all(p["nombre"] == escuela.nombre for p in pendientes)
    assert consultar(datos["id"], ejecuciones).data == datos


def prueba_una_ejecucion_anterior_a_la_capacidad_responde_capacidad_carga_y_kits_null() -> None:
    """Las ejecuciones guardadas antes de la capacidad del camión responden capacidad, carga y kits null y pendientes vacíos."""
    ejecuciones = RepositorioEjecucionesMemoria()
    creada = ejecutar({}, ejecuciones=ejecuciones).data
    guardada = ejecuciones.obtener(1)
    rutas = tuple(
        replace(ruta, carga=None, paradas=tuple(replace(p, kits=None) for p in ruta.paradas)) for ruta in guardada.rutas
    )
    ejecuciones.ejecuciones[1] = replace(guardada, rutas=rutas, con_capacidad=False, pendientes=(), flota=())

    datos = consultar(1, ejecuciones).data

    assert datos["parametros"] == {**creada["parametros"], "capacidad_camion": None}
    assert [ruta["carga"] for ruta in datos["rutas"]] == [None] * len(rutas)
    assert {p["kits"] for ruta in datos["rutas"] for p in ruta["paradas"]} == {None}
    assert (datos["pendientes"], datos["flota"]) == ([], [])


def prueba_una_ejecucion_anterior_a_la_flota_responde_flota_vacia_y_conserva_sus_parametros() -> None:
    """Una ejecución sin flota guardada responde flota [] con sus vehículos y su capacidad del camión de entonces."""
    ejecuciones = RepositorioEjecucionesMemoria()
    creada = ejecutar({}, ejecuciones=ejecuciones).data
    ejecuciones.ejecuciones[1] = replace(ejecuciones.obtener(1), escenario=Escenario(2, 10, 300), flota=())

    datos = consultar(1, ejecuciones).data

    assert datos["flota"] == []
    assert datos["parametros"] == {**creada["parametros"], "vehiculos": 2, "capacidad_camion": 300}


def prueba_una_ejecucion_anterior_al_horario_responde_horario_y_salidas_null() -> None:
    """Las ejecuciones guardadas antes del horario de visita responden hora_inicio_visita, hora_fin_visita y la salida de cada ruta null; lo demás no cambia."""
    ejecuciones = RepositorioEjecucionesMemoria()
    creada = ejecutar({}, ejecuciones=ejecuciones).data
    guardada = ejecuciones.obtener(1)
    ejecuciones.ejecuciones[1] = replace(
        guardada, con_horario=False, rutas=tuple(replace(ruta, salida_s=None) for ruta in guardada.rutas),
    )

    datos = consultar(1, ejecuciones).data

    assert datos["parametros"] == {**creada["parametros"], "hora_inicio_visita": None, "hora_fin_visita": None}
    assert datos["rutas"] == [{**ruta, "salida": None} for ruta in creada["rutas"]]


def prueba_usa_el_horario_vigente_y_lo_informa_en_parametros_y_en_la_salida_de_cada_ruta() -> None:
    """Con el horario vigente 08:00–15:00, la bodega a las 07:00 y 11 min 30 s por viaje, la ruta sale a las 07:48, visita desde las 08:00 y la ejecución lo guarda."""
    ejecuciones = RepositorioEjecucionesMemoria()
    configuracion = Configuracion(10, ParametrosAco(hormigas=2, iteraciones=3), None, 8 * 3600, 15 * 3600)

    datos = ejecutar({}, ejecuciones=ejecuciones, configuracion=configuracion).data

    assert (datos["parametros"]["hora_inicio_visita"], datos["parametros"]["hora_fin_visita"]) == ("08:00", "15:00")
    assert [ruta["salida"] for ruta in datos["rutas"]] == ["07:48"]
    assert [p["fin_servicio"] for p in datos["rutas"][0]["paradas"]] == ["08:20", "08:51", "09:23"]
    escenario = ejecuciones.obtener(1).escenario
    assert (escenario.hora_inicio_visita_s, escenario.hora_limite_servicio_s) == (8 * 3600, 15 * 3600)
    assert consultar(1, ejecuciones).data == datos


def prueba_usa_la_velocidad_segura_y_el_margen_vigentes_y_los_informa_en_parametros() -> None:
    """Con 20 km/h y 10 % vigentes, los 5 km de cada viaje duran 15 min + 10 % = 16 min 30 s: la ruta sale a las 07:13 y la ejecución guarda ambos valores."""
    ejecuciones = RepositorioEjecucionesMemoria()
    configuracion = Configuracion(10, ParametrosAco(hormigas=2, iteraciones=3), velocidad_segura_kmh=20, margen_contratiempos_pct=10)

    datos = ejecutar({}, ejecuciones=ejecuciones, configuracion=configuracion).data

    assert (datos["parametros"]["velocidad_segura_kmh"], datos["parametros"]["margen_contratiempos_pct"]) == (20, 10)
    assert [ruta["salida"] for ruta in datos["rutas"]] == ["07:13"]
    assert [p["fin_servicio"] for p in datos["rutas"][0]["paradas"]] == ["07:50", "08:26", "09:03"]
    assert datos["distancia_total_km"] == 20.0
    escenario = ejecuciones.obtener(1).escenario
    assert (escenario.velocidad_segura_kmh, escenario.margen_contratiempos_pct) == (20, 10)
    assert consultar(1, ejecuciones).data == datos


def prueba_una_ejecucion_anterior_a_la_velocidad_segura_responde_velocidad_y_margen_null() -> None:
    """Las ejecuciones guardadas antes de la velocidad segura responden velocidad_segura_kmh y margen_contratiempos_pct null; lo demás no cambia."""
    ejecuciones = RepositorioEjecucionesMemoria()
    creada = ejecutar({}, ejecuciones=ejecuciones).data
    ejecuciones.ejecuciones[1] = replace(ejecuciones.obtener(1), con_velocidad_segura=False)

    datos = consultar(1, ejecuciones).data

    assert datos == {**creada, "parametros": {**creada["parametros"], "velocidad_segura_kmh": None, "margen_contratiempos_pct": None}}


def prueba_toma_dias_y_aco_de_la_configuracion_vigente_e_ignora_los_del_cuerpo_aunque_sean_invalidos() -> None:
    """dias_habiles, hormigas, iteraciones y semilla del cuerpo no se validan ni se usan: manda la configuración vigente, que la respuesta informa."""
    ejecuciones = RepositorioEjecucionesMemoria()
    aco = ParametrosAco(hormigas=3, iteraciones=4, alfa=2.0, beta=3.0, rho=0.1, p_mejor=0.2)
    cuerpo = {"dias_habiles": 0, "hormigas": 500, "iteraciones": 5000, "semilla": -3}

    respuesta = ejecutar(cuerpo, ejecuciones=ejecuciones, configuracion=Configuracion(2, aco, 7))

    assert respuesta.status_code == 201
    assert respuesta.data["parametros"] == {
        "vehiculos": 3, "dias_habiles": 2, "capacidad_camion": None, "hormigas": 3, "iteraciones": 4, "semilla": 0,
        "hora_inicio_visita": "07:30", "hora_fin_visita": "16:00", "velocidad_segura_kmh": 60, "margen_contratiempos_pct": 15,
    }
    guardada = ejecuciones.obtener(1)
    assert (guardada.escenario.dias_habiles, guardada.parametros) == (2, aco)


def prueba_sin_configuracion_guardada_ejecuta_con_15_dias_y_los_parametros_aco_por_defecto() -> None:
    """Si el especialista no fijó nada, la ejecución usa 15 días hábiles y los ParametrosAco con semilla 0."""
    ejecuciones = RepositorioEjecucionesMemoria()

    respuesta = ejecutar({"dias_habiles": 3, "hormigas": 1}, ejecuciones=ejecuciones, configuracion=None)

    assert respuesta.status_code == 201
    assert respuesta.data["parametros"] == {
        "vehiculos": 3, "dias_habiles": 15, "capacidad_camion": None, "hormigas": 20, "iteraciones": 150, "semilla": 0,
        "hora_inicio_visita": "07:30", "hora_fin_visita": "16:00", "velocidad_segura_kmh": 60, "margen_contratiempos_pct": 15,
    }
    assert ejecuciones.obtener(1).parametros == ParametrosAco()


def prueba_bodega_que_no_es_entera_responde_400_por_campo_sin_ejecutar() -> None:
    """La bodega sigue validándose: un valor no entero responde 400 en bodega y no se guarda nada."""
    ejecuciones = RepositorioEjecucionesMemoria()

    respuesta = ejecutar({"bodega": "central"}, ejecuciones=ejecuciones)

    assert (respuesta.status_code, list(respuesta.data)) == (400, ["bodega"])
    assert ejecuciones.ejecuciones == {}


def prueba_get_devuelve_el_mismo_json_que_el_post() -> None:
    """La consulta por id responde 200 con el mismo cuerpo que la creación."""
    ejecuciones = RepositorioEjecucionesMemoria()
    creada = ejecutar({}, ejecuciones=ejecuciones, vehiculos=flota((1, 500, True), (1, 800, True)))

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


def prueba_responde_201_con_las_escuelas_sin_acceso_pospuestas_y_las_demas_planificadas() -> None:
    """Un cierre que aísla escuelas ya no aborta: planifica las alcanzables y devuelve cada pospuesta con su nombre, sus kits y los corredores cerrados, ordenadas por AMIE; el GET devuelve lo mismo."""
    vias, ejecuciones = RepositorioViasMemoria(), RepositorioEjecucionesMemoria()
    vias.forzar(A, "CERRADA")
    escuelas = tuple(replace(escuela, demanda=100 * i) for i, escuela in enumerate(ESCUELAS, 1))

    respuesta = ejecutar({}, escuelas=escuelas, fuente=FuenteFija(inaccesibles=(3, 2)), ejecuciones=ejecuciones, vias=vias)

    assert respuesta.status_code == 201
    cerrados = [{"id": "id-a", "descripcion": "corredor id-a"}]
    assert respuesta.data["pospuestas"] == [
        {"amie": "10H00002", "nombre": "Escuela 2", "kits": 200, "corredores": cerrados},
        {"amie": "10H00003", "nombre": "Escuela 3", "kits": 300, "corredores": cerrados},
    ]
    assert [p["amie"] for ruta in respuesta.data["rutas"] for p in ruta["paradas"]] == ["10H00001"]
    assert (respuesta.data["factible"], respuesta.data["incumplimientos"], respuesta.data["pendientes"]) == (True, [], [])
    assert consultar(1, ejecuciones).data == respuesta.data


def prueba_responde_409_con_las_escuelas_sin_acceso_si_ninguna_es_alcanzable() -> None:
    """Si el cierre aísla todas las escuelas (o la bodega) responde 409 como antes, con todas por AMIE y nombre y los corredores cerrados, sin guardar nada."""
    vias, ejecuciones = RepositorioViasMemoria(), RepositorioEjecucionesMemoria()
    vias.forzar(A, "CERRADA")

    respuesta = ejecutar({}, fuente=FuenteFija(inaccesibles=(1, 2, 3)), ejecuciones=ejecuciones, vias=vias)

    assert respuesta.status_code == 409
    assert respuesta.data == {
        "detalle": "las vías cerradas dejan sin acceso por carretera a 3 escuela(s)",
        "escuelas_sin_acceso": [{"amie": f"10H0000{i}", "nombre": f"Escuela {i}"} for i in (1, 2, 3)],
        "corredores_cerrados": [{"id": "id-a", "descripcion": "corredor id-a"}],
    }
    assert ejecuciones.ejecuciones == {}


def prueba_get_incluye_la_version_de_velocidades_y_el_estado_de_cada_corredor() -> None:
    """La ejecución guardada informa con qué velocidades y estado efectivo de cada corredor se calculó."""
    vias, ejecuciones = RepositorioViasMemoria(), RepositorioEjecucionesMemoria()
    vias.forzar(A, "CERRADA")
    creada = ejecutar({}, ejecuciones=ejecuciones, vias=vias)

    datos = consultar(creada.data["id"], ejecuciones).data

    assert set(datos) == {
        "id", "factible", "incumplimientos", "distancia_total_km", "duracion_s", "parametros", "rutas",
        "version_velocidades", "vias", "bodega", "pendientes", "pospuestas", "flota", "ciclo",
    }
    assert datos["ciclo"] is None
    assert datos["version_velocidades"] == ejecuciones.obtener(1).version_velocidades != ""
    assert datos["vias"] == [
        {"id": "id-a", "descripcion": "corredor id-a", "estado": "CERRADA"},
        {"id": "id-b", "descripcion": "corredor id-b", "estado": None},
    ]


def prueba_post_del_especialista_ti_responde_403_sin_ejecutar() -> None:
    """Solo el proveedor ejecuta: otro perfil recibe 403 y no se guarda nada."""
    ejecuciones = RepositorioEjecucionesMemoria()

    respuesta = ejecutar({}, ejecuciones=ejecuciones, perfil=Perfil.ESPECIALISTA_TI)

    assert (respuesta.status_code, respuesta.data) == (403, {"detalle": "Tu perfil no tiene acceso a esta sección."})
    assert ejecuciones.ejecuciones == {}


def prueba_post_sin_bodegas_responde_409_sin_ejecutar() -> None:
    """Un proveedor sin bodegas recibe 409 con el detalle exacto, tenga o no bodegas otro proveedor."""
    ejecuciones = RepositorioEjecucionesMemoria()

    respuesta = ejecutar({}, ejecuciones=ejecuciones, bodegas=con_bodegas((2, "Ajena", DEPOSITO, 7 * 3600)))

    assert (respuesta.status_code, respuesta.data) == (409, {"detalle": "Registra tu bodega antes de ejecutar."})
    assert ejecuciones.ejecuciones == {}


def prueba_post_con_bodega_ajena_o_inexistente_responde_400_por_campo() -> None:
    """La bodega 1 es de otro proveedor y la 9 no existe: 400 en el campo bodega y no se guarda nada."""
    ejecuciones = RepositorioEjecucionesMemoria()
    bodegas = con_bodegas((2, "Ajena", DEPOSITO, 7 * 3600), (1, "Propia", DEPOSITO, 7 * 3600))

    for identificador in (1, 9):
        respuesta = ejecutar({"bodega": identificador}, ejecuciones=ejecuciones, bodegas=bodegas)
        assert (respuesta.status_code, respuesta.data) == (400, {"bodega": [f"No existe la bodega {identificador}."]})
    assert ejecuciones.ejecuciones == {}


def prueba_post_sale_de_la_principal_o_de_la_bodega_indicada_a_su_hora() -> None:
    """Sin bodega usa la principal; con bodega, esa: la matriz parte de ella, las paradas siguen su hora y la respuesta la informa."""
    fuente, ejecuciones = FuenteFija(), RepositorioEjecucionesMemoria()
    bodegas = con_bodegas((1, "Bodega Ibarra", DEPOSITO, 7 * 3600), (1, "Bodega Otavalo", OTAVALO, 6 * 3600))

    principal = ejecutar({}, ejecuciones=ejecuciones, bodegas=bodegas)
    indicada = ejecutar({"bodega": 2}, fuente=fuente, ejecuciones=ejecuciones, bodegas=bodegas)

    assert (principal.status_code, principal.data["bodega"]) == (201, BODEGA_IBARRA)
    assert indicada.status_code == 201
    assert indicada.data["bodega"] == {
        "id": 2, "nombre": "Bodega Otavalo", "latitud": OTAVALO.latitud, "longitud": OTAVALO.longitud, "hora_salida": "06:00",
    }
    assert fuente.puntos[0] == OTAVALO
    assert [p["fin_servicio"] for p in indicada.data["rutas"][0]["paradas"]] == ["07:50", "08:21", "08:53"]
    assert ejecuciones.obtener(2).usuario_id == 1


def prueba_get_de_otro_proveedor_responde_404_y_el_especialista_ti_la_ve() -> None:
    """La ejecución es de su dueño: otro proveedor recibe 404 y el especialista TI la consulta."""
    ejecuciones = RepositorioEjecucionesMemoria()
    creada = ejecutar({}, ejecuciones=ejecuciones)

    otro = consultar(1, ejecuciones, usuario_id=2)
    especialista = consultar(1, ejecuciones, Perfil.ESPECIALISTA_TI, usuario_id=3)

    assert (otro.status_code, otro.data) == (404, {"detalle": "no existe la ejecución 1"})
    assert (especialista.status_code, especialista.data) == (200, creada.data)


def prueba_una_ejecucion_anterior_sin_bodega_responde_bodega_null() -> None:
    """Las ejecuciones previas no tienen dueño ni bodega: el especialista TI las ve con bodega null y un proveedor recibe 404."""
    ejecuciones = RepositorioEjecucionesMemoria()
    creada = ejecutar({}, ejecuciones=ejecuciones)
    ejecuciones.ejecuciones[1] = replace(ejecuciones.obtener(1), usuario_id=None, bodega=None)

    especialista = consultar(1, ejecuciones, Perfil.ESPECIALISTA_TI)

    assert (especialista.status_code, especialista.data) == (200, {**creada.data, "bodega": None})
    assert consultar(1, ejecuciones).status_code == 404
