"""Pruebas de GET y POST /api/ruteo/ciclo/, de PUT .../paradas/<orden>/entrega/ y de la replanificación con lo que falta en /api/ruteo/ejecuciones/."""
import pytest
from django.urls import resolve
from rest_framework.test import APIRequestFactory

from cuentas.dominio.perfiles import Perfil
from pruebas.cuentas.apoyo import autenticar
from pruebas.ruteo.prueba_bodegas import con_bodegas, gestor
from pruebas.ruteo.prueba_ciclo import DOS, TRES, UNO, Entorno, parada_de
from pruebas.ruteo.prueba_configuracion import RepositorioConfiguracionMemoria
from pruebas.ruteo.prueba_ejecutar_ruteo import DEPOSITO, FuenteFija
from pruebas.ruteo.prueba_vista_ejecucion import CONFIGURACION, consultar, flota
from pruebas.ruteo.prueba_vias import A, RepositorioViasMemoria
from ruteo.aplicacion.configuracion import GestionarConfiguracion
from ruteo.aplicacion.vehiculos import GestionarVehiculos
from ruteo.presentacion.vistas import VistaEjecuciones
from ruteo.presentacion.vistas_ciclo import VistaCiclo, VistaEntregaParada

KITS_INVALIDOS = {"kits": ["Los kits entregados deben ser un entero de 0 en adelante."]}
SIN_PERMISO = {"detalle": "Tu perfil no tiene acceso a esta sección."}


def avance(escuela, entregados: int = 0, registrada: bool = False) -> dict:
    """JSON del avance de una escuela en el ciclo."""
    faltan = max(escuela.demanda - entregados, 0)
    return {
        "amie": escuela.amie, "nombre": escuela.nombre, "demanda": escuela.demanda, "entregados": entregados, "faltan": faltan,
        "completa": registrada and faltan == 0,
    }


def resumen(identificador: int = 1, numero: int = 1, entregados: tuple[int, int, int] | None = None) -> dict:
    """JSON del resumen del ciclo de las escuelas UNO, DOS y TRES con los kits entregados a cada una (None si no tiene registro)."""
    entregados = entregados or (None, None, None)
    escuelas = [avance(e, k or 0, k is not None) for e, k in zip((UNO, DOS, TRES), entregados)]
    return {
        "id": identificador, "numero": numero, "iniciado_en": "2026-11-20T08:00:00+00:00", "kits_total": 600,
        "kits_entregados": sum(e["entregados"] for e in escuelas), "escuelas_total": 3,
        "escuelas_completas": sum(e["completa"] for e in escuelas), "escuelas": escuelas,
    }


def ciclo(entorno: Entorno, metodo: str = "get", perfil=Perfil.PROVEEDOR, usuario_id: int = 1):
    """Invoca GET o POST /api/ruteo/ciclo/ con el entorno dado."""
    vista = VistaCiclo.as_view(fabrica_caso_uso=lambda: entorno.ciclo)
    peticion = getattr(APIRequestFactory(), metodo)("/api/ruteo/ciclo/", {}, format="json")
    return vista(autenticar(peticion, perfil, usuario_id))


def entregar(entorno: Entorno, ejecucion_id: int, numero: int, orden: int, cuerpo, perfil=Perfil.PROVEEDOR, usuario_id: int = 1):
    """Invoca PUT de la entrega de la parada con el cuerpo dado."""
    vista = VistaEntregaParada.as_view(fabrica_caso_uso=lambda: entorno.ciclo)
    url = f"/api/ruteo/ejecuciones/{ejecucion_id}/rutas/{numero}/paradas/{orden}/entrega/"
    peticion = autenticar(APIRequestFactory().put(url, cuerpo, format="json"), perfil, usuario_id)
    return vista(peticion, ejecucion_id=ejecucion_id, numero=numero, orden=orden)


def ejecutar(entorno: Entorno, usuario_id: int = 1):
    """Invoca POST /api/ruteo/ejecuciones/ con el ruteo del entorno, la Bodega Ibarra y tres vehículos de 15000 kits del usuario."""
    bodegas = con_bodegas((usuario_id, "Bodega Ibarra", DEPOSITO, 7 * 3600))
    vehiculos = flota(*[(usuario_id, 15000, True)] * 3)
    vista = VistaEjecuciones.as_view(
        fabrica_caso_uso=lambda: entorno.ruteo, fabrica_bodegas=lambda: gestor(bodegas),
        fabrica_vehiculos=lambda: GestionarVehiculos(vehiculos),
        fabrica_configuracion=lambda: GestionarConfiguracion(RepositorioConfiguracionMemoria(CONFIGURACION)),
    )
    return vista(autenticar(APIRequestFactory().post("/api/ruteo/ejecuciones/", {}, format="json"), Perfil.PROVEEDOR, usuario_id))


def entregados(entorno: Entorno) -> dict:
    """Kits entregados de cada parada de cada ejecución guardada."""
    return {i: [p.entregados for r in e.rutas for p in r.paradas] for i, e in entorno.ejecuciones.ejecuciones.items()}


def prueba_las_rutas_apuntan_a_sus_vistas() -> None:
    """La URL del ciclo y la de la entrega de una parada resuelven a sus vistas con los ids enteros."""
    entrega = resolve("/api/ruteo/ejecuciones/4/rutas/2/paradas/3/entrega/")

    assert resolve("/api/ruteo/ciclo/").func.view_class is VistaCiclo
    assert (entrega.func.view_class, entrega.kwargs) == (VistaEntregaParada, {"ejecucion_id": 4, "numero": 2, "orden": 3})


def prueba_get_devuelve_el_ciclo_vigente_con_el_avance_por_escuela() -> None:
    """Sin entregas, el primer ciclo tiene toda la demanda por entregar."""
    respuesta = ciclo(Entorno())

    assert (respuesta.status_code, respuesta.data) == (200, resumen())


def prueba_post_inicia_un_ciclo_nuevo_con_toda_la_demanda() -> None:
    """Iniciar un ciclo responde 201 con el número siguiente y nada entregado; el GET lo devuelve igual."""
    entorno = Entorno()
    primera = entorno.ejecutar()
    entregar(entorno, primera.id, *parada_de(primera, UNO.amie), {"kits": 100})

    respuesta = ciclo(entorno, "post")

    assert (respuesta.status_code, respuesta.data) == (201, resumen(2, 2))
    assert ciclo(entorno).data == resumen(2, 2)
    assert entregados(entorno)[1].count(100) == 1


def prueba_el_especialista_ti_no_usa_el_ciclo() -> None:
    """GET, POST y PUT responden 403 al especialista TI y no crean ciclos ni registran entregas."""
    entorno = Entorno()
    ejecucion = entorno.ejecutar()

    respuestas = (
        ciclo(entorno, perfil=Perfil.ESPECIALISTA_TI, usuario_id=3), ciclo(entorno, "post", Perfil.ESPECIALISTA_TI, 3),
        entregar(entorno, ejecucion.id, 1, 1, {"kits": 5}, Perfil.ESPECIALISTA_TI, 3),
    )

    assert [(r.status_code, r.data) for r in respuestas] == [(403, SIN_PERMISO)] * 3
    assert len(entorno.ciclos.ciclos) == 1
    assert set(entregados(entorno)[1]) == {None}


def prueba_put_registra_los_kits_y_el_get_de_la_ejecucion_los_muestra() -> None:
    """La entrega responde 200 con los kits y el resumen del ciclo; la ejecución informa su ciclo y los entregados de cada parada."""
    entorno = Entorno()
    ejecucion = entorno.ejecutar()
    numero, orden = parada_de(ejecucion, DOS.amie)

    respuesta = entregar(entorno, ejecucion.id, numero, orden, {"kits": 150})

    assert (respuesta.status_code, respuesta.data) == (200, {"entregados": 150, "ciclo": resumen(entregados=(None, 150, None))})
    datos = consultar(ejecucion.id, entorno.ejecuciones).data
    assert datos["ciclo"] == 1
    assert [(p["amie"], p["entregados"]) for r in datos["rutas"] for p in r["paradas"]] == [
        (p.escuela.amie, 150 if p.escuela.amie == DOS.amie else None) for r in ejecucion.rutas for p in r.paradas
    ]


def prueba_put_vuelve_a_registrar_y_corrige() -> None:
    """Registrar otra vez la misma parada reemplaza el valor anterior."""
    entorno = Entorno()
    ejecucion = entorno.ejecutar()
    numero, orden = parada_de(ejecucion, DOS.amie)
    entregar(entorno, ejecucion.id, numero, orden, {"kits": 200})

    respuesta = entregar(entorno, ejecucion.id, numero, orden, {"kits": 20})

    assert respuesta.data == {"entregados": 20, "ciclo": resumen(entregados=(None, 20, None))}


@pytest.mark.parametrize("cuerpo", [{"kits": -1}, {"kits": 2.5}, {"kits": "diez"}, {"kits": None}, {"kits": True}, {}])
def prueba_put_con_kits_invalidos_responde_400_sin_cambiar_nada(cuerpo: dict) -> None:
    """Negativos, decimales, textos, nulos, booleanos o sin kits responden 400 en kits con el mensaje exacto y no registran nada."""
    entorno = Entorno()
    ejecucion = entorno.ejecutar()

    respuesta = entregar(entorno, ejecucion.id, *parada_de(ejecucion, UNO.amie), cuerpo)

    assert (respuesta.status_code, respuesta.data) == (400, KITS_INVALIDOS)
    assert set(entregados(entorno)[1]) == {None}


def prueba_put_con_mas_kits_de_los_que_faltan_responde_400_sin_cambiar_nada() -> None:
    """Más de lo que le falta a la escuela en el ciclo responde 400 en kits diciendo cuánto falta."""
    entorno = Entorno()
    ejecucion = entorno.ejecutar()

    respuesta = entregar(entorno, ejecucion.id, *parada_de(ejecucion, UNO.amie), {"kits": 101})

    assert (respuesta.status_code, respuesta.data) == (
        400, {"kits": ["Los kits entregados no pueden superar los 100 que le faltan a la escuela en el ciclo."]},
    )
    assert set(entregados(entorno)[1]) == {None}


def prueba_put_en_la_ejecucion_de_otro_proveedor_o_inexistente_responde_404() -> None:
    """La ejecución ajena se trata como inexistente, igual que las bodegas, y no se registra nada."""
    entorno = Entorno()
    ejecucion = entorno.ejecutar()

    ajena = entregar(entorno, ejecucion.id, 1, 1, {"kits": 5}, usuario_id=2)
    inexistente = entregar(entorno, 99, 1, 1, {"kits": 5})

    assert (ajena.status_code, ajena.data) == (404, {"detalle": "no existe la ejecución 1"})
    assert (inexistente.status_code, inexistente.data) == (404, {"detalle": "no existe la ejecución 99"})
    assert set(entregados(entorno)[1]) == {None}


def prueba_put_en_una_parada_que_no_existe_responde_404() -> None:
    """Una parada fuera de la ruta responde 404 con el detalle exacto."""
    entorno = Entorno()
    ejecucion = entorno.ejecutar()

    respuesta = entregar(entorno, ejecucion.id, 1, 9, {"kits": 5})

    assert (respuesta.status_code, respuesta.data) == (404, {"detalle": "no existe la parada 9 de la ruta 1"})


def prueba_put_en_una_ejecucion_de_un_ciclo_anterior_responde_409() -> None:
    """Tras iniciar otro ciclo, las entregas del anterior quedan como historial y no se cambian."""
    entorno = Entorno()
    ejecucion = entorno.ejecutar()
    numero, orden = parada_de(ejecucion, UNO.amie)
    entregar(entorno, ejecucion.id, numero, orden, {"kits": 100})
    ciclo(entorno, "post")

    respuesta = entregar(entorno, ejecucion.id, numero, orden, {"kits": 0})

    assert (respuesta.status_code, respuesta.data) == (
        409, {"detalle": "La ejecución es de un ciclo anterior; sus entregas ya no se pueden cambiar."},
    )
    assert entregados(entorno)[1].count(100) == 1


def prueba_post_de_ejecucion_planifica_lo_que_falta_y_pospone_con_lo_que_falta() -> None:
    """La replanificación pide solo lo que falta, omite la completa y la pospuesta lleva lo que le falta."""
    vias = RepositorioViasMemoria()
    vias.forzar(A, "CERRADA")
    entorno = Entorno(vias=vias)
    primera = ejecutar(entorno).data
    for escuela, kits in ((UNO, 100), (TRES, 120)):
        numero, orden = next(
            (r["numero"], i) for r in primera["rutas"] for i, p in enumerate(r["paradas"], 1) if p["amie"] == escuela.amie
        )
        entregar(entorno, primera["id"], numero, orden, {"kits": kits})
    entorno.cambiar_fuente(FuenteFija(inaccesibles=(2,)))

    respuesta = ejecutar(entorno)

    assert respuesta.status_code == 201
    assert respuesta.data["ciclo"] == 1
    assert respuesta.data["rutas"][0]["paradas"][0] | {"fin_servicio": None} == {
        "amie": DOS.amie, "nombre": DOS.nombre, "latitud": DOS.ubicacion.latitud, "longitud": DOS.ubicacion.longitud,
        "fin_servicio": None, "kits": 200, "entregados": None,
    }
    assert [p["amie"] for r in respuesta.data["rutas"] for p in r["paradas"]] == [DOS.amie]
    assert respuesta.data["pospuestas"] == [
        {"amie": TRES.amie, "nombre": TRES.nombre, "kits": 180, "corredores": [{"id": "id-a", "descripcion": "corredor id-a"}]},
    ]


def prueba_post_de_ejecucion_con_todo_entregado_responde_409_sin_guardar() -> None:
    """Con todas las escuelas completas en el ciclo responde 409 con el detalle exacto y no guarda la ejecución."""
    entorno = Entorno()
    primera = entorno.ejecutar()
    for escuela in (UNO, DOS, TRES):
        entregar(entorno, primera.id, *parada_de(primera, escuela.amie), {"kits": escuela.demanda})

    respuesta = ejecutar(entorno)

    assert (respuesta.status_code, respuesta.data) == (409, {
        "detalle": "Todas las escuelas tienen sus kits entregados en el ciclo; inicia un nuevo ciclo para volver a planificar.",
    })
    assert list(entorno.ejecuciones.ejecuciones) == [1]
