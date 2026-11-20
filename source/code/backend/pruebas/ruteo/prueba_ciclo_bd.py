"""Pruebas de integración de los ciclos de entregas y los kits entregados por parada sobre PostgreSQL."""
from dataclasses import replace

import pytest
from django.contrib.auth.models import User
from django.db import IntegrityError, transaction

from pruebas.ruteo.prueba_repositorio_ejecuciones import DOS, EJECUCION, UNO
from ruteo.aplicacion.puertos import Institucion
from ruteo.dominio.ciclo import AvanceEscuela, EntregaInvalida
from ruteo.infraestructura import fabrica
from ruteo.infraestructura.repositorio_ciclos import RepositorioCiclosPostgres
from ruteo.infraestructura.repositorio_ejecuciones import RepositorioEjecucionesPostgres
from ruteo.infraestructura.repositorio_escuelas import RepositorioEscuelasPostgres

pytestmark = [pytest.mark.integracion, pytest.mark.django_db]


@pytest.fixture
def usuarios() -> tuple[int, int]:
    """Registra las escuelas UNO (500 estudiantes) y DOS (130) y crea dos proveedores; devuelve sus ids."""
    escuelas = RepositorioEscuelasPostgres()
    escuelas.registrar(Institucion(UNO, "IBARRA", "SAGRARIO", "Fiscal", 500))
    escuelas.registrar(Institucion(DOS, "IBARRA", "SAGRARIO", "Fiscal", 130))
    return tuple(User.objects.create_user(f"ciclo{i}@correo.ec", password="Ciclo-Ibarra-2026").id for i in (1, 2))


def kits_entregados(identificador: int) -> list[int | None]:
    """Kits entregados de cada parada de la ejecución guardada, en orden."""
    return [p.entregados for r in RepositorioEjecucionesPostgres().obtener(identificador).rutas for p in r.paradas]


def prueba_el_ciclo_vigente_se_crea_una_vez_y_el_nuevo_lleva_el_numero_siguiente(usuarios) -> None:
    """vigente crea el ciclo 1 solo la primera vez; iniciar crea el 2, que pasa a ser el vigente, sin tocar el del otro usuario."""
    uno, dos = usuarios
    ciclos = RepositorioCiclosPostgres()

    primero = ciclos.vigente(uno)
    segundo = ciclos.iniciar(uno)

    assert (primero.numero, ciclos.vigente(uno)) == (1, segundo)
    assert segundo.numero == 2 and segundo.iniciado_en >= primero.iniciado_en
    assert ciclos.vigente(dos).numero == 1


def prueba_registra_fija_y_suma_las_entregas_del_ciclo_por_amie(usuarios) -> None:
    """Registrar reemplaza el valor de la parada; las entregas se suman por AMIE solo entre las ejecuciones del ciclo."""
    uno, _ = usuarios
    ciclos, ejecuciones = RepositorioCiclosPostgres(), RepositorioEjecucionesPostgres()
    ciclo = ciclos.vigente(uno)
    identificador = ejecuciones.guardar(replace(EJECUCION, usuario_id=uno, ciclo_id=ciclo.id))

    ciclos.registrar(identificador, 1, 1, 50)
    ciclos.registrar(identificador, 1, 1, 100)
    ciclos.registrar(identificador, 1, 2, 30)
    ciclos.registrar(identificador, 2, 1, 200)

    assert ciclos.entregadas(ciclo.id) == {DOS.amie: 100, UNO.amie: 230}
    assert kits_entregados(identificador) == [100, 30, 200]
    leida = ejecuciones.obtener(identificador)
    assert leida == replace(
        EJECUCION, id=identificador, usuario_id=uno, ciclo_id=ciclo.id,
        rutas=tuple(replace(r, paradas=tuple(replace(p, entregados=k) for p, k in zip(r.paradas, ks))) for r, ks in zip(
            EJECUCION.rutas, ((100, 30), (200,)),
        )),
    )
    assert ciclos.entregadas(ciclos.iniciar(uno).id) == {}


def prueba_una_ejecucion_sin_ciclo_se_lee_sin_ciclo_ni_entregas(usuarios) -> None:
    """Sin ciclo ni registros, la ejecución se lee con ciclo None y entregados None en cada parada."""
    identificador = RepositorioEjecucionesPostgres().guardar(EJECUCION)

    assert RepositorioEjecucionesPostgres().obtener(identificador) == replace(EJECUCION, id=identificador)


def prueba_el_esquema_rechaza_kits_entregados_negativos(usuarios) -> None:
    """entrega_parada solo guarda kits de 0 o más."""
    uno, _ = usuarios
    ciclos = RepositorioCiclosPostgres()
    identificador = RepositorioEjecucionesPostgres().guardar(replace(EJECUCION, usuario_id=uno, ciclo_id=ciclos.vigente(uno).id))

    with pytest.raises(IntegrityError), transaction.atomic():
        ciclos.registrar(identificador, 1, 1, -1)
    assert kits_entregados(identificador) == [None, None, None]


def prueba_la_gestion_armada_por_la_fabrica_registra_valida_y_reinicia(usuarios) -> None:
    """Con PostgreSQL y el cerrojo real: registra hasta lo que falta, rechaza lo demás sin cambiar nada y un ciclo nuevo devuelve toda la demanda."""
    uno, _ = usuarios
    caso = fabrica.construir_gestionar_ciclo()
    ciclo = RepositorioCiclosPostgres().vigente(uno)
    identificador = RepositorioEjecucionesPostgres().guardar(replace(EJECUCION, usuario_id=uno, ciclo_id=ciclo.id))

    resumen = caso.registrar(uno, identificador, 1, 1, 130)
    with pytest.raises(EntregaInvalida, match="^Los kits entregados no pueden superar los 500 que le faltan a la escuela en el ciclo.$"):
        caso.registrar(uno, identificador, 1, 2, 501)

    propias = {a.escuela.amie: a for a in resumen.escuelas}
    assert (propias[DOS.amie], propias[UNO.amie].faltan) == (AvanceEscuela(replace(DOS, demanda=130), 130, True), 500)
    assert kits_entregados(identificador) == [130, None, None]
    assert caso.iniciar(uno).kits_entregados == 0
    assert kits_entregados(identificador) == [130, None, None]
